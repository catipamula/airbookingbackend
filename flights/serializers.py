from rest_framework import serializers
from .models import User, Flight

<<<<<<< HEAD
=======
# --- USER REGISTRATION ---
>>>>>>> 5e42bbf717b0214df6906125f8f06d0845767591
class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, style={'input_type': 'password'})

    class Meta:
        model = User
        fields = ['username', 'email', 'password']

    def create(self, validated_data):
        user = User(
            username=validated_data['username'],
            email=validated_data['email'],
        )
        user.set_password(validated_data['password'])
<<<<<<< HEAD
        user.approval_status = 'Pending' 
        user.save()
        return user


=======
        user.approval_status = 'Pending'  # default pending
        user.save()
        return user

# --- USER LOGIN RESPONSE ---
>>>>>>> 5e42bbf717b0214df6906125f8f06d0845767591
class LoginSerializer(serializers.Serializer):
    username = serializers.CharField()
    password = serializers.CharField(write_only=True)


<<<<<<< HEAD

=======
# User Registration
>>>>>>> 5e42bbf717b0214df6906125f8f06d0845767591
class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'password', 'approval_status']
        extra_kwargs = {'password': {'write_only': True}}

    def create(self, validated_data):
        user = User.objects.create_user(**validated_data)
        return user

<<<<<<< HEAD
=======
# Flight Serializer
>>>>>>> 5e42bbf717b0214df6906125f8f06d0845767591
class FlightSerializer(serializers.ModelSerializer):
    class Meta:
        model = Flight
        fields = '__all__'

<<<<<<< HEAD
=======


>>>>>>> 5e42bbf717b0214df6906125f8f06d0845767591
class AdminUserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username', 'email', 'approval_status', 'is_staff']

class AdminFlightSerializer(serializers.ModelSerializer):
    class Meta:
        model = Flight
        fields = '__all__'
