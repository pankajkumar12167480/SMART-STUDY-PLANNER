from django.apps import AppConfig


class DashboardConfig(AppConfig):
    """Configuration for the Student Dashboard module."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.dashboard"
    verbose_name = "Student Dashboard"
