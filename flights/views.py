import json
import uuid
from decimal import Decimal

import stripe
from django.conf import settings
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from rest_framework import generics, permissions, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView

from bookings.models import Booking
from bookings.serializers import BookingSerializer
from bookings.services.email_service import send_booking_confirmation_email
from .models import Flight, User, default_seat_config
from .permissions import IsAdminOrReadOnly, IsAdminUser, IsApprovedUser
from .serializers import (
    AdminFlightSerializer,
    AdminUserSerializer,
    FlightSerializer,
    RegisterSerializer,
)

stripe.api_key = settings.STRIPE_SECRET_KEY

SEAT_CLASS_MULTIPLIERS = {
    'Economy': Decimal('1.0'),
    'Regular': Decimal('1.2'),
    'Business': Decimal('1.5'),
}

TAX_RATE = Decimal('0.12')


def _get_occupied_seats(flight):
    """Return sorted list of occupied seat codes for a flight."""
    bookings = Booking.objects.filter(flight=flight).exclude(
        payment_status__in=['Cancelled', 'Failed']
    )
    occupied = set()
    for booking in bookings:
        for seat in (booking.seat_numbers or []):
            occupied.add(str(seat).upper())
    return occupied


def _seat_additional_fee(flight, seat_code):
    """Compute server-authoritative additional fee for a specific seat."""
    cfg = flight.seat_config or default_seat_config()
    code = str(seat_code).upper().strip()
    row_str = ''.join(ch for ch in code if ch.isdigit())
    if not row_str:
        raise ValueError(f'Invalid seat code: {seat_code}')
    row = int(row_str)
    col = ''.join(ch for ch in code if ch.isalpha())
    valid_cols = set(cfg.get('columns_left', ['A', 'B', 'C']) + cfg.get('columns_right', ['D', 'E', 'F']))
    total_rows = int(cfg.get('total_rows', 18))
    if row < 1 or row > total_rows or col not in valid_cols:
        raise ValueError(f'Seat {code} does not exist on this aircraft.')

    if row in cfg.get('business_rows', [1, 2, 3]):
        return Decimal(str(cfg.get('business_seat_fee', 45.0)))
    if row in cfg.get('exit_rows', [10, 11]):
        return Decimal(str(cfg.get('extra_legroom_fee', 15.0)))
    return Decimal('0.00')


def _calculate_booking_breakdown(flight, seat_class, passenger_count, seat_numbers=None):
    multiplier = SEAT_CLASS_MULTIPLIERS.get(seat_class)
    if multiplier is None:
        raise ValueError(f'Invalid seat class: {seat_class}')
    if passenger_count < 1 or passenger_count > 9:
        raise ValueError('Passenger count must be between 1 and 9')

    base_fare = (flight.price * Decimal(passenger_count)).quantize(Decimal('0.01'))
    cabin_upgrade = ((flight.price * (multiplier - Decimal('1.0'))) * Decimal(passenger_count)).quantize(Decimal('0.01'))

    seat_fee = Decimal('0.00')
    normalized_seats = []
    if seat_numbers:
        if len(seat_numbers) != passenger_count:
            raise ValueError(f'Please select exactly {passenger_count} seat(s).')
        if len(set(s.upper() for s in seat_numbers)) != len(seat_numbers):
            raise ValueError('Duplicate seats selected.')
        for s in seat_numbers:
            code = str(s).upper().strip()
            seat_fee += _seat_additional_fee(flight, code)
            normalized_seats.append(code)

    subtotal = base_fare + cabin_upgrade + seat_fee
    taxes = (subtotal * TAX_RATE).quantize(Decimal('0.01'))
    total = (subtotal + taxes).quantize(Decimal('0.01'))

    return {
        'base_fare': base_fare,
        'cabin_upgrade': cabin_upgrade,
        'seat_fee': seat_fee.quantize(Decimal('0.01')),
        'taxes': taxes,
        'total': total,
        'seat_numbers': normalized_seats,
    }


