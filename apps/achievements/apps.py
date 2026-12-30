from django.apps import AppConfig


class AchievementsConfig(AppConfig):
    """Configuration for Study Streaks and Achievement Badges."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.achievements"
    verbose_name = "Streaks & Achievements"
