"""User authentication and student academic profile models."""
import os
from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models.functions import Lower

from apps.core.models import TimeStampedModel


def validate_avatar_file(file_obj):
    """Validate uploaded avatar file extension and maximum file size."""
    ext = os.path.splitext(file_obj.name)[1].lower()
    allowed = getattr(settings, "ALLOWED_IMAGE_EXTENSIONS", [".jpg", ".jpeg", ".png", ".webp"])
    if ext not in allowed:
        raise ValidationError(f"Unsupported image format. Allowed: {', '.join(allowed)}.")
    max_mb = getattr(settings, "MAX_UPLOAD_SIZE_MB", 5)
    if file_obj.size > max_mb * 1024 * 1024:
        raise ValidationError(f"Avatar image must be smaller than {max_mb} MB.")


class User(AbstractUser):
    """Custom student user model with normalized, case-insensitive unique email."""

    email = models.EmailField(unique=True)

    class Meta:
        ordering = ["username"]
        constraints = [
            models.UniqueConstraint(
                Lower("email"),
                name="unique_user_email_ci",
            ),
        ]

    def clean(self):
        super().clean()
        self.email = (self.email or "").strip().lower()
        if self.email:
            qs = User.objects.filter(email__iexact=self.email)
            if self.pk:
                qs = qs.exclude(pk=self.pk)
            if qs.exists():
                raise ValidationError({"email": "A user with this email address already exists."})

    def save(self, *args, **kwargs):
        self.email = (self.email or "").strip().lower()
        super().save(*args, **kwargs)

    @property
    def full_name(self):
        """Return the user's full name or fall back to username."""
        name = f"{self.first_name} {self.last_name}".strip()
        return name if name else self.username

    @property
    def initials(self):
        """Return up to two uppercase initials for avatar placeholders."""
        if self.first_name and self.last_name:
            return f"{self.first_name[0]}{self.last_name[0]}".upper()
        return self.username[:2].upper()


class StudentProfile(TimeStampedModel):
    """Extended academic metadata and study target settings for a student."""

    TIMEZONE_CHOICES = [
        ("UTC", "UTC (Coordinated Universal Time)"),
        ("Asia/Kolkata", "Asia/Kolkata (IST)"),
        ("America/New_York", "America/New_York (EST/EDT)"),
        ("America/Los_Angeles", "America/Los_Angeles (PST/PDT)"),
        ("Europe/London", "Europe/London (GMT/BST)"),
        ("Europe/Berlin", "Europe/Berlin (CET/CEST)"),
        ("Asia/Singapore", "Asia/Singapore (SGT)"),
    ]

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    institution = models.CharField(max_length=150, blank=True)
    course_name = models.CharField(max_length=150, blank=True, verbose_name="Degree / Program")
    semester = models.PositiveSmallIntegerField(
        default=1,
        validators=[MinValueValidator(1), MaxValueValidator(16)],
    )
    target_gpa = models.DecimalField(
        max_digits=4,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0), MaxValueValidator(10)],
    )
    daily_study_target_minutes = models.PositiveIntegerField(
        default=180,
        validators=[MinValueValidator(15), MaxValueValidator(960)],
        help_text="Daily study goal in minutes (15 to 960).",
    )
    avatar = models.ImageField(
        upload_to="avatars/%Y/%m/",
        blank=True,
        null=True,
        validators=[validate_avatar_file],
    )
    timezone = models.CharField(max_length=64, choices=TIMEZONE_CHOICES, default="UTC")
    bio = models.TextField(max_length=500, blank=True)

    def __str__(self):
        return f"{self.user.username} Profile"

    @property
    def daily_study_target_hours(self):
        """Return the daily study target in hours rounded to one decimal place."""
        return round(self.daily_study_target_minutes / 60, 1)

    @property
    def completion_percentage(self):
        """Compute profile completeness percentage dynamically from populated fields."""
        tracked_fields = [
            bool(self.user.first_name),
            bool(self.user.last_name),
            bool(self.institution),
            bool(self.course_name),
            self.target_gpa is not None,
            bool(self.bio),
            bool(self.avatar),
        ]
        completed = sum(1 for item in tracked_fields if item)
        return round((completed / len(tracked_fields)) * 100)
