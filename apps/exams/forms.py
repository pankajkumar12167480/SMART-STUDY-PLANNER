"""Forms for Exam scheduling and ExamResult marks entry."""
from django import forms

from apps.core.forms import apply_form_control_styles, configure_manual_subject_field
from apps.core.mixins import StudentScopedModelFormMixin
from apps.exams.models import Exam, ExamResult


class ExamForm(StudentScopedModelFormMixin, forms.ModelForm):
    """Create or edit a student-owned Exam."""

    user_scoped_fields = {"subject": "student"}

    class Meta:
        model = Exam
        fields = ("title", "subject", "exam_type", "exam_date", "venue", "syllabus_scope", "is_completed")
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "e.g., Operating Systems Midterm"}),
            "exam_date": forms.DateTimeInput(
                attrs={"type": "datetime-local"},
                format="%Y-%m-%dT%H:%M",
            ),
            "venue": forms.TextInput(attrs={"placeholder": "e.g., Block B - Room 304"}),
            "syllabus_scope": forms.Textarea(attrs={"rows": 3, "placeholder": "Units or chapters included..."}),
        }

    def __init__(self, *args, student=None, **kwargs):
        super().__init__(*args, student=student, **kwargs)
        self.fields["exam_date"].input_formats = ["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S"]
        configure_manual_subject_field(self, required=True, placeholder="Enter subject name (e.g., English)")
        apply_form_control_styles(self)


class ExamResultForm(forms.ModelForm):
    """Record or update marks for a completed Exam."""

    class Meta:
        model = ExamResult
        fields = ("max_marks", "obtained_marks", "weightage_percent", "remarks")
        widgets = {
            "max_marks": forms.NumberInput(attrs={"step": "0.5", "min": "1", "placeholder": "100"}),
            "obtained_marks": forms.NumberInput(attrs={"step": "0.5", "min": "0", "placeholder": "86"}),
            "weightage_percent": forms.NumberInput(attrs={"step": "1", "min": "0", "max": "100"}),
            "remarks": forms.Textarea(attrs={"rows": 2, "placeholder": "Strengths, mistakes to review..."}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        apply_form_control_styles(self)
