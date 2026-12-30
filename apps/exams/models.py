"""Models for examinations and recorded academic marks."""
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import F, Q
from django.utils import timezone

from apps.academics.models import Subject
from apps.core.models import TimeStampedModel


class Exam(TimeStampedModel):
    """Scheduled examination, quiz, or practical assessment."""

    EXAM_TYPE_CHOICES = [
        ("quiz", "Quiz"),
        ("midterm", "Midterm Exam"),
        ("final", "Final Exam"),
        ("practical", "Practical / Viva"),
        ("other", "Other Assessment"),
    ]

    student = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="exams",
    )
    subject = models.ForeignKey(
        Subject,
        on_delete=models.PROTECT,
        related_name="exams",
    )
    title = models.CharField(max_length=160)
    exam_type = models.CharField(max_length=16, choices=EXAM_TYPE_CHOICES, default="midterm")
    exam_date = models.DateTimeField()
    venue = models.CharField(max_length=120, blank=True)
    syllabus_scope = models.TextField(blank=True)
    is_completed = models.BooleanField(default=False)

    class Meta:
        ordering = ["is_completed", "exam_date"]
        indexes = [
            models.Index(fields=["student", "is_completed", "exam_date"], name="exam_student_comp_date_idx"),
        ]

    def clean(self):
        super().clean()
        self.title = (self.title or "").strip()
        if not self.title:
            raise ValidationError({"title": "Exam title cannot be empty."})
        if self.subject_id and self.student_id and self.subject.student_id != self.student_id:
            raise ValidationError({"subject": "Selected subject does not belong to your account."})

    def __str__(self):
        return f"{self.title} ({self.subject.name})"

    @property
    def days_remaining(self):
        delta = self.exam_date - timezone.now()
        return delta.days

    @property
    def has_result(self):
        return hasattr(self, "result")


class ExamResult(TimeStampedModel):
    """Marks and grade outcome recorded for an Exam."""

    exam = models.OneToOneField(
        Exam,
        on_delete=models.CASCADE,
        related_name="result",
    )
    max_marks = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        validators=[MinValueValidator(1)],
    )
    obtained_marks = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        validators=[MinValueValidator(0)],
    )
    weightage_percent = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=100.00,
        validators=[MinValueValidator(0), MaxValueValidator(100)],
    )
    remarks = models.TextField(blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(max_marks__gte=1),
                name="examresult_max_marks_gte_one",
            ),
            models.CheckConstraint(
                condition=Q(obtained_marks__gte=0),
                name="examresult_obtained_marks_gte_zero",
            ),
            models.CheckConstraint(
                condition=Q(obtained_marks__lte=F("max_marks")),
                name="examresult_obtained_lte_max",
            ),
            models.CheckConstraint(
                condition=Q(weightage_percent__gte=0, weightage_percent__lte=100),
                name="examresult_weightage_bounds",
            ),
        ]

    def clean(self):
        super().clean()
        if self.max_marks is not None and self.obtained_marks is not None:
            if self.obtained_marks > self.max_marks:
                raise ValidationError(
                    {"obtained_marks": "Obtained marks cannot exceed maximum marks."}
                )

    def __str__(self):
        return f"{self.exam.title}: {self.obtained_marks}/{self.max_marks}"

    @property
    def percentage(self):
        if not self.max_marks:
            return 0.0
        return round((float(self.obtained_marks) / float(self.max_marks)) * 100, 1)

    @property
    def letter_grade(self):
        pct = self.percentage
        if pct >= 90:
            return "A+"
        if pct >= 80:
            return "A"
        if pct >= 70:
            return "B+"
        if pct >= 60:
            return "B"
        if pct >= 50:
            return "C"
        if pct >= 40:
            return "D"
        return "F"

    @property
    def passed(self):
        return self.percentage >= 40.0
