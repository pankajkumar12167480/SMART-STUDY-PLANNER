from django.apps import AppConfig


class AcademicsConfig(AppConfig):
    """Configuration for Subject and Syllabus Topic management."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.academics"
    verbose_name = "Subjects & Syllabus"
