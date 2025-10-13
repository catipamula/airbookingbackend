from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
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
        # Return bookings only for the logged-in user
        return Booking.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        # Automatically associate booking with the logged-in user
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
