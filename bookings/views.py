from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView
from django.shortcuts import get_object_or_404
from .models import Booking
from .serializers import BookingSerializer
from flights.permissions import IsApprovedUser

<<<<<<< HEAD

class BookingListCreateView(generics.ListCreateAPIView):
=======
# -----------------------------
# List/Create Booking
# -----------------------------
class BookingListCreateView(generics.ListCreateAPIView):
    """
    Allows an approved user to:
    - List all their bookings
    - Create a new booking
    """
>>>>>>> 5e42bbf717b0214df6906125f8f06d0845767591
    serializer_class = BookingSerializer
    permission_classes = [IsApprovedUser]

    def get_queryset(self):
<<<<<<< HEAD
        return Booking.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


class BookingDetailView(generics.RetrieveAPIView):
=======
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
>>>>>>> 5e42bbf717b0214df6906125f8f06d0845767591
    serializer_class = BookingSerializer
    permission_classes = [IsApprovedUser]

    def get_queryset(self):
<<<<<<< HEAD
=======
        # Ensure the user can only access their own bookings
>>>>>>> 5e42bbf717b0214df6906125f8f06d0845767591
        return Booking.objects.filter(user=self.request.user)
