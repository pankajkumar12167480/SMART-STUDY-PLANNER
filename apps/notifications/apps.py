from django.apps import AppConfig


class NotificationsConfig(AppConfig):
    """Configuration for Notifications and Academic Reminders."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.notifications"
    verbose_name = "Notifications & Reminders"
