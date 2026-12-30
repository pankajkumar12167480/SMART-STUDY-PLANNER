"""Models for student study streaks and unlockable achievement badges."""
from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


class StudyStreak(TimeStampedModel):
    """Daily consecutive study streak metrics for a student."""

    student = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="study_streak",
    )
    current_streak = models.PositiveIntegerField(default=0)
    longest_streak = models.PositiveIntegerField(default=0)
    last_study_date = models.DateField(null=True, blank=True)

    def __str__(self):
        return f"{self.student.username}: {self.current_streak}d streak"


class Badge(TimeStampedModel):
    """Milestone badge definition evaluated automatically from student metrics."""

    RULE_TYPE_CHOICES = [
        ("streak_days", "Consecutive Study Days"),
        ("total_hours", "Total Study Hours"),
        ("tasks_completed", "Completed Tasks"),
        ("pomodoro_count", "Completed Pomodoro Cycles"),
    ]

    code = models.SlugField(max_length=60, unique=True)
    name = models.CharField(max_length=100)
    description = models.CharField(max_length=255)
    icon_class = models.CharField(max_length=60, default="bi-award-fill")
    rule_type = models.CharField(max_length=30, choices=RULE_TYPE_CHOICES)
    threshold = models.PositiveIntegerField()

    class Meta:
        ordering = ["rule_type", "threshold"]

    def __str__(self):
        return self.name


class StudentBadge(TimeStampedModel):
    """Record of an achievement badge earned by a student."""

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="earned_badges",
    )
    badge = models.ForeignKey(
        Badge,
        on_delete=models.CASCADE,
        related_name="student_awards",
    )
    earned_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-earned_at"]
        constraints = [
            models.UniqueConstraint(fields=["student", "badge"], name="unique_badge_per_student"),
        ]

    def __str__(self):
        return f"{self.student.username} - {self.badge.name}"
