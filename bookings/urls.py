from django.urls import path
from .views import BookingListCreateView, BookingDetailView

urlpatterns = [
    # List all bookings for the logged-in user or create a new booking
    path('', BookingListCreateView.as_view(), name='booking-list-create'),

    # Retrieve details of a specific booking by ID
    path('<int:pk>/', BookingDetailView.as_view(), name='booking-detail'),
]
