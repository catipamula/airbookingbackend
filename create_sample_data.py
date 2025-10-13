#!/usr/bin/env python3
"""
Script to create sample data for testing the API
Run this from the airbookingbackend directory
"""

import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'airbookingbackend.settings')
django.setup()

from flights.models import Flight, User
from bookings.models import Booking

def create_sample_data():
    """Create sample flights and users for testing"""
    print("🚀 Creating sample data...")
    
    # Create sample flights
    flights_data = [
        {
            'airline': 'Air India',
            'flight_number': 'AI101',
            'origin': 'Mumbai',
            'destination': 'Delhi',
            'departure_time': '2024-02-01T08:00:00Z',
            'arrival_time': '2024-02-01T10:30:00Z',
            'price': 4500.00,
            'status': 'On Time'
        },
        {
            'airline': 'IndiGo',
            'flight_number': '6E123',
            'origin': 'Bangalore',
            'destination': 'Chennai',
            'departure_time': '2024-02-01T14:00:00Z',
            'arrival_time': '2024-02-01T15:30:00Z',
            'price': 3200.00,
            'status': 'On Time'
        },
        {
            'airline': 'SpiceJet',
            'flight_number': 'SG456',
            'origin': 'Delhi',
            'destination': 'Goa',
            'departure_time': '2024-02-01T16:00:00Z',
            'arrival_time': '2024-02-01T18:30:00Z',
            'price': 6800.00,
            'status': 'On Time'
        },
        {
            'airline': 'Vistara',
            'flight_number': 'UK789',
            'origin': 'Kolkata',
            'destination': 'Mumbai',
            'departure_time': '2024-02-01T20:00:00Z',
            'arrival_time': '2024-02-01T22:45:00Z',
            'price': 5200.00,
            'status': 'On Time'
        }
    ]
    
    for flight_data in flights_data:
        flight, created = Flight.objects.get_or_create(
            flight_number=flight_data['flight_number'],
            defaults=flight_data
        )
        if created:
            print(f"   ✅ Created flight: {flight.airline} {flight.flight_number}")
        else:
            print(f"   ⚠️  Flight already exists: {flight.airline} {flight.flight_number}")
    
    print(f"\n📊 Total flights in database: {Flight.objects.count()}")
    
    # Create a test user
    test_user, created = User.objects.get_or_create(
        username='testuser',
        defaults={
            'email': 'test@example.com',
            'approval_status': 'Approved'
        }
    )
    if created:
        test_user.set_password('testpass123')
        test_user.save()
        print(f"   ✅ Created test user: {test_user.username}")
    else:
        print(f"   ⚠️  Test user already exists: {test_user.username}")
    
    print(f"\n📊 Total users in database: {User.objects.count()}")

if __name__ == "__main__":
    create_sample_data()
