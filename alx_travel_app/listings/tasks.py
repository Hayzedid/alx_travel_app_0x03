"""
Celery tasks for the listings app.

This module contains background tasks for email notifications and other
asynchronous operations related to bookings and listings.
"""

import logging
from celery import shared_task
from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.utils.html import strip_tags
from django.conf import settings
from django.contrib.auth.models import User

from .models import Booking

# Set up logging
logger = logging.getLogger(__name__)


@shared_task(bind=True, retry_backoff=True, retry_kwargs={'max_retries': 3})
def send_booking_confirmation_email(self, booking_id):
    """
    Send booking confirmation email to the guest.
    
    Args:
        booking_id (int): The ID of the booking to send confirmation for
        
    Returns:
        dict: Result of the email sending operation
    """
    try:
        # Get the booking
        booking = Booking.objects.select_related(
            'listing', 'guest', 'listing__host'
        ).get(id=booking_id)
        
        # Prepare email context
        context = {
            'booking': booking,
            'guest_name': booking.guest.get_full_name() or booking.guest.username,
            'listing_title': booking.listing.title,
            'listing_location': booking.listing.location,
            'host_name': booking.listing.host.get_full_name() or booking.listing.host.username,
            'check_in_date': booking.check_in_date,
            'check_out_date': booking.check_out_date,
            'total_price': booking.total_price,
            'number_of_guests': booking.number_of_guests,
            'special_requests': booking.special_requests,
        }
        
        # Email subject
        subject = f'Booking Confirmation - {booking.listing.title}'
        
        # Create email content
        html_message = f"""
        <html>
        <body>
            <h2>Booking Confirmation</h2>
            <p>Dear {context['guest_name']},</p>
            
            <p>Thank you for your booking! Here are your booking details:</p>
            
            <div style="border: 1px solid #ddd; padding: 20px; margin: 20px 0;">
                <h3>{context['listing_title']}</h3>
                <p><strong>Location:</strong> {context['listing_location']}</p>
                <p><strong>Host:</strong> {context['host_name']}</p>
                <p><strong>Check-in:</strong> {context['check_in_date']}</p>
                <p><strong>Check-out:</strong> {context['check_out_date']}</p>
                <p><strong>Guests:</strong> {context['number_of_guests']}</p>
                <p><strong>Total Price:</strong> ${context['total_price']}</p>
                {f"<p><strong>Special Requests:</strong> {context['special_requests']}</p>" if context['special_requests'] else ""}
            </div>
            
            <p>Your booking status is: <strong>{booking.get_status_display()}</strong></p>
            
            <p>If you have any questions, please don't hesitate to contact us.</p>
            
            <p>Best regards,<br>ALX Travel App Team</p>
        </body>
        </html>
        """
        
        # Plain text version
        plain_message = strip_tags(html_message)
        
        # Send email
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[booking.guest.email],
            html_message=html_message,
            fail_silently=False,
        )
        
        logger.info(f"Booking confirmation email sent successfully for booking {booking_id}")
        
        return {
            'success': True,
            'message': f'Confirmation email sent to {booking.guest.email}',
            'booking_id': booking_id
        }
        
    except Booking.DoesNotExist:
        logger.error(f"Booking with ID {booking_id} not found")
        return {
            'success': False,
            'error': f'Booking with ID {booking_id} not found'
        }
        
    except Exception as exc:
        logger.error(f"Failed to send booking confirmation email for booking {booking_id}: {str(exc)}")
        
        # Retry the task if it fails
        if self.request.retries < self.max_retries:
            logger.info(f"Retrying email task for booking {booking_id} (attempt {self.request.retries + 1})")
            raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))
        
        return {
            'success': False,
            'error': f'Failed to send email after {self.max_retries} retries: {str(exc)}'
        }


