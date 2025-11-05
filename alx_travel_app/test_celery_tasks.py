#!/usr/bin/env python
"""
Test script for Celery background tasks.

This script tests the email notification tasks to ensure they work correctly.
Run this after setting up Celery and RabbitMQ.

Usage:
    python manage.py shell < test_celery_tasks.py
"""

import os
import sys
import django
from django.contrib.auth.models import User
from listings.models import Listing, Booking
from listings.tasks import send_booking_confirmation_email, send_host_notification_email
from decimal import Decimal
from datetime import date, timedelta

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'alx_travel_app.settings')
django.setup()

def create_test_data():
    """Create test users, listing, and booking for testing."""
    print("Creating test data...")
    
    # Create test users
    host_user, created = User.objects.get_or_create(
        username='testhost',
        defaults={
            'email': 'host@example.com',
            'first_name': 'Test',
            'last_name': 'Host'
        }
    )
    
    guest_user, created = User.objects.get_or_create(
        username='testguest',
        defaults={
            'email': 'guest@example.com',
            'first_name': 'Test',
            'last_name': 'Guest'
        }
    )
    
    # Create test listing
    listing, created = Listing.objects.get_or_create(
        title='Test Beach House',
        defaults={
            'description': 'A beautiful beach house for testing',
            'location': 'Test Beach, Test City',
            'price_per_night': Decimal('150.00'),
            'max_guests': 4,
            'bedrooms': 2,
            'bathrooms': 2,
            'host': host_user,
            'amenities': ['WiFi', 'Kitchen', 'Beach Access']
        }
    )
    
    # Create test booking
    booking = Booking.objects.create(
        listing=listing,
        guest=guest_user,
        check_in_date=date.today() + timedelta(days=7),
        check_out_date=date.today() + timedelta(days=10),
        number_of_guests=2,
        total_price=Decimal('450.00'),  # 3 nights * $150
        special_requests='Please provide extra towels'
    )
    
    print(f"Created booking ID: {booking.id}")
    return booking

def test_celery_tasks():
    """Test Celery email tasks."""
    print("Testing Celery email tasks...")
    
    # Create test data
    booking = create_test_data()
    
    print(f"Testing with booking ID: {booking.id}")
    
    # Test booking confirmation email
    print("Sending booking confirmation email...")
    try:
        result = send_booking_confirmation_email.delay(booking.id)
        print(f"Booking confirmation task ID: {result.id}")
        print("Task submitted successfully!")
    except Exception as e:
        print(f"Error sending booking confirmation: {e}")
    
    # Test host notification email
    print("Sending host notification email...")
    try:
        result = send_host_notification_email.delay(booking.id)
        print(f"Host notification task ID: {result.id}")
        print("Task submitted successfully!")
    except Exception as e:
        print(f"Error sending host notification: {e}")
    
    print("\nTest completed!")
    print("Check your email backend (console or configured SMTP) for the emails.")
    print("Also check Celery worker logs to see task execution.")

def test_synchronous_tasks():
    """Test tasks synchronously (without Celery) for debugging."""
    print("Testing tasks synchronously...")
    
    # Create test data
    booking = create_test_data()
    
    print(f"Testing with booking ID: {booking.id}")
    
    # Test booking confirmation email synchronously
    print("Sending booking confirmation email (sync)...")
    try:
        result = send_booking_confirmation_email(booking.id)
        print(f"Result: {result}")
    except Exception as e:
        print(f"Error: {e}")
    
    # Test host notification email synchronously
    print("Sending host notification email (sync)...")
    try:
        result = send_host_notification_email(booking.id)
        print(f"Result: {result}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    print("ALX Travel App - Celery Tasks Test")
    print("=" * 40)
    
    # Test synchronously first (for debugging)
    test_synchronous_tasks()
    
    print("\n" + "=" * 40)
    
    # Test with Celery (asynchronously)
    test_celery_tasks()
    
    print("\nTo monitor tasks, run:")
    print("celery -A alx_travel_app flower  # Web-based monitoring")
    print("celery -A alx_travel_app events  # Command-line monitoring")
