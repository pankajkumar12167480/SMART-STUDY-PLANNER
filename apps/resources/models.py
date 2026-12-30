"""Models for student study notes and uploaded/linked resources."""
import os
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.academics.models import Subject
from apps.core.models import TimeStampedModel

ALLOWED_RESOURCE_EXTENSIONS = {
    ".pdf",
    ".doc",
    ".docx",
    ".ppt",
    ".pptx",
    ".txt",
    ".md",
    ".png",
    ".jpg",
    ".jpeg",
}


def validate_resource_file(file_obj):
    """Validate uploaded study resource file extension and max size (10 MB)."""
    ext = os.path.splitext(file_obj.name)[1].lower()
    if ext not in ALLOWED_RESOURCE_EXTENSIONS:
        raise ValidationError(
            f"Unsupported file type '{ext}'. Allowed: {', '.join(sorted(ALLOWED_RESOURCE_EXTENSIONS))}."
        )
    if file_obj.size > 10 * 1024 * 1024:
        raise ValidationError("Uploaded resource file must be 10 MB or smaller.")


class StudyNote(TimeStampedModel):
    """Structured study note authored by a student."""

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="study_notes",
    )
    subject = models.ForeignKey(
        Subject,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="study_notes",
    )
    title = models.CharField(max_length=180)
    content = models.TextField()
    tags = models.CharField(max_length=180, blank=True, help_text="Comma-separated tags (e.g., exam, formulas)")
    is_pinned = models.BooleanField(default=False)

    class Meta:
        ordering = ["-is_pinned", "-updated_at"]

    def clean(self):
        super().clean()
        self.title = (self.title or "").strip()
        if not self.title:
            raise ValidationError({"title": "Note title cannot be empty."})
        if self.subject_id and self.student_id and self.subject.student_id != self.student_id:
            raise ValidationError({"subject": "Selected subject does not belong to your account."})

    def __str__(self):
        return self.title

    @property
    def tag_list(self):
        return [tag.strip() for tag in self.tags.split(",") if tag.strip()]


class StudyResource(TimeStampedModel):
    """Uploaded study file or external reference link linked to a subject."""

    RESOURCE_TYPE_CHOICES = [
        ("file", "Uploaded Document"),
        ("link", "External URL"),
    ]

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="study_resources",
    )
    subject = models.ForeignKey(
        Subject,
        on_delete=models.CASCADE,
        related_name="study_resources",
    )
    title = models.CharField(max_length=180)
    resource_type = models.CharField(max_length=10, choices=RESOURCE_TYPE_CHOICES, default="link")
    file = models.FileField(
        upload_to="study_resources/%Y/%m/",
        blank=True,
        null=True,
        validators=[validate_resource_file],
    )
    external_url = models.URLField(blank=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["-created_at"]

    def clean(self):
        super().clean()
        self.title = (self.title or "").strip()
        if not self.title:
            raise ValidationError({"title": "Resource title cannot be empty."})
        if self.subject_id and self.student_id and self.subject.student_id != self.student_id:
            raise ValidationError({"subject": "Selected subject does not belong to your account."})
        if self.resource_type == "file" and not self.file:
            raise ValidationError({"file": "Please upload a file for Uploaded Document resources."})
        if self.resource_type == "link" and not self.external_url:
            raise ValidationError({"external_url": "Please enter a valid URL for External URL resources."})

    def __str__(self):
        return self.title
