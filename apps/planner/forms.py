"""Forms for StudyBlock and StudyGoal management."""
from django import forms

from apps.core.forms import apply_form_control_styles, configure_manual_subject_field
from apps.core.mixins import StudentScopedModelFormMixin
from apps.planner.models import StudyBlock, StudyGoal


class StudyBlockForm(StudentScopedModelFormMixin, forms.ModelForm):
    """Form for creating and editing scheduled study blocks."""

    user_scoped_fields = {"subject": "student", "task": "student"}

    class Meta:
        model = StudyBlock
        fields = (
            "title",
            "subject",
            "task",
            "scheduled_date",
            "start_time",
            "end_time",
            "status",
            "notes",
        )
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "e.g., Operating Systems Deadlock Revision"}),
            "scheduled_date": forms.DateInput(attrs={"type": "date"}),
            "start_time": forms.TimeInput(attrs={"type": "time"}),
            "end_time": forms.TimeInput(attrs={"type": "time"}),
            "notes": forms.Textarea(attrs={"rows": 2, "placeholder": "Focus points or chapters to cover..."}),
        }

    def __init__(self, *args, student=None, **kwargs):
        super().__init__(*args, student=student, **kwargs)
        configure_manual_subject_field(self, required=True, placeholder="Enter subject name...")
        if "task" in self.fields:
            self.fields["task"].queryset = self.fields["task"].queryset.exclude(status="completed")
            self.fields["task"].empty_label = "Optional linked task"
        apply_form_control_styles(self)


class StudyGoalForm(StudentScopedModelFormMixin, forms.ModelForm):
    """Form for creating and updating StudyGoals."""

    user_scoped_fields = {"subject": "student"}

    class Meta:
        model = StudyGoal
        fields = (
            "title",
            "goal_type",
            "subject",
            "target_value",
            "start_date",
            "end_date",
            "is_active",
        )
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "e.g., Complete 20 hours of DSA practice"}),
            "target_value": forms.NumberInput(attrs={"step": "0.5", "min": "0.5"}),
            "start_date": forms.DateInput(attrs={"type": "date"}),
            "end_date": forms.DateInput(attrs={"type": "date"}),
        }

    def __init__(self, *args, student=None, **kwargs):
        super().__init__(*args, student=student, **kwargs)
        configure_manual_subject_field(self, required=False, placeholder="Enter subject name (optional)")
        apply_form_control_styles(self)
