from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from rest_framework import generics, status
from rest_framework.response import Response
from rest_framework.views import APIView

from flights.permissions import IsApprovedUser
from .models import Booking
from .serializers import BookingSerializer
from .services.pdf_ticket_service import generate_flight_ticket_pdf


class BookingListCreateView(generics.ListCreateAPIView):
    """List user's bookings or create a booking."""
    serializer_class = BookingSerializer
    permission_classes = [IsApprovedUser]

    def get_queryset(self):
        return (
            Booking.objects.filter(user=self.request.user)
            .select_related('flight', 'return_flight')
            .order_by('-booking_date')
        )

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class BookingDetailView(generics.RetrieveAPIView):
    """Retrieve booking details for the authenticated owner."""
    serializer_class = BookingSerializer
    permission_classes = [IsApprovedUser]

    def get_queryset(self):
        return Booking.objects.filter(user=self.request.user)


class BookingCancelView(APIView):
    """Cancel user's own booking and release reserved seats."""
    permission_classes = [IsApprovedUser]

    def post(self, request, pk):
        booking = get_object_or_404(Booking, pk=pk, user=request.user)
        if booking.payment_status == 'Cancelled':
            return Response({'detail': 'Booking is already cancelled.'}, status=status.HTTP_400_BAD_REQUEST)
        booking.payment_status = 'Cancelled'
        booking.save(update_fields=['payment_status'])
        return Response({'message': 'Booking cancelled successfully.', 'payment_status': 'Cancelled'})


class BookingTicketPDFView(APIView):
    """
    Generate and serve a genuine PDF flight ticket for an eligible confirmed booking.
    GET /api/bookings/<pk>/ticket/pdf/
    """
    permission_classes = [IsApprovedUser]

    def get(self, request, pk):
        booking = get_object_or_404(
            Booking.objects.select_related('user', 'flight'),
            pk=pk,
            user=request.user,
        )
        if booking.payment_status != 'Completed':
            return Response(
                {'error': f'Ticket PDF is only available for confirmed bookings (current status: {booking.payment_status}).'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        pdf_bytes = generate_flight_ticket_pdf(booking)
        disposition = 'inline' if request.query_params.get('inline') == '1' else 'attachment'
        filename = f"Flight_Ticket_BKG{booking.id}.pdf"
        response = HttpResponse(pdf_bytes, content_type='application/pdf')
        response['Content-Disposition'] = f'{disposition}; filename="{filename}"'
        return response
