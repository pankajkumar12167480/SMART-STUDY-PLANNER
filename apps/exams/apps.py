from django.apps import AppConfig


class ExamsConfig(AppConfig):
    """Configuration for Exam Scheduling and Marks Management."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.exams"
    verbose_name = "Exams & Results"
