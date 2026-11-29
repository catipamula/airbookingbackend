from django.urls import path
from rest_framework_simplejwt.views import TokenRefreshView
from .views import (
    AdminAllUsersView,
    AdminBookingsListView,
    AdminFlightDetailView,
    AdminFlightListView,
    AdminFlightStatusUpdateView,
    ApproveUserView,
    ChangePasswordView,
    CurrentUserView,
    CustomTokenObtainPairView,
    FlightDetailView,
    FlightListView,
    FlightSeatsView,
    PendingUsersView,
    RegisterView,
    ValidateSeatsView,
    confirm_payment,
    create_payment_intent,
    get_payment_config,
    stripe_webhook,
    test_api,
)

urlpatterns = [
    path('test/', test_api, name='test_api'),

    path('register/', RegisterView.as_view(), name='register'),
    path('login/', CustomTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('me/', CurrentUserView.as_view(), name='current_user'),
    path('change-password/', ChangePasswordView.as_view(), name='change_password'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    # Flights & Seats
    path('flights/', FlightListView.as_view(), name='flight_list'),
    path('flights/<int:pk>/', FlightDetailView.as_view(), name='flight_detail'),
    path('flights/<int:pk>/seats/', FlightSeatsView.as_view(), name='flight_seats'),
    path('flights/<int:pk>/seats/validate/', ValidateSeatsView.as_view(), name='validate_seats'),

    # Admin user, flight & booking management
    path('admin/users/', AdminAllUsersView.as_view(), name='admin_all_users'),
    path('admin/users/pending/', PendingUsersView.as_view(), name='pending_users'),
    path('admin/users/<int:user_id>/approve/', ApproveUserView.as_view(), name='approve_user'),
    path('admin/flights/', AdminFlightListView.as_view(), name='admin_flights'),
    path('admin/flights/<int:pk>/', AdminFlightDetailView.as_view(), name='admin_flight_detail'),
    path('admin/flights/<int:flight_id>/status/', AdminFlightStatusUpdateView.as_view(), name='update_flight_status'),
    path('admin/bookings/', AdminBookingsListView.as_view(), name='admin_bookings'),

    # Payment URLs
    path('payment/create-intent/', create_payment_intent, name='create-payment-intent'),
    path('payment/confirm/', confirm_payment, name='confirm-payment'),
    path('payment/config/', get_payment_config, name='payment-config'),
    path('payment/webhook/', stripe_webhook, name='stripe-webhook'),
]
