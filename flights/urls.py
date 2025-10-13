from django.urls import path
from .views import (
    RegisterView, CustomTokenObtainPairView, FlightListView, FlightDetailView, 
    PendingUsersView, ApproveUserView, AdminFlightListView, AdminFlightStatusUpdateView,
    create_payment_intent, confirm_payment, get_payment_config, stripe_webhook,
    test_api
)
from rest_framework_simplejwt.views import TokenRefreshView

urlpatterns = [
    # Test endpoint
    path('test/', test_api, name='test_api'),
    
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', CustomTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),

    # Flights
    path('flights/', FlightListView.as_view(), name='flight_list'),
    path('flights/<int:pk>/', FlightDetailView.as_view(), name='flight_detail'),

    # Admin user management
    path('admin/users/pending/', PendingUsersView.as_view(), name='pending_users'),
    path('admin/users/<int:user_id>/approve/', ApproveUserView.as_view(), name='approve_user'),

    # Admin flight management
    path('admin/flights/', AdminFlightListView.as_view(), name='admin_flights'),
    path('admin/flights/<int:flight_id>/status/', AdminFlightStatusUpdateView.as_view(), name='update_flight_status'),
    
    # Payment URLs
    path('payment/create-intent/', create_payment_intent, name='create-payment-intent'),
    path('payment/confirm/', confirm_payment, name='confirm-payment'),
    path('payment/config/', get_payment_config, name='payment-config'),
    path('payment/webhook/', stripe_webhook, name='stripe-webhook'),
]