@api_view(['GET'])
@permission_classes([permissions.AllowAny])
def test_api(request):
    """Test endpoint to verify API is working"""
    return Response({
        'status': 'success',
        'message': 'API is working correctly',
        'timestamp': str(timezone.now()),
        'flights_count': Flight.objects.count(),
        'users_count': User.objects.count(),
        'bookings_count': Booking.objects.count()
    })


class RegisterView(generics.CreateAPIView):
    """Register a new user (status Pending by default)."""
    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


class CurrentUserView(APIView):
    """Return or update the currently authenticated user's profile."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        user = request.user
        return Response({
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'is_staff': user.is_staff,
            'approval_status': user.approval_status,
            'date_joined': user.date_joined,
        })

    def patch(self, request):
        user = request.user
        if 'email' in request.data:
            new_email = str(request.data['email']).strip()
            if new_email:
                try:
                    validate_email(new_email)
                except DjangoValidationError:
                    return Response({'error': 'Enter a valid email address.'}, status=status.HTTP_400_BAD_REQUEST)
                if User.objects.filter(email__iexact=new_email).exclude(pk=user.pk).exists():
                    return Response({'error': 'A user with this email already exists.'}, status=status.HTTP_400_BAD_REQUEST)
            user.email = new_email
        for field in ('first_name', 'last_name'):
            if field in request.data:
                setattr(user, field, str(request.data[field]).strip())
        user.save()
        return Response({
            'id': user.id,
            'username': user.username,
            'email': user.email,
            'first_name': user.first_name,
            'last_name': user.last_name,
            'is_staff': user.is_staff,
            'approval_status': user.approval_status,
            'date_joined': user.date_joined,
        })


class ChangePasswordView(APIView):
    """Allow an authenticated user to change their password."""
    permission_classes = [IsAuthenticated]

    def post(self, request):
        old_password = request.data.get('old_password', '')
        new_password = request.data.get('new_password', '')
        if not request.user.check_password(old_password):
            return Response({'error': 'Current password is incorrect.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            validate_password(new_password, user=request.user)
        except DjangoValidationError as exc:
            return Response({'error': ' '.join(exc.messages)}, status=status.HTTP_400_BAD_REQUEST)
        request.user.set_password(new_password)
        request.user.save()
        return Response({'message': 'Password updated successfully.'})


class CustomTokenObtainPairView(TokenObtainPairView):
    """JWT login for approved users and staff/admins."""
    def post(self, request, *args, **kwargs):
        username = request.data.get("username")
        user = User.objects.filter(username=username).first()
        if user and not user.is_staff and user.approval_status != "Approved":
            return Response(
                {"detail": "Your account is not approved yet."},
                status=status.HTTP_403_FORBIDDEN
            )

        response = super().post(request, *args, **kwargs)

        if response.status_code == status.HTTP_200_OK and user:
            response.data['user'] = {
                'id': user.id,
                'username': user.username,
                'email': user.email,
                'first_name': user.first_name,
                'last_name': user.last_name,
                'is_staff': user.is_staff,
                'approval_status': user.approval_status,
            }

            if user.email and settings.EMAIL_HOST_USER:
                try:
                    send_mail(
                        subject='Login Successful - AirBooking System',
                        message=f"Hello {user.username},\n\nYou logged in at {timezone.now().strftime('%Y-%m-%d %H:%M:%S UTC')}.",
                        from_email=settings.DEFAULT_FROM_EMAIL,
                        recipient_list=[user.email],
                        fail_silently=True,
                    )
                except Exception as e:
                    print(f"Error sending login email to {user.email}: {str(e)}")

        return response


class FlightListView(generics.ListCreateAPIView):
    """List all flights (public) or add new flight (admin only)."""
    queryset = Flight.objects.all().order_by('departure_time')
    serializer_class = FlightSerializer
    permission_classes = [IsAdminOrReadOnly]


class FlightDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve a flight (public) or update/delete a flight (admin only)."""
    queryset = Flight.objects.all()
    serializer_class = FlightSerializer
    permission_classes = [IsAdminOrReadOnly]


