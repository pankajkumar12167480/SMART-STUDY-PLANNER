"""Models for time-blocked study schedules and academic study goals."""
from datetime import datetime
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import F, Q

from apps.academics.models import Subject
from apps.core.models import TimeStampedModel
from apps.tasks.models import Task


class StudyBlock(TimeStampedModel):
    """Scheduled time block in a student's daily or weekly study plan."""

    STATUS_CHOICES = [
        ("planned", "Planned"),
        ("in_progress", "In Progress"),
        ("completed", "Completed"),
        ("missed", "Missed"),
    ]

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="study_blocks",
    )
    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name="study_blocks",
    )
    task = models.ForeignKey(
        Task,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="study_blocks",
    )
    title = models.CharField(max_length=160)
    scheduled_date = models.DateField()
    start_time = models.TimeField()
    end_time = models.TimeField()
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="planned")
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["scheduled_date", "start_time"]
        indexes = [
            models.Index(fields=["student", "scheduled_date"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(end_time__gt=F("start_time")),
                name="studyblock_end_time_after_start_time",
            ),
        ]

    def clean(self):
        super().clean()
        self.title = (self.title or "").strip()
        if not self.title:
            raise ValidationError({"title": "Study block title cannot be empty."})

        if self.start_time and self.end_time and self.end_time <= self.start_time:
            raise ValidationError({"end_time": "End time must be after start time."})

        if self.subject_id and self.student_id and self.subject.student_id != self.student_id:
            raise ValidationError({"subject": "Selected subject does not belong to your account."})

        if self.task_id and self.student_id and self.task.student_id != self.student_id:
            raise ValidationError({"task": "Selected task does not belong to your account."})

        if self.student_id and self.scheduled_date and self.start_time and self.end_time:
            overlapping = StudyBlock.objects.filter(
                student_id=self.student_id,
                scheduled_date=self.scheduled_date,
                start_time__lt=self.end_time,
                end_time__gt=self.start_time,
            )
            if self.pk:
                overlapping = overlapping.exclude(pk=self.pk)
            if overlapping.exists():
                raise ValidationError(
                    "This study block overlaps with another scheduled session on the same date."
                )

    def __str__(self):
        return f"{self.scheduled_date} {self.start_time:%H:%M}-{self.end_time:%H:%M}: {self.title}"

    @property
    def duration_minutes(self):
        start_dt = datetime.combine(self.scheduled_date, self.start_time)
        end_dt = datetime.combine(self.scheduled_date, self.end_time)
        return max(0, int((end_dt - start_dt).total_seconds() // 60))

    @property
    def status_tone(self):
        return {
            "completed": "success",
            "in_progress": "primary",
            "planned": "info",
            "missed": "danger",
        }.get(self.status, "neutral")


class StudyGoal(TimeStampedModel):
    """Measurable study target tracked over a defined date window."""

    GOAL_TYPE_CHOICES = [
        ("daily_hours", "Daily Study Hours"),
        ("weekly_hours", "Weekly Study Hours"),
        ("subject_hours", "Subject Total Hours"),
        ("task_count", "Tasks Completed"),
    ]

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="study_goals",
    )
    subject = models.ForeignKey(
        Subject,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="study_goals",
    )
    title = models.CharField(max_length=160)
    goal_type = models.CharField(max_length=20, choices=GOAL_TYPE_CHOICES, default="weekly_hours")
    target_value = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        validators=[MinValueValidator(0.5)],
    )
    start_date = models.DateField()
    end_date = models.DateField()
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["-is_active", "end_date", "-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=Q(end_date__gte=F("start_date")),
                name="studygoal_end_date_gte_start_date",
            ),
            models.CheckConstraint(
                condition=Q(target_value__gt=0),
                name="studygoal_target_value_gt_zero",
            ),
        ]

    def clean(self):
        super().clean()
        self.title = (self.title or "").strip()
        if not self.title:
            raise ValidationError({"title": "Goal title cannot be empty."})
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValidationError({"end_date": "End date cannot be earlier than start date."})
        if self.subject_id and self.student_id and self.subject.student_id != self.student_id:
            raise ValidationError({"subject": "Selected subject does not belong to your account."})

    def __str__(self):
        return self.title
