from rest_framework import serializers
from .models import Booking

class BookingSerializer(serializers.ModelSerializer):
    flight_number = serializers.ReadOnlyField(source='flight.flight_number')
    return_flight_number = serializers.ReadOnlyField(source='return_flight.flight_number')
    flight_details = serializers.SerializerMethodField()

    class Meta:
        model = Booking
        fields = [
            'id', 'user', 'flight', 'return_flight',
            'flight_number', 'return_flight_number',
            'seat_class', 'passenger_count', 'passenger_names',
            'booking_date', 'payment_status', 'payment_intent_id',
            'amount_paid', 'flight_details'
        ]
        read_only_fields = ['user', 'booking_date', 'payment_status', 'payment_intent_id', 'amount_paid']

    def get_flight_details(self, obj):
        """Include flight details in the booking response"""
        flight = obj.flight
        return {
            'id': flight.id,
            'airline': flight.airline,
            'flight_number': flight.flight_number,
            'origin': flight.origin,
            'destination': flight.destination,
            'departure_time': flight.departure_time,
            'arrival_time': flight.arrival_time,
            'price': flight.price,
            'status': flight.status
        }
