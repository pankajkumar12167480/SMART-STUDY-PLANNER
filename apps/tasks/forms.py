"""Forms for student-scoped Task CRUD."""
from django import forms

from apps.core.forms import apply_form_control_styles, configure_manual_subject_field
from apps.core.mixins import StudentScopedModelFormMixin
from apps.tasks.models import Task


class TaskForm(StudentScopedModelFormMixin, forms.ModelForm):
    """Create or update a Task with subject choices filtered to the student."""

    user_scoped_fields = {"subject": "student"}

    class Meta:
        model = Task
        fields = (
            "title",
            "subject",
            "task_type",
            "priority",
            "status",
            "due_date",
            "estimated_minutes",
            "description",
        )
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "e.g., DBMS Normalization Lab Report"}),
            "due_date": forms.DateTimeInput(
                attrs={"type": "datetime-local"},
                format="%Y-%m-%dT%H:%M",
            ),
            "estimated_minutes": forms.NumberInput(attrs={"min": 5, "max": 1440, "step": 5}),
            "description": forms.Textarea(attrs={"rows": 3, "placeholder": "Requirements, rubric notes, or deliverables..."}),
        }

    def __init__(self, *args, student=None, **kwargs):
        super().__init__(*args, student=student, **kwargs)
        self.fields["due_date"].input_formats = ["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S"]
        configure_manual_subject_field(self, required=False, placeholder="Enter subject name (optional)")
        apply_form_control_styles(self)
