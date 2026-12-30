"""Models for student subjects and syllabus topic tracking."""
import re
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q

from apps.core.models import TimeStampedModel

HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


def validate_hex_color(value):
    """Ensure color_hex is a valid 6-digit hex color code."""
    if not HEX_COLOR_RE.match(value or ""):
        raise ValidationError("Enter a valid hex color code such as #4f46e5.")


class Subject(TimeStampedModel):
    """Academic course or subject enrolled by a student."""

    COLOR_CHOICES = [
        ("#4f46e5", "Indigo"),
        ("#0ea5e9", "Sky Blue"),
        ("#10b981", "Emerald"),
        ("#f59e0b", "Amber"),
        ("#ef4444", "Rose"),
        ("#8b5cf6", "Violet"),
        ("#14b8a6", "Teal"),
        ("#ec4899", "Pink"),
    ]

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="subjects",
    )
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=24, blank=True)
    instructor = models.CharField(max_length=120, blank=True)
    credits = models.DecimalField(
        max_digits=4,
        decimal_places=1,
        default=3.0,
        validators=[MinValueValidator(0.5), MaxValueValidator(12.0)],
    )
    target_percentage = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=85.00,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    color_hex = models.CharField(
        max_length=7,
        choices=COLOR_CHOICES,
        default="#4f46e5",
        validators=[validate_hex_color],
    )
    description = models.TextField(max_length=500, blank=True)
    is_archived = models.BooleanField(default=False)

    class Meta:
        ordering = ["is_archived", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "code"],
                condition=~Q(code=""),
                name="unique_subject_code_per_student",
            ),
        ]

    def clean(self):
        super().clean()
        self.name = (self.name or "").strip()
        self.code = (self.code or "").strip().upper()
        if not self.name:
            raise ValidationError({"name": "Subject name cannot be empty."})

    def save(self, *args, **kwargs):
        self.code = (self.code or "").strip().upper()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.code} - {self.name}" if self.code else self.name

    @property
    def syllabus_progress_percent(self):
        """Return completion percentage across all syllabus topics for this subject."""
        total = self.topics.count()
        if total == 0:
            return 0
        completed = self.topics.filter(is_completed=True).count()
        return round((completed / total) * 100)


class SyllabusTopic(TimeStampedModel):
    """Individual unit or topic inside a subject's syllabus."""

    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name="topics",
    )
    title = models.CharField(max_length=180)
    order = models.PositiveIntegerField(default=1)
    is_completed = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["order", "id"]

    def clean(self):
        super().clean()
        self.title = (self.title or "").strip()
        if not self.title:
            raise ValidationError({"title": "Topic title cannot be blank."})

    def __str__(self):
        return f"{self.subject.name}: {self.title}"