class FlightSeatsView(APIView):
    """Return live aircraft seat configuration and occupied seats for a flight."""
    permission_classes = [permissions.AllowAny]

    def get(self, request, pk):
        flight = get_object_or_404(Flight, pk=pk)
        cfg = flight.seat_config or default_seat_config()
        occupied = sorted(_get_occupied_seats(flight))
        return Response({
            'flight_id': flight.id,
            'flight_number': flight.flight_number,
            'aircraft_type': flight.aircraft_type,
            'seat_config': cfg,
            'occupied_seats': occupied,
        })


class ValidateSeatsView(APIView):
    """Validate selected seats against live availability and return server-calculated breakdown."""
    permission_classes = [IsApprovedUser]

    def post(self, request, pk):
        flight = get_object_or_404(Flight, pk=pk)
        seat_class = request.data.get('seat_class', 'Economy')
        passenger_count = int(request.data.get('passenger_count', 1))
        seat_numbers = request.data.get('seat_numbers', [])

        try:
            breakdown = _calculate_booking_breakdown(flight, seat_class, passenger_count, seat_numbers)
        except ValueError as exc:
            return Response({'error': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        occupied = _get_occupied_seats(flight)
        conflicts = [s for s in breakdown['seat_numbers'] if s in occupied]
        if conflicts:
            return Response(
                {'error': f'Seat(s) already occupied: {", ".join(conflicts)}', 'conflicts': conflicts},
                status=status.HTTP_409_CONFLICT,
            )

        return Response({
            'valid': True,
            'seat_numbers': breakdown['seat_numbers'],
            'base_fare': float(breakdown['base_fare']),
            'cabin_upgrade': float(breakdown['cabin_upgrade']),
            'seat_fee': float(breakdown['seat_fee']),
            'taxes': float(breakdown['taxes']),
            'total': float(breakdown['total']),
        })


class PendingUsersView(generics.ListAPIView):
    """Admin can view all pending users."""
    permission_classes = [IsAdminUser]
    serializer_class = AdminUserSerializer

    def get_queryset(self):
        return User.objects.filter(approval_status='Pending')


class AdminAllUsersView(generics.ListAPIView):
    """Admin can view all users."""
    permission_classes = [IsAdminUser]
    serializer_class = AdminUserSerializer
    queryset = User.objects.all().order_by('-date_joined')


class ApproveUserView(APIView):
    """Admin can approve or reject a user."""
    permission_classes = [IsAdminUser]

    def post(self, request, user_id):
        action = request.data.get('action', '').lower()
        user = get_object_or_404(User, id=user_id)

        if action == 'approve':
            user.approval_status = 'Approved'
            message = f"User {user.username} approved successfully."
        elif action == 'reject':
            user.approval_status = 'Rejected'
            message = f"User {user.username} rejected."
        else:
            return Response(
                {'error': 'Invalid action (use "approve" or "reject")'},
                status=status.HTTP_400_BAD_REQUEST
            )

        user.save()
        return Response({'message': message}, status=status.HTTP_200_OK)


class AdminFlightListView(generics.ListCreateAPIView):
    """Admin can view or add flights."""
    permission_classes = [IsAdminUser]
    serializer_class = AdminFlightSerializer
    queryset = Flight.objects.all().order_by('departure_time')


class AdminFlightDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Admin can update or delete flights."""
    permission_classes = [IsAdminUser]
    serializer_class = AdminFlightSerializer
    queryset = Flight.objects.all()


class AdminFlightStatusUpdateView(APIView):
    """Admin can update flight status (On Time / Delayed / Cancelled)."""
    permission_classes = [IsAdminUser]

    def put(self, request, flight_id):
        flight = get_object_or_404(Flight, id=flight_id)
        status_value = request.data.get('status')

        if status_value not in ['On Time', 'Delayed', 'Cancelled']:
            return Response(
                {'error': 'Invalid status. Use On Time, Delayed, or Cancelled.'},
                status=status.HTTP_400_BAD_REQUEST
            )

        flight.status = status_value
        flight.save()
        return Response(
            {'message': f'Flight {flight.flight_number} updated to {status_value}.'},
            status=status.HTTP_200_OK
        )


class AdminBookingsListView(generics.ListAPIView):
    """Admin can monitor all bookings and payments."""
    permission_classes = [IsAdminUser]
    serializer_class = BookingSerializer
    queryset = Booking.objects.all().select_related('user', 'flight', 'return_flight').order_by('-booking_date')


@api_view(['POST'])
@permission_classes([IsApprovedUser])
def create_payment_intent(request):
    """Create a Stripe PaymentIntent (or demo intent when Stripe key is unset) with server-validated pricing."""
    try:
        data = request.data
        for field in ('flight_id', 'seat_class', 'passenger_count'):
            if field not in data or data[field] in (None, ''):
                return Response({'error': f'Missing required field: {field}'}, status=status.HTTP_400_BAD_REQUEST)

        flight = get_object_or_404(Flight, id=data['flight_id'])
        if flight.status == 'Cancelled':
            return Response({'error': 'Cannot book a cancelled flight.'}, status=status.HTTP_400_BAD_REQUEST)
        seat_class = data['seat_class']
        seat_numbers = data.get('seat_numbers', [])

        try:
            passenger_count = int(data['passenger_count'])
            breakdown = _calculate_booking_breakdown(flight, seat_class, passenger_count, seat_numbers)
        except (ValueError, TypeError) as exc:
            return Response({'error': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        occupied = _get_occupied_seats(flight)
        conflicts = [s for s in breakdown['seat_numbers'] if s in occupied]
        if conflicts:
            return Response(
                {'error': f'Seat(s) no longer available: {", ".join(conflicts)}'},
                status=status.HTTP_409_CONFLICT,
            )

        amount_cents = int(breakdown['total'] * 100)
        currency = data.get('currency', 'usd')

        if settings.STRIPE_SECRET_KEY:
            intent = stripe.PaymentIntent.create(
                amount=amount_cents,
                currency=currency,
                metadata={
                    'flight_id': str(flight.id),
                    'seat_class': seat_class,
                    'passenger_count': str(passenger_count),
                    'seat_numbers': json.dumps(breakdown['seat_numbers']),
                    'user_id': str(request.user.id),
                    'user_email': request.user.email or '',
                },
                automatic_payment_methods={'enabled': True},
            )
            client_secret = intent.client_secret
            payment_intent_id = intent.id
        else:
            payment_intent_id = f"pi_demo_{uuid.uuid4().hex[:24]}"
            client_secret = f"{payment_intent_id}_secret_demo"

        return Response({
            'client_secret': client_secret,
            'payment_intent_id': payment_intent_id,
            'amount': amount_cents,
            'total_amount': float(breakdown['total']),
            'breakdown': {
                'base_fare': float(breakdown['base_fare']),
                'cabin_upgrade': float(breakdown['cabin_upgrade']),
                'seat_fee': float(breakdown['seat_fee']),
                'taxes': float(breakdown['taxes']),
                'total': float(breakdown['total']),
            },
            'currency': currency,
        })

    except stripe.error.StripeError as e:
        return Response({'error': f'Stripe error: {str(e)}'}, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        return Response({'error': f'Server error: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
@permission_classes([IsApprovedUser])
def confirm_payment(request):
    """Verify payment, atomically lock selected seats, and confirm booking."""
    try:
        data = request.data
        payment_intent_id = data.get('payment_intent_id')
        if not payment_intent_id:
            return Response({'error': 'Payment intent ID is required'}, status=status.HTTP_400_BAD_REQUEST)

        existing_booking = Booking.objects.filter(
            payment_intent_id=payment_intent_id,
            user=request.user,
        ).first()
        if existing_booking:
            return Response({
                'success': True,
                'booking_id': existing_booking.id,
                'payment_status': existing_booking.payment_status,
                'amount_paid': float(existing_booking.amount_paid or 0),
                'seat_numbers': existing_booking.seat_numbers,
                'message': 'Booking already confirmed for this payment',
            })

        intent = None
        if settings.STRIPE_SECRET_KEY and not str(payment_intent_id).startswith('pi_demo_'):
            intent = stripe.PaymentIntent.retrieve(payment_intent_id)
            if intent.status not in ('succeeded', 'requires_capture', 'processing'):
                return Response(
                    {'error': f'Payment not completed (status: {intent.status}).'},
                    status=status.HTTP_402_PAYMENT_REQUIRED,
                )

        flight_id = data.get('flight_id') or (intent.metadata.get('flight_id') if intent else None)
        seat_class = data.get('seat_class') or (intent.metadata.get('seat_class') if intent else 'Economy')
        passenger_count_raw = data.get('passenger_count') or (intent.metadata.get('passenger_count') if intent else 1)
        seat_numbers = data.get('seat_numbers')
        if seat_numbers is None and intent and intent.metadata.get('seat_numbers'):
            seat_numbers = json.loads(intent.metadata.get('seat_numbers'))

        if not flight_id:
            return Response({'error': 'Flight ID is required'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            flight = Flight.objects.get(id=flight_id)
        except Flight.DoesNotExist:
            return Response({'error': 'Flight not found'}, status=status.HTTP_404_NOT_FOUND)

        try:
            passenger_count = int(passenger_count_raw)
            breakdown = _calculate_booking_breakdown(flight, seat_class, passenger_count, seat_numbers)
        except (ValueError, TypeError) as exc:
            return Response({'error': str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            locked_bookings = Booking.objects.select_for_update().filter(flight=flight).exclude(
                payment_status__in=['Cancelled', 'Failed']
            )
            occupied = set()
            for b in locked_bookings:
                for s in (b.seat_numbers or []):
                    occupied.add(str(s).upper())

            conflicts = [s for s in breakdown['seat_numbers'] if s in occupied]
            if conflicts:
                return Response(
                    {'error': f'Seat(s) already booked: {", ".join(conflicts)}'},
                    status=status.HTTP_409_CONFLICT,
                )

            booking = Booking.objects.create(
                user=request.user,
                flight=flight,
                seat_class=seat_class,
                passenger_count=passenger_count,
                passenger_names=data.get('passenger_names', []),
                seat_numbers=breakdown['seat_numbers'],
                contact_email=data.get('contact_email', request.user.email or ''),
                contact_phone=data.get('contact_phone', ''),
                payment_status='Completed',
                payment_intent_id=payment_intent_id,
                amount_paid=breakdown['total'],
            )

        email_sent = send_booking_confirmation_email(booking)

        return Response({
            'success': True,
            'booking_id': booking.id,
            'email_sent': email_sent,
            'payment_status': 'Completed',
            'amount_paid': float(breakdown['total']),
            'seat_numbers': booking.seat_numbers,
            'message': 'Payment confirmed and booking created successfully',
        })

    except stripe.error.StripeError as e:
        return Response({'error': f'Stripe error: {str(e)}'}, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        return Response({'error': f'Server error: {str(e)}'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_payment_config(request):
    return Response({
        'publishable_key': settings.STRIPE_PUBLIC_KEY,
        'currency': 'usd',
    })


@csrf_exempt
@require_POST
def stripe_webhook(request):
    payload = request.body
    sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')
    endpoint_secret = getattr(settings, 'STRIPE_WEBHOOK_SECRET', None)

    try:
        if endpoint_secret:
            event = stripe.Webhook.construct_event(payload, sig_header, endpoint_secret)
        else:
            event = json.loads(payload)
    except ValueError:
        return JsonResponse({'error': 'Invalid payload'}, status=400)
    except stripe.error.SignatureVerificationError:
        return JsonResponse({'error': 'Invalid signature'}, status=400)

    event_type = event.get('type')
    intent_obj = event.get('data', {}).get('object', {})
    intent_id = intent_obj.get('id')

    if event_type == 'payment_intent.succeeded' and intent_id:
        Booking.objects.filter(payment_intent_id=intent_id).exclude(payment_status='Cancelled').update(
            payment_status='Completed'
        )
    elif event_type == 'payment_intent.payment_failed' and intent_id:
        Booking.objects.filter(payment_intent_id=intent_id).exclude(payment_status='Cancelled').update(
            payment_status='Failed'
        )

    return JsonResponse({'status': 'success'})
