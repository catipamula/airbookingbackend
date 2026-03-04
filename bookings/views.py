from rest_framework import generics
from .models import Booking
from .serializers import BookingSerializer
from flights.permissions import IsApprovedUser


# -----------------------------
# List/Create Booking
# -----------------------------
class BookingListCreateView(generics.ListCreateAPIView):
    """
    Allows an approved user to:
    - List all their bookings
    - Create a new booking
    """
    serializer_class = BookingSerializer
    permission_classes = [IsApprovedUser]

    def get_queryset(self):
        return Booking.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


# -----------------------------
# Booking Detail
# -----------------------------
class BookingDetailView(generics.RetrieveAPIView):
    """
    Retrieve booking details for a specific booking.
    Only accessible to the user who owns the booking.
    """
    serializer_class = BookingSerializer
    permission_classes = [IsApprovedUser]

    def get_queryset(self):
        # Ensure the user can only access their own bookings
        return Booking.objects.filter(user=self.request.user)
