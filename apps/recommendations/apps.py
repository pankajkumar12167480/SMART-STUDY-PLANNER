from django.apps import AppConfig


class RecommendationsConfig(AppConfig):
    """Configuration for Smart Study Recommendations."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.recommendations"
    verbose_name = "Smart Recommendations"
