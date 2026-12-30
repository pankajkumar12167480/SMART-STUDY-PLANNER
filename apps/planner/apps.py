from django.apps import AppConfig


class PlannerConfig(AppConfig):
    """Configuration for Daily/Weekly Study Planner and Study Goals."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.planner"
    verbose_name = "Study Planner & Goals"
