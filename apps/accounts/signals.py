"""Signal handlers for automatic student profile provisioning."""
from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.accounts.models import StudentProfile


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_student_profile(sender, instance, created, **kwargs):
    """Automatically create a StudentProfile whenever a new User is registered."""
    if created:
        StudentProfile.objects.get_or_create(user=instance)
