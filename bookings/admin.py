from django.contrib import admin
from .models import Booking

@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'flight', 'return_flight', 'seat_class', 'booking_date', 'payment_status')
    list_filter = ('seat_class', 'payment_status')
