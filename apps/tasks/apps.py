from django.apps import AppConfig


class TasksConfig(AppConfig):
    """Configuration for Tasks and Assignments management."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.tasks"
    verbose_name = "Tasks & Assignments"
