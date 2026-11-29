from rest_framework import serializers
from .models import Booking


class BookingSerializer(serializers.ModelSerializer):
    flight_number = serializers.ReadOnlyField(source='flight.flight_number')
    return_flight_number = serializers.ReadOnlyField(source='return_flight.flight_number')
    username = serializers.ReadOnlyField(source='user.username')
    flight_details = serializers.SerializerMethodField()

    class Meta:
        model = Booking
        fields = [
            'id', 'user', 'username', 'flight', 'return_flight',
            'flight_number', 'return_flight_number',
            'seat_class', 'passenger_count', 'passenger_names', 'seat_numbers',
            'contact_email', 'contact_phone',
            'booking_date', 'payment_status', 'payment_intent_id',
            'amount_paid', 'flight_details'
        ]
        read_only_fields = ['user', 'booking_date', 'payment_status', 'payment_intent_id', 'amount_paid']

    def validate(self, attrs):
        flight = attrs.get('flight')
        passenger_count = attrs.get('passenger_count', 1)
        seat_numbers = attrs.get('seat_numbers') or []

        if flight and flight.status == 'Cancelled':
            raise serializers.ValidationError({'flight': 'Cannot book a cancelled flight.'})

        if passenger_count < 1 or passenger_count > 9:
            raise serializers.ValidationError({'passenger_count': 'Passenger count must be between 1 and 9.'})

        if seat_numbers:
            normalized = [str(s).upper().strip() for s in seat_numbers]
            if len(normalized) != passenger_count:
                raise serializers.ValidationError({'seat_numbers': f'Please select exactly {passenger_count} seat(s).'})
            if len(set(normalized)) != len(normalized):
                raise serializers.ValidationError({'seat_numbers': 'Duplicate seats selected.'})
            if flight:
                active = Booking.objects.filter(flight=flight).exclude(payment_status__in=['Cancelled', 'Failed'])
                occupied = {str(s).upper() for b in active for s in (b.seat_numbers or [])}
                conflicts = [s for s in normalized if s in occupied]
                if conflicts:
                    raise serializers.ValidationError(
                        {'seat_numbers': f'Seat(s) already occupied: {", ".join(conflicts)}'}
                    )
            attrs['seat_numbers'] = normalized

        return attrs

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
            'status': flight.status,
            'aircraft_type': flight.aircraft_type,
        }
