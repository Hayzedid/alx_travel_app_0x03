"""
Celery configuration for ALX Travel App.

This module sets up Celery for background task processing with RabbitMQ as the message broker.
"""

import os
from celery import Celery

# Set the default Django settings module for the 'celery' program.
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'alx_travel_app.settings')

app = Celery('alx_travel_app')

# Using a string here means the worker doesn't have to serialize
# the configuration object to child processes.
# - namespace='CELERY' means all celery-related configuration keys
#   should have a `CELERY_` prefix.
app.config_from_object('django.conf:settings', namespace='CELERY')

# Load task modules from all registered Django apps.
app.autodiscover_tasks()


@app.task(bind=True, ignore_result=True)
def debug_task(self):
    """Debug task for testing Celery configuration."""
    print(f'Request: {self.request!r}')


# Celery beat schedule for periodic tasks (if needed in the future)
app.conf.beat_schedule = {
    # Example periodic task - can be uncommented and modified as needed
    # 'send-daily-reports': {
    #     'task': 'listings.tasks.send_daily_reports',
    #     'schedule': crontab(hour=9, minute=0),  # Run daily at 9:00 AM
    # },
}

app.conf.timezone = 'UTC'
