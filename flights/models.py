from django.contrib.auth.models import AbstractUser
from django.db import models


def default_seat_config():
    return {
        "layout": "3-3",
        "columns_left": ["A", "B", "C"],
        "columns_right": ["D", "E", "F"],
        "total_rows": 18,
        "business_rows": [1, 2, 3],
        "exit_rows": [10, 11],
        "extra_legroom_fee": 15.0,
        "business_seat_fee": 45.0,
    }


class User(AbstractUser):
    APPROVAL_STATUS_CHOICES = [
        ('Pending', 'Pending'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected')
    ]
    approval_status = models.CharField(max_length=10, choices=APPROVAL_STATUS_CHOICES, default='Pending')

    def __str__(self):
        return self.username


class Flight(models.Model):
    airline = models.CharField(max_length=100)
    flight_number = models.CharField(max_length=20, unique=True)
    origin = models.CharField(max_length=100)
    destination = models.CharField(max_length=100)
    departure_time = models.DateTimeField()
    arrival_time = models.DateTimeField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, default='On Time')  # On Time / Delayed / Cancelled
    aircraft_type = models.CharField(max_length=80, default='Boeing 737-800')
    seat_config = models.JSONField(default=default_seat_config, blank=True)

    def __str__(self):
        return f'{self.airline} - {self.flight_number}'
