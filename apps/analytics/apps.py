from django.apps import AppConfig


class AnalyticsConfig(AppConfig):
    """Configuration for Performance Analytics and Chart.js APIs."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.analytics"
    verbose_name = "Performance Analytics"
