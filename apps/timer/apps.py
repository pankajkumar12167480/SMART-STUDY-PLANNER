from django.apps import AppConfig


class TimerConfig(AppConfig):
    """Configuration for Pomodoro Timer and Study Time Tracking."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.timer"
    verbose_name = "Pomodoro & Study Sessions"
