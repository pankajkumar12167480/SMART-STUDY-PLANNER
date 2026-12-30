"""Models for student notifications and automated study reminders."""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.core.models import TimeStampedModel


class Notification(TimeStampedModel):
    """In-app notification or deadline reminder scoped to a student."""

    CATEGORY_CHOICES = [
        ("task_due", "Assignment Deadline"),
        ("exam_upcoming", "Upcoming Exam"),
        ("goal_alert", "Study Goal Alert"),
        ("achievement", "Achievement Unlocked"),
        ("system", "Workspace Notice"),
    ]

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default="system")
    title = models.CharField(max_length=160)
    message = models.TextField()
    target_url = models.CharField(max_length=255, blank=True)
    source_key = models.CharField(max_length=120, blank=True)
    is_read = models.BooleanField(default=False)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["is_read", "-created_at"]
        indexes = [
            models.Index(fields=["student", "is_read", "-created_at"], name="notif_student_read_created_idx"),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "source_key"],
                condition=~Q(source_key=""),
                name="unique_notification_source_per_student",
            ),
            models.CheckConstraint(
                condition=(
                    Q(is_read=True, read_at__isnull=False)
                    | Q(is_read=False, read_at__isnull=True)
                ),
                name="notif_read_at_consistency",
            ),
        ]

    def clean(self):
        super().clean()
        self.title = (self.title or "").strip()
        if not self.title:
            raise ValidationError({"title": "Notification title cannot be empty."})

    def save(self, *args, **kwargs):
        if self.is_read:
            if self.read_at is None:
                self.read_at = timezone.now()
        else:
            self.read_at = None

        update_fields = kwargs.get("update_fields")
        if update_fields is not None:
            fields = set(update_fields)
            if "is_read" in fields and "read_at" not in fields:
                fields.add("read_at")
                kwargs["update_fields"] = list(fields)

        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.student.username}: {self.title}"

    @property
    def icon_class(self):
        return {
            "task_due": "bi-clock-history",
            "exam_upcoming": "bi-mortarboard-fill",
            "goal_alert": "bi-bullseye",
            "achievement": "bi-trophy-fill",
            "system": "bi-bell-fill",
        }.get(self.category, "bi-bell-fill")

    @property
    def tone(self):
        return {
            "task_due": "warning",
            "exam_upcoming": "danger",
            "goal_alert": "info",
            "achievement": "success",
            "system": "primary",
        }.get(self.category, "primary")
