"""Models for student assignments and academic tasks."""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.utils import timezone

from apps.academics.models import Subject
from apps.core.models import TimeStampedModel


class Task(TimeStampedModel):
    """Assignment, reading, or academic task tracked by a student."""

    TYPE_CHOICES = [
        ("assignment", "Assignment"),
        ("project", "Project"),
        ("reading", "Reading"),
        ("revision", "Revision"),
        ("other", "Other"),
    ]

    PRIORITY_CHOICES = [
        ("low", "Low"),
        ("medium", "Medium"),
        ("high", "High"),
        ("urgent", "Urgent"),
    ]

    STATUS_CHOICES = [
        ("todo", "To Do"),
        ("in_progress", "In Progress"),
        ("completed", "Completed"),
    ]

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="tasks",
    )
    subject = models.ForeignKey(
        Subject,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="tasks",
    )
    title = models.CharField(max_length=180)
    description = models.TextField(blank=True)
    task_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default="assignment")
    priority = models.CharField(max_length=12, choices=PRIORITY_CHOICES, default="medium")
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="todo")
    due_date = models.DateTimeField()
    estimated_minutes = models.PositiveIntegerField(
        default=60,
        validators=[MinValueValidator(5), MaxValueValidator(1440)],
    )
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = [
            models.Case(
                models.When(status="todo", then=models.Value(0)),
                models.When(status="in_progress", then=models.Value(1)),
                models.When(status="completed", then=models.Value(2)),
                default=models.Value(3),
                output_field=models.IntegerField(),
            ),
            models.Case(
                models.When(priority="urgent", then=models.Value(0)),
                models.When(priority="high", then=models.Value(1)),
                models.When(priority="medium", then=models.Value(2)),
                models.When(priority="low", then=models.Value(3)),
                default=models.Value(4),
                output_field=models.IntegerField(),
            ),
            "due_date",
        ]
        indexes = [
            models.Index(fields=["student", "status", "due_date"]),
        ]

    def clean(self):
        super().clean()
        self.title = (self.title or "").strip()
        if not self.title:
            raise ValidationError({"title": "Task title cannot be empty."})
        if self.subject_id and self.student_id and self.subject.student_id != self.student_id:
            raise ValidationError({"subject": "Selected subject does not belong to your account."})

    def save(self, *args, **kwargs):
        if self.status == "completed":
            if self.completed_at is None:
                self.completed_at = timezone.now()
        else:
            self.completed_at = None

        update_fields = kwargs.get("update_fields")
        if update_fields is not None:
            fields = set(update_fields)
            if "status" in fields and "completed_at" not in fields:
                fields.add("completed_at")
                kwargs["update_fields"] = list(fields)

        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

    @property
    def is_overdue(self):
        return self.status != "completed" and self.due_date < timezone.now()

    @property
    def priority_tone(self):
        return {
            "urgent": "danger",
            "high": "warning",
            "medium": "info",
            "low": "neutral",
        }.get(self.priority, "neutral")

    @property
    def status_tone(self):
        return {
            "completed": "success",
            "in_progress": "primary",
            "todo": "neutral",
        }.get(self.status, "neutral")
