from django.apps import AppConfig


class AccountsConfig(AppConfig):
    """Configuration for student authentication and profile management."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.accounts"
    verbose_name = "Accounts & Student Profiles"

    def ready(self):
        import apps.accounts.signals  # noqa: F401
