"""Models for rule-driven, deduplicated smart study recommendations."""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.academics.models import Subject
from apps.core.models import TimeStampedModel


class StudyRecommendation(TimeStampedModel):
    """Personalized, rule-driven recommendation with priority and clear explanation."""

    REASON_CHOICES = [
        ("low_exam_score", "Low Exam Score (<40%)"),
        ("below_target_score", "Below Target Score"),
        ("neglected_subject", "Subject Neglect"),
        ("overdue_tasks", "Overdue Assignments"),
        ("incomplete_daily_goals", "Repeated Incomplete Daily Goals"),
        ("exam_soon", "Approaching Exam"),
        ("positive_feedback", "Goal Consistency Praise"),
    ]

    PRIORITY_CHOICES = [
        ("critical", "Critical"),
        ("high", "High"),
        ("medium", "Medium"),
        ("low", "Low"),
        ("positive", "Positive"),
    ]

    STATUS_CHOICES = [
        ("active", "Active"),
        ("completed", "Completed"),
        ("dismissed", "Dismissed"),
    ]

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="recommendations",
    )
    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="recommendations",
    )
    rule_key = models.CharField(max_length=120, default="")
    priority_level = models.CharField(max_length=16, choices=PRIORITY_CHOICES, default="medium")
    priority_score = models.DecimalField(max_digits=5, decimal_places=2, default=50.00)
    reason_code = models.CharField(max_length=32, choices=REASON_CHOICES)
    title = models.CharField(max_length=180)
    explanation = models.TextField(default="")
    action_summary = models.TextField()
    action_url = models.CharField(max_length=255, blank=True, default="")
    recommended_minutes = models.PositiveIntegerField(default=60)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="active")
    acted_at = models.DateTimeField(null=True, blank=True)
    generated_for_date = models.DateField()

    class Meta:
        ordering = ["-priority_score", "-created_at"]
        indexes = [
            models.Index(
                fields=["student", "generated_for_date", "status"],
                name="rec_student_date_status_idx",
            ),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "rule_key", "generated_for_date"],
                condition=~Q(rule_key=""),
                name="unique_rec_per_student_rule_day",
            ),
            models.CheckConstraint(
                condition=~Q(rule_key=""),
                name="rec_rule_key_nonempty",
            ),
            models.CheckConstraint(
                condition=Q(recommended_minutes__gte=1),
                name="rec_minutes_gte_one",
            ),
            models.CheckConstraint(
                condition=Q(priority_score__gte=0, priority_score__lte=100),
                name="rec_priority_score_bounds",
            ),
        ]

    def clean(self):
        super().clean()
        self.rule_key = (self.rule_key or "").strip()
        self.title = (self.title or "").strip()
        if not self.rule_key:
            raise ValidationError({"rule_key": "Recommendation rule_key cannot be empty."})
        if not self.title:
            raise ValidationError({"title": "Recommendation title cannot be empty."})

    def save(self, *args, **kwargs):
        self.rule_key = (self.rule_key or "").strip()
        if self.status in ("completed", "dismissed"):
            if self.acted_at is None:
                self.acted_at = timezone.now()
        else:
            self.acted_at = None

        update_fields = kwargs.get("update_fields")
        if update_fields is not None:
            fields = set(update_fields)
            if "status" in fields and "acted_at" not in fields:
                fields.add("acted_at")
                kwargs["update_fields"] = list(fields)

        super().save(*args, **kwargs)

    def __str__(self):
        return f"[{self.get_priority_level_display()}] {self.title}"

    @property
    def tone(self):
        return {
            "critical": "danger",
            "high": "warning",
            "medium": "info",
            "low": "primary",
            "positive": "success",
        }.get(self.priority_level, "primary")
