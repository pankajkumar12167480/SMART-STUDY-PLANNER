"""Models for Pomodoro timer preferences, active timer state, and study sessions."""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Q
from django.utils import timezone

from apps.academics.models import Subject
from apps.core.models import TimeStampedModel
from apps.tasks.models import Task


class PomodoroPreference(TimeStampedModel):
    """Per-student Pomodoro focus and break duration settings."""

    student = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="pomodoro_preference",
    )
    focus_minutes = models.PositiveSmallIntegerField(
        default=25,
        validators=[MinValueValidator(5), MaxValueValidator(120)],
    )
    short_break_minutes = models.PositiveSmallIntegerField(
        default=5,
        validators=[MinValueValidator(1), MaxValueValidator(30)],
    )
    long_break_minutes = models.PositiveSmallIntegerField(
        default=15,
        validators=[MinValueValidator(5), MaxValueValidator(60)],
    )
    cycles_before_long_break = models.PositiveSmallIntegerField(
        default=4,
        validators=[MinValueValidator(2), MaxValueValidator(8)],
    )
    auto_start_breaks = models.BooleanField(default=False)
    sound_enabled = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.student.username} Pomodoro ({self.focus_minutes}m/{self.short_break_minutes}m)"


class ActiveStudyTimer(TimeStampedModel):
    """Server-persisted active timer preventing duplicate sessions across refreshes/tabs."""

    TIMER_MODE_CHOICES = [
        ("focus", "Focus Session"),
        ("short_break", "Short Break"),
        ("long_break", "Long Break"),
    ]
    STATUS_CHOICES = [
        ("running", "Running"),
        ("paused", "Paused"),
    ]

    student = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="active_timer",
    )
    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="active_timers",
    )
    task = models.ForeignKey(
        Task,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="active_timers",
    )
    timer_mode = models.CharField(max_length=16, choices=TIMER_MODE_CHOICES, default="focus")
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="running")
    target_duration_seconds = models.PositiveIntegerField(
        default=1500,
        validators=[MinValueValidator(1)],
    )
    started_at = models.DateTimeField()
    last_resumed_at = models.DateTimeField(null=True, blank=True)
    accumulated_active_seconds = models.PositiveIntegerField(default=0)
    pomodoro_cycles_completed = models.PositiveSmallIntegerField(default=0)
    notes = models.TextField(blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(target_duration_seconds__gt=0),
                name="activetimer_target_duration_gt_zero",
            ),
            models.CheckConstraint(
                condition=(
                    Q(status="running", last_resumed_at__isnull=False)
                    | Q(status="paused", last_resumed_at__isnull=True)
                ),
                name="activetimer_status_resumed_consistency",
            ),
            models.CheckConstraint(
                condition=Q(last_resumed_at__isnull=True) | Q(last_resumed_at__gte=F("started_at")),
                name="activetimer_resumed_gte_started",
            ),
        ]

    def clean(self):
        super().clean()
        if self.timer_mode == "focus" and not self.subject_id:
            raise ValidationError({"subject": "Subject is required for a focus study session."})
        if self.subject_id and self.student_id and self.subject.student_id != self.student_id:
            raise ValidationError({"subject": "Selected subject does not belong to your account."})
        if self.task_id and self.student_id and self.task.student_id != self.student_id:
            raise ValidationError({"task": "Selected task does not belong to your account."})
        if self.target_duration_seconds is not None and self.target_duration_seconds <= 0:
            raise ValidationError({"target_duration_seconds": "Target duration must be greater than zero."})
        if self.accumulated_active_seconds is not None and self.accumulated_active_seconds < 0:
            raise ValidationError({"accumulated_active_seconds": "Accumulated seconds cannot be negative."})
        if self.status == "running" and self.last_resumed_at is None:
            raise ValidationError({"last_resumed_at": "Running timer must have a last_resumed_at timestamp."})
        if self.status == "paused" and self.last_resumed_at is not None:
            raise ValidationError({"last_resumed_at": "Paused timer cannot have an active last_resumed_at timestamp."})
        if self.started_at and self.last_resumed_at and self.last_resumed_at < self.started_at:
            raise ValidationError({"last_resumed_at": "Resume timestamp cannot be earlier than start timestamp."})

    def compute_elapsed_seconds(self, now=None):
        """Return total active seconds elapsed, accounting for pause/resume intervals."""
        now = now or timezone.now()
        elapsed = self.accumulated_active_seconds
        if self.status == "running" and self.last_resumed_at:
            delta = int((now - self.last_resumed_at).total_seconds())
            elapsed += max(0, delta)
        return elapsed

    def compute_remaining_seconds(self, now=None):
        """Return remaining countdown seconds clamped to zero."""
        return max(0, self.target_duration_seconds - self.compute_elapsed_seconds(now=now))

    def to_dict(self, now=None):
        """Serialize active timer state safely for JSON responses and template embedding."""
        now = now or timezone.now()
        elapsed = self.compute_elapsed_seconds(now=now)
        remaining = max(0, self.target_duration_seconds - elapsed)
        return {
            "id": self.pk,
            "timer_mode": self.timer_mode,
            "status": self.status,
            "subject_id": self.subject_id,
            "subject_name": self.subject.name if self.subject else "",
            "task_id": self.task_id,
            "task_title": self.task.title if self.task else "",
            "target_duration_seconds": self.target_duration_seconds,
            "elapsed_seconds": elapsed,
            "remaining_seconds": remaining,
            "started_at": self.started_at.isoformat(),
            "pomodoro_cycles_completed": self.pomodoro_cycles_completed,
            "notes": self.notes,
        }

    def __str__(self):
        return f"{self.student.username} [{self.timer_mode} - {self.status}]"


class StudySession(TimeStampedModel):
    """Recorded focus session from Pomodoro timer or manual time entry."""

    MODE_CHOICES = [
        ("pomodoro", "Pomodoro Timer"),
        ("manual", "Manual Log"),
    ]

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="study_sessions",
    )
    subject = models.ForeignKey(
        Subject,
        on_delete=models.PROTECT,
        related_name="study_sessions",
    )
    task = models.ForeignKey(
        Task,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="study_sessions",
    )
    mode = models.CharField(max_length=16, choices=MODE_CHOICES, default="pomodoro")
    started_at = models.DateTimeField()
    ended_at = models.DateTimeField()
    duration_minutes = models.PositiveIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(720)],
    )
    pomodoro_cycles = models.PositiveSmallIntegerField(default=0)
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["-started_at"]
        indexes = [
            models.Index(fields=["student", "started_at"]),
        ]
        constraints = [
            models.CheckConstraint(
                condition=Q(ended_at__gte=F("started_at")),
                name="studysession_ended_gte_started",
            ),
            models.CheckConstraint(
                condition=Q(duration_minutes__gte=1),
                name="studysession_duration_gte_one",
            ),
        ]

    def clean(self):
        super().clean()
        if self.started_at and self.ended_at and self.ended_at < self.started_at:
            raise ValidationError({"ended_at": "Session end time cannot be before start time."})
        if self.subject_id and self.student_id and self.subject.student_id != self.student_id:
            raise ValidationError({"subject": "Selected subject does not belong to your account."})
        if self.task_id and self.student_id and self.task.student_id != self.student_id:
            raise ValidationError({"task": "Selected task does not belong to your account."})

    def __str__(self):
        return f"{self.subject.name} ({self.duration_minutes}m)"
