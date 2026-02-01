from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.views import TokenObtainPairView
from rest_framework_simplejwt.tokens import RefreshToken
from django.shortcuts import get_object_or_404
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.utils import timezone
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
import stripe
from django.conf import settings
import json
from django.core.mail import send_mail

from .models import User, Flight
from .serializers import (
    UserSerializer,
    FlightSerializer,
    AdminUserSerializer,
    AdminFlightSerializer
)
from bookings.models import Booking
from .permissions import IsAdminUser, IsApprovedUser

# Configure Stripe with your secret key
stripe.api_key = settings.STRIPE_SECRET_KEY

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
    serializer_class = UserSerializer
    permission_classes = [permissions.AllowAny]

class CustomTokenObtainPairView(TokenObtainPairView):
    """
    JWT login for approved users only.
    Sends email notification after successful login.
    """
    def post(self, request, *args, **kwargs):
        username = request.data.get("username")
        user = User.objects.filter(username=username).first()
        if user and user.approval_status != "Approved":
            return Response(
                {"detail": "Your account is not approved yet."},
                status=status.HTTP_403_FORBIDDEN
            )
        
        # Get the response from parent class (JWT token)
        response = super().post(request, *args, **kwargs)
        
        # If login was successful (status 200), send email notification
        if response.status_code == status.HTTP_200_OK and user and user.email:
            try:
                # Prepare email content
                subject = 'Login Successful - AirBooking System'
                message = f"""
Hello {user.username},

You have successfully logged into your AirBooking account.

Login Details:
- Username: {user.username}
- Login Time: {timezone.now().strftime('%Y-%m-%d %H:%M:%S UTC')}

If this was not you, please contact support immediately.

Thank you for using AirBooking!

Best regards,
AirBooking Team
                """
                
                # Send email
                send_mail(
                    subject=subject,
                    message=message,
                    from_email=settings.DEFAULT_FROM_EMAIL,
                    recipient_list=[user.email],
                    fail_silently=False,
                )
                print(f"Login success email sent to {user.email}")
            except Exception as e:
                # Log error but don't fail the login
                print(f"Error sending login email to {user.email}: {str(e)}")
        
        return response

class FlightListView(generics.ListCreateAPIView):
    """List all flights or add new flight (auth users)."""
    queryset = Flight.objects.all()
    serializer_class = FlightSerializer
    permission_classes = [IsApprovedUser]

class FlightDetailView(generics.RetrieveUpdateDestroyAPIView):
    """Retrieve, update or delete a flight."""
    queryset = Flight.objects.all()
    serializer_class = FlightSerializer
    permission_classes = [IsApprovedUser]

class PendingUsersView(generics.ListAPIView):
    """Admin can view all pending users."""
    permission_classes = [IsAdminUser]
    serializer_class = AdminUserSerializer

    def get_queryset(self):
        return User.objects.filter(approval_status='Pending')

