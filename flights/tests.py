from decimal import Decimal
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from .models import User, Flight
from bookings.models import Booking


class AirBookingAPITests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username='adminuser',
            email='admin@example.com',
            password='AdminPass123!',
            is_staff=True,
            is_superuser=True,
            approval_status='Approved',
        )
        self.approved_user = User.objects.create_user(
            username='approveduser',
            email='approved@example.com',
            password='UserPass123!',
            approval_status='Approved',
        )
        self.pending_user = User.objects.create_user(
            username='pendinguser',
            email='pending@example.com',
            password='UserPass123!',
            approval_status='Pending',
        )
        self.flight = Flight.objects.create(
            airline='IndiGo',
            flight_number='6E202',
            origin='DEL',
            destination='BOM',
            departure_time=timezone.now() + timezone.timedelta(days=2),
            arrival_time=timezone.now() + timezone.timedelta(days=2, hours=2),
            price=Decimal('100.00'),
            status='On Time',
        )

    def test_health_endpoint(self):
        res = self.client.get('/api/auth/test/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res.data['status'], 'success')

    def test_register_forces_pending_status(self):
        res = self.client.post('/api/auth/register/', {
            'username': 'newuser',
            'email': 'new@example.com',
            'password': 'NewUserPass123!',
            'approval_status': 'Approved',
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_201_CREATED)
        user = User.objects.get(username='newuser')
        self.assertEqual(user.approval_status, 'Pending')

        dup_res = self.client.post('/api/auth/register/', {
            'username': 'newuser2',
            'email': 'new@example.com',
            'password': 'NewUserPass123!',
        }, format='json')
        self.assertEqual(dup_res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_pending_user_cannot_login(self):
        res = self.client.post('/api/auth/login/', {
            'username': 'pendinguser',
            'password': 'UserPass123!',
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_403_FORBIDDEN)

    def test_approved_user_login_returns_user_info(self):
        res = self.client.post('/api/auth/login/', {
            'username': 'approveduser',
            'password': 'UserPass123!',
        }, format='json')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertIn('access', res.data)
        self.assertEqual(res.data['user']['username'], 'approveduser')
        self.assertFalse(res.data['user']['is_staff'])

    def test_flights_public_read_and_admin_write(self):
        res = self.client.get('/api/auth/flights/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(res.data), 1)

        self.client.force_authenticate(user=self.approved_user)
        res_user_post = self.client.post('/api/auth/flights/', {
            'airline': 'TestAir',
            'flight_number': 'TA999',
            'origin': 'BLR',
            'destination': 'HYD',
            'departure_time': timezone.now().isoformat(),
            'arrival_time': (timezone.now() + timezone.timedelta(hours=1)).isoformat(),
            'price': '200.00',
        }, format='json')
        self.assertEqual(res_user_post.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(user=self.admin)
        res_admin_post = self.client.post('/api/auth/flights/', {
            'airline': 'TestAir',
            'flight_number': 'TA999',
            'origin': 'BLR',
            'destination': 'HYD',
            'departure_time': timezone.now().isoformat(),
            'arrival_time': (timezone.now() + timezone.timedelta(hours=1)).isoformat(),
            'price': '200.00',
        }, format='json')
        self.assertEqual(res_admin_post.status_code, status.HTTP_201_CREATED)

    def test_admin_approve_pending_user(self):
        self.client.force_authenticate(user=self.admin)
        pending_res = self.client.get('/api/auth/admin/users/pending/')
        self.assertEqual(pending_res.status_code, status.HTTP_200_OK)
        self.assertIn('date_joined', pending_res.data[0])

        approve_res = self.client.post(
            f'/api/auth/admin/users/{self.pending_user.id}/approve/',
            {'action': 'approve'},
            format='json',
        )
        self.assertEqual(approve_res.status_code, status.HTTP_200_OK)
        self.pending_user.refresh_from_db()
        self.assertEqual(self.pending_user.approval_status, 'Approved')

    def test_payment_intent_and_confirm_creates_single_booking(self):
        self.client.force_authenticate(user=self.approved_user)
        intent_res = self.client.post('/api/auth/payment/create-intent/', {
            'flight_id': self.flight.id,
            'seat_class': 'Business',
            'passenger_count': 2,
            'seat_numbers': ['1A', '1B'],
            'currency': 'usd',
        }, format='json')
        self.assertEqual(intent_res.status_code, status.HTTP_200_OK)
        # (100 * 1.5 * 2 = 300) + (45 * 2 = 90) = 390 + 12% tax (46.80) = 436.80
        self.assertEqual(intent_res.data['total_amount'], 436.8)

        confirm_res = self.client.post('/api/auth/payment/confirm/', {
            'payment_intent_id': intent_res.data['payment_intent_id'],
            'flight_id': self.flight.id,
            'seat_class': 'Business',
            'passenger_count': 2,
            'seat_numbers': ['1A', '1B'],
            'passenger_names': ['Alice', 'Bob'],
            'amount': 1.00,  # tampered amount should be ignored
        }, format='json')
        self.assertEqual(confirm_res.status_code, status.HTTP_200_OK)
        self.assertEqual(confirm_res.data['amount_paid'], 436.8)
        self.assertEqual(Booking.objects.filter(user=self.approved_user).count(), 1)

        # Attempting to book already occupied seat 1A with a new intent must fail with 409 Conflict
        conflict_res = self.client.post('/api/auth/payment/create-intent/', {
            'flight_id': self.flight.id,
            'seat_class': 'Business',
            'passenger_count': 1,
            'seat_numbers': ['1A'],
            'currency': 'usd',
        }, format='json')
        self.assertEqual(conflict_res.status_code, status.HTTP_409_CONFLICT)

        # Idempotent retry should not create a duplicate booking
        retry_res = self.client.post('/api/auth/payment/confirm/', {
            'payment_intent_id': intent_res.data['payment_intent_id'],
            'flight_id': self.flight.id,
            'seat_class': 'Business',
            'passenger_count': 2,
            'seat_numbers': ['1A', '1B'],
        }, format='json')
        self.assertEqual(retry_res.status_code, status.HTTP_200_OK)
        self.assertEqual(Booking.objects.filter(user=self.approved_user).count(), 1)

        trips_res = self.client.get('/api/bookings/')
        self.assertEqual(trips_res.status_code, status.HTTP_200_OK)
        self.assertEqual(len(trips_res.data), 1)
