"""
Celery application configuration.

Handles background tasks like:
- Order timeout checking
- SMS escalation
- Scheduled notifications
"""
import os
from celery import Celery
from celery.schedules import crontab

# Create Celery app
celery_app = Celery(
    "laundryos",
    broker=os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/1"),
    backend=os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/2"),
)

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Kolkata",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=300,  # 5 minutes max per task
    worker_prefetch_multiplier=1,
    task_acks_late=True,
)

# Beat schedule for periodic tasks
celery_app.conf.beat_schedule = {
    # Check for unresponded orders every minute
    "check-unresponded-orders": {
        "task": "app.tasks.order_timeout.check_unresponded_orders_task",
        "schedule": 60.0,  # Every 60 seconds
    },
    # Send payment reminders every 4 hours
    "send-payment-reminders": {
        "task": "app.tasks.reminders.send_payment_reminders_task",
        "schedule": crontab(minute=0, hour="*/4"),
    },
    # Send pickup reminders every 6 hours
    "send-pickup-reminders": {
        "task": "app.tasks.reminders.send_pickup_reminders_task",
        "schedule": crontab(minute=30, hour="*/6"),
    },
    # Daily analytics aggregation at midnight
    "aggregate-daily-analytics": {
        "task": "app.tasks.analytics.aggregate_daily_stats_task",
        "schedule": crontab(minute=0, hour=0),
    },
}

# Auto-discover tasks from these modules
celery_app.autodiscover_tasks([
    "app.tasks.order_timeout",
    "app.tasks.reminders",
    "app.tasks.analytics",
])
