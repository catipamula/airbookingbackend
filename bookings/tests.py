from decimal import Decimal
from django.core import mail
from django.test import override_settings
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from flights.models import Flight, User
from .models import Booking
from .services.email_service import send_booking_confirmation_email


class BookingPDFAndSMTPTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='flyer1',
            email='flyer1@example.com',
            password='UserPass123!',
            approval_status='Approved',
        )
        self.other_user = User.objects.create_user(
            username='flyer2',
            email='flyer2@example.com',
            password='UserPass123!',
            approval_status='Approved',
        )
        self.flight = Flight.objects.create(
            airline='Air India',
            flight_number='AI777',
            origin='Hyderabad',
            destination='Delhi',
            departure_time=timezone.now() + timezone.timedelta(days=3),
            arrival_time=timezone.now() + timezone.timedelta(days=3, hours=2),
            price=Decimal('150.00'),
            status='On Time',
        )
        self.confirmed_booking = Booking.objects.create(
            user=self.user,
            flight=self.flight,
            seat_class='Economy',
            passenger_count=2,
            passenger_names=['Alice Johnson', 'Bob Johnson'],
            seat_numbers=['12A', '12B'],
            contact_email='flyer1@example.com',
            payment_status='Completed',
            payment_intent_id='pi_demo_test123',
            amount_paid=Decimal('336.00'),
        )
        self.pending_booking = Booking.objects.create(
            user=self.user,
            flight=self.flight,
            seat_class='Economy',
            passenger_count=1,
            payment_status='Pending',
        )

    def test_confirmed_booking_pdf_download(self):
        self.client.force_authenticate(user=self.user)
        res = self.client.get(f'/api/bookings/{self.confirmed_booking.id}/ticket/pdf/')
        self.assertEqual(res.status_code, status.HTTP_200_OK)
        self.assertEqual(res['Content-Type'], 'application/pdf')
        self.assertIn(f'Flight_Ticket_BKG{self.confirmed_booking.id}.pdf', res['Content-Disposition'])
        self.assertTrue(res.content.startswith(b'%PDF-'))

    def test_unconfirmed_booking_pdf_rejected(self):
        self.client.force_authenticate(user=self.user)
        res = self.client.get(f'/api/bookings/{self.pending_booking.id}/ticket/pdf/')
        self.assertEqual(res.status_code, status.HTTP_400_BAD_REQUEST)

    def test_other_user_cannot_download_pdf(self):
        self.client.force_authenticate(user=self.other_user)
        res = self.client.get(f'/api/bookings/{self.confirmed_booking.id}/ticket/pdf/')
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

    def test_invalid_booking_id_returns_404(self):
        self.client.force_authenticate(user=self.user)
        res = self.client.get('/api/bookings/999999/ticket/pdf/')
        self.assertEqual(res.status_code, status.HTTP_404_NOT_FOUND)

    def test_unauthenticated_download_rejected(self):
        res = self.client.get(f'/api/bookings/{self.confirmed_booking.id}/ticket/pdf/')
        self.assertEqual(res.status_code, status.HTTP_401_UNAUTHORIZED)

    @override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')
    def test_smtp_confirmation_email_with_pdf_attachment(self):
        sent = send_booking_confirmation_email(self.confirmed_booking)
        self.assertTrue(sent)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn(f'AB{self.confirmed_booking.id:06d}', mail.outbox[0].subject)
        self.assertEqual(len(mail.outbox[0].attachments), 1)
        filename, content, mime = mail.outbox[0].attachments[0]
        self.assertEqual(filename, f'Flight_Ticket_BKG{self.confirmed_booking.id}.pdf')
        self.assertEqual(mime, 'application/pdf')
        self.assertTrue(content.startswith(b'%PDF-'))
