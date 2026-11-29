from django.db import models
from flights.models import Flight, User


class Booking(models.Model):
    SEAT_CHOICES = [
        ('Economy', 'Economy'),
        ('Business', 'Business'),
        ('Regular', 'Regular'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bookings')
    flight = models.ForeignKey(Flight, on_delete=models.CASCADE, related_name='bookings')
    return_flight = models.ForeignKey(
        Flight, on_delete=models.CASCADE, related_name='return_bookings', null=True, blank=True
    )
    seat_class = models.CharField(max_length=10, choices=SEAT_CHOICES)
    passenger_count = models.PositiveIntegerField(default=1)
    passenger_names = models.JSONField(default=list, blank=True)
    seat_numbers = models.JSONField(default=list, blank=True)
    contact_email = models.EmailField(blank=True, default='')
    contact_phone = models.CharField(max_length=30, blank=True, default='')
    booking_date = models.DateTimeField(auto_now_add=True)
    payment_status = models.CharField(max_length=20, default='Pending')
    payment_intent_id = models.CharField(max_length=100, blank=True, null=True)
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    stripe_payment_id = models.CharField(max_length=100, blank=True, null=True)

    def __str__(self):
        if self.return_flight:
            return f'{self.user.username} - {self.flight.flight_number}/{self.return_flight.flight_number} - {self.seat_class}'
        return f'{self.user.username} - {self.flight.flight_number} - {self.seat_class}'
