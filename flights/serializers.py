from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from .models import User, Flight, default_seat_config
from bookings.models import Booking


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})
    first_name = serializers.CharField(required=False, allow_blank=True, default='')
    last_name = serializers.CharField(required=False, allow_blank=True, default='')

    class Meta:
        model = User
        fields = ['username', 'email', 'password', 'first_name', 'last_name']

    def validate_email(self, value):
        if value and User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError("A user with this email already exists.")
        return value

    def validate_password(self, value):
        try:
            validate_password(value)
        except DjangoValidationError as exc:
            raise serializers.ValidationError(list(exc.messages))
        return value

    def create(self, validated_data):
        user = User(
            username=validated_data['username'],
            email=validated_data['email'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', ''),
        )
        user.set_password(validated_data['password'])
        user.approval_status = 'Pending'
        user.save()
        return user


class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'first_name', 'last_name', 'password', 'approval_status']
        extra_kwargs = {'password': {'write_only': True}}

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class FlightSerializer(serializers.ModelSerializer):
    available_seats = serializers.SerializerMethodField()

    class Meta:
        model = Flight
        fields = [
            'id', 'airline', 'flight_number', 'origin', 'destination',
            'departure_time', 'arrival_time', 'price', 'status',
            'aircraft_type', 'seat_config', 'available_seats'
        ]

    def get_available_seats(self, obj):
        cfg = obj.seat_config or default_seat_config()
        total_cols = len(cfg.get('columns_left', ['A', 'B', 'C'])) + len(cfg.get('columns_right', ['D', 'E', 'F']))
        total_seats = int(cfg.get('total_rows', 18)) * total_cols
        active_bookings = Booking.objects.filter(flight=obj).exclude(payment_status__in=['Cancelled', 'Failed'])
        occupied = 0
        for b in active_bookings:
            occupied += len(b.seat_numbers) if b.seat_numbers else b.passenger_count
        return max(0, total_seats - occupied)


class AdminUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name',
            'approval_status', 'is_staff', 'date_joined', 'last_login'
        ]


class AdminFlightSerializer(serializers.ModelSerializer):
    class Meta:
        model = Flight
        fields = '__all__'
