"""Forms for manual study session logging and Pomodoro preferences."""
from django import forms

from apps.core.forms import apply_form_control_styles, configure_manual_subject_field
from apps.core.mixins import StudentScopedModelFormMixin
from apps.timer.models import PomodoroPreference, StudySession


class StudySessionForm(StudentScopedModelFormMixin, forms.ModelForm):
    """Manual study time log form scoped to the authenticated student."""

    user_scoped_fields = {"subject": "student", "task": "student"}

    class Meta:
        model = StudySession
        fields = ("subject", "task", "started_at", "duration_minutes", "notes")
        widgets = {
            "started_at": forms.DateTimeInput(
                attrs={"type": "datetime-local"},
                format="%Y-%m-%dT%H:%M",
            ),
            "duration_minutes": forms.NumberInput(attrs={"min": 1, "max": 720, "step": 5}),
            "notes": forms.Textarea(attrs={"rows": 3, "placeholder": "Topics revised or problems solved..."}),
        }

    def __init__(self, *args, student=None, **kwargs):
        super().__init__(*args, student=student, **kwargs)
        self.fields["started_at"].input_formats = ["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M:%S"]
        configure_manual_subject_field(self, required=True, placeholder="Enter subject name...")
        if "task" in self.fields:
            self.fields["task"].queryset = self.fields["task"].queryset.exclude(status="completed")
            self.fields["task"].empty_label = "No linked task (optional)"
        apply_form_control_styles(self)


class PomodoroPreferenceForm(forms.ModelForm):
    """Form for customizing Pomodoro focus and break durations."""

    class Meta:
        model = PomodoroPreference
        fields = (
            "focus_minutes",
            "short_break_minutes",
            "long_break_minutes",
            "cycles_before_long_break",
            "auto_start_breaks",
            "sound_enabled",
        )
        widgets = {
            "focus_minutes": forms.NumberInput(attrs={"min": 5, "max": 120}),
            "short_break_minutes": forms.NumberInput(attrs={"min": 1, "max": 30}),
            "long_break_minutes": forms.NumberInput(attrs={"min": 5, "max": 60}),
            "cycles_before_long_break": forms.NumberInput(attrs={"min": 2, "max": 8}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        apply_form_control_styles(self)