@shared_task(bind=True, retry_backoff=True, retry_kwargs={'max_retries': 3})
def send_booking_status_update_email(self, booking_id, old_status, new_status):
    """
    Send email notification when booking status changes.
    
    Args:
        booking_id (int): The ID of the booking
        old_status (str): Previous booking status
        new_status (str): New booking status
        
    Returns:
        dict: Result of the email sending operation
    """
    try:
        # Get the booking
        booking = Booking.objects.select_related(
            'listing', 'guest', 'listing__host'
        ).get(id=booking_id)
        
        # Prepare email context
        context = {
            'booking': booking,
            'guest_name': booking.guest.get_full_name() or booking.guest.username,
            'listing_title': booking.listing.title,
            'old_status': old_status,
            'new_status': new_status,
        }
        
        # Email subject
        subject = f'Booking Status Update - {booking.listing.title}'
        
        # Create email content
        html_message = f"""
        <html>
        <body>
            <h2>Booking Status Update</h2>
            <p>Dear {context['guest_name']},</p>
            
            <p>Your booking status has been updated:</p>
            
            <div style="border: 1px solid #ddd; padding: 20px; margin: 20px 0;">
                <h3>{context['listing_title']}</h3>
                <p><strong>Previous Status:</strong> {old_status.title()}</p>
                <p><strong>Current Status:</strong> <span style="color: #007bff; font-weight: bold;">{new_status.title()}</span></p>
            </div>
            
            <p>If you have any questions about this update, please contact us.</p>
            
            <p>Best regards,<br>ALX Travel App Team</p>
        </body>
        </html>
        """
        
        # Plain text version
        plain_message = strip_tags(html_message)
        
        # Send email
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[booking.guest.email],
            html_message=html_message,
            fail_silently=False,
        )
        
        logger.info(f"Status update email sent successfully for booking {booking_id}")
        
        return {
            'success': True,
            'message': f'Status update email sent to {booking.guest.email}',
            'booking_id': booking_id
        }
        
    except Booking.DoesNotExist:
        logger.error(f"Booking with ID {booking_id} not found")
        return {
            'success': False,
            'error': f'Booking with ID {booking_id} not found'
        }
        
    except Exception as exc:
        logger.error(f"Failed to send status update email for booking {booking_id}: {str(exc)}")
        
        # Retry the task if it fails
        if self.request.retries < self.max_retries:
            logger.info(f"Retrying status update email task for booking {booking_id} (attempt {self.request.retries + 1})")
            raise self.retry(exc=exc, countdown=60 * (2 ** self.request.retries))
        
        return {
            'success': False,
            'error': f'Failed to send email after {self.max_retries} retries: {str(exc)}'
        }


@shared_task
def send_host_notification_email(booking_id):
    """
    Send notification email to the host when a new booking is created.
    
    Args:
        booking_id (int): The ID of the booking
        
    Returns:
        dict: Result of the email sending operation
    """
    try:
        # Get the booking
        booking = Booking.objects.select_related(
            'listing', 'guest', 'listing__host'
        ).get(id=booking_id)
        
        # Prepare email context
        context = {
            'booking': booking,
            'host_name': booking.listing.host.get_full_name() or booking.listing.host.username,
            'guest_name': booking.guest.get_full_name() or booking.guest.username,
            'listing_title': booking.listing.title,
        }
        
        # Email subject
        subject = f'New Booking Received - {booking.listing.title}'
        
        # Create email content
        html_message = f"""
        <html>
        <body>
            <h2>New Booking Received</h2>
            <p>Dear {context['host_name']},</p>
            
            <p>You have received a new booking for your listing:</p>
            
            <div style="border: 1px solid #ddd; padding: 20px; margin: 20px 0;">
                <h3>{context['listing_title']}</h3>
                <p><strong>Guest:</strong> {context['guest_name']}</p>
                <p><strong>Check-in:</strong> {booking.check_in_date}</p>
                <p><strong>Check-out:</strong> {booking.check_out_date}</p>
                <p><strong>Guests:</strong> {booking.number_of_guests}</p>
                <p><strong>Total Price:</strong> ${booking.total_price}</p>
                <p><strong>Status:</strong> {booking.get_status_display()}</p>
            </div>
            
            <p>Please log in to your account to review and manage this booking.</p>
            
            <p>Best regards,<br>ALX Travel App Team</p>
        </body>
        </html>
        """
        
        # Plain text version
        plain_message = strip_tags(html_message)
        
        # Send email
        send_mail(
            subject=subject,
            message=plain_message,
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[booking.listing.host.email],
            html_message=html_message,
            fail_silently=False,
        )
        
        logger.info(f"Host notification email sent successfully for booking {booking_id}")
        
        return {
            'success': True,
            'message': f'Host notification email sent to {booking.listing.host.email}',
            'booking_id': booking_id
        }
        
    except Booking.DoesNotExist:
        logger.error(f"Booking with ID {booking_id} not found")
        return {
            'success': False,
            'error': f'Booking with ID {booking_id} not found'
        }
        
    except Exception as exc:
        logger.error(f"Failed to send host notification email for booking {booking_id}: {str(exc)}")
        return {
            'success': False,
            'error': f'Failed to send email: {str(exc)}'
        }