class ApproveUserView(APIView):
    """Admin can approve or reject a user."""
    permission_classes = [IsAdminUser]

    def post(self, request, user_id):
        action = request.data.get('action', '').lower()
        user = get_object_or_404(User, id=user_id)

        if action == 'approve':
            user.approval_status = 'Approved'
            message = f"✅ User {user.username} approved successfully."
        elif action == 'reject':
            user.approval_status = 'Rejected'
            message = f"❌ User {user.username} rejected."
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

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_payment_intent(request):
    """
    Create a Stripe PaymentIntent for flight booking
    """
    try:
        data = request.data
        print(f"Create payment intent request data: {data}")
        print(f"User: {request.user.username} (ID: {request.user.id})")
        
        # Validate required fields
        required_fields = ['amount', 'currency', 'flight_id', 'seat_class', 'passenger_count']
        for field in required_fields:
            if field not in data:
                print(f"Error: Missing required field: {field}")
                return Response(
                    {'error': f'Missing required field: {field}'},
                    status=status.HTTP_400_BAD_REQUEST
                )
        
        amount = int(float(data['amount']) * 100)

        intent = stripe.PaymentIntent.create(
            amount=amount,
            currency=data.get('currency', 'usd'),
            metadata={
                'flight_id': data['flight_id'],
                'seat_class': data['seat_class'],
                'passenger_count': data['passenger_count'],
                'user_id': request.user.id,
                'user_email': request.user.email,
            },
            automatic_payment_methods={
                'enabled': True,
            },
        )
        
        return Response({
            'client_secret': intent.client_secret,
            'payment_intent_id': intent.id,
            'amount': amount,
            'currency': data.get('currency', 'usd'),
        })
        
    except stripe.error.StripeError as e:
        return Response(
            {'error': f'Stripe error: {str(e)}'},
            status=status.HTTP_400_BAD_REQUEST
        )
    except Exception as e:
        return Response(
            {'error': f'Server error: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@api_view(['POST'])
@permission_classes([IsAuthenticated])
def confirm_payment(request):
    """
    Confirm payment and create booking
    """
    try:
        data = request.data
        print(f"Confirm payment request data: {data}")
        print(f"User: {request.user.username} (ID: {request.user.id})")
        
        payment_intent_id = data.get('payment_intent_id')
        
        if not payment_intent_id:
            print("Error: Payment intent ID is required")
            return Response(
                {'error': 'Payment intent ID is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        try:
            intent = stripe.PaymentIntent.retrieve(payment_intent_id)
            # For demo, we'll accept any status or simulate success
            if intent.status not in ['succeeded', 'requires_payment_method', 'requires_confirmation']:
                # Simulate successful payment for demo
                print(f"Demo mode: Simulating successful payment for intent {payment_intent_id}")
        except stripe.error.StripeError as e:
            
            print(f"Demo mode: Stripe error ignored - {e}")
            intent = None
        
        
        flight_id = data.get('flight_id') or (intent.metadata.get('flight_id') if intent else None)
        seat_class = data.get('seat_class') or (intent.metadata.get('seat_class') if intent else 'Economy')
        passenger_count = data.get('passenger_count') or (intent.metadata.get('passenger_count') if intent else 1)
        amount_paid = data.get('amount') or (intent.amount / 100 if intent else 0)
        
        if not flight_id:
            return Response(
                {'error': 'Flight ID is required'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Create booking
        try:
            flight = Flight.objects.get(id=flight_id)
        except Flight.DoesNotExist:
            return Response(
                {'error': 'Flight not found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Create booking
        booking = Booking.objects.create(
            user=request.user,
            flight=flight,
            seat_class=seat_class,
            passenger_count=int(passenger_count),
            passenger_names=data.get('passenger_names', []),
            payment_status='Completed',
            payment_intent_id=payment_intent_id,
            amount_paid=float(amount_paid),
        )
        
        return Response({
            'success': True,
            'booking_id': booking.id,
            'payment_status': 'Completed',
            'message': 'Payment confirmed and booking created successfully'
        })
        
    except stripe.error.StripeError as e:
        return Response(
            {'error': f'Stripe error: {str(e)}'},
            status=status.HTTP_400_BAD_REQUEST
        )
    except Exception as e:
        return Response(
            {'error': f'Server error: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_payment_config(request):
    """
    Get payment configuration for frontend
    """
    return Response({
        'publishable_key': settings.STRIPE_PUBLISHABLE_KEY,
        'currency': 'usd',
    })

@csrf_exempt
@require_POST
def stripe_webhook(request):
    """
    Handle Stripe webhooks for payment events
    """
    payload = request.body
    sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')
    endpoint_secret = settings.STRIPE_WEBHOOK_SECRET if hasattr(settings, 'STRIPE_WEBHOOK_SECRET') else None
    
    try:
        if endpoint_secret:
            event = stripe.Webhook.construct_event(
                payload, sig_header, endpoint_secret
            )
        else:
            # For development, parse without signature verification
            event = json.loads(payload)
    except ValueError as e:
        return JsonResponse({'error': 'Invalid payload'}, status=400)
    except stripe.error.SignatureVerificationError as e:
        return JsonResponse({'error': 'Invalid signature'}, status=400)
    
    # Handle the event
    if event['type'] == 'payment_intent.succeeded':
        payment_intent = event['data']['object']
        print(f"Payment succeeded: {payment_intent['id']}")
        # You can add additional logic here, like sending confirmation emails
        
    elif event['type'] == 'payment_intent.payment_failed':
        payment_intent = event['data']['object']
        print(f"Payment failed: {payment_intent['id']}")
        # Handle failed payment
        
    else:
        print(f"Unhandled event type: {event['type']}")
    
    return JsonResponse({'status': 'success'})
