"""Forms for StudyNote and StudyResource management."""
from django import forms

from apps.core.forms import apply_form_control_styles, configure_manual_subject_field
from apps.core.mixins import StudentScopedModelFormMixin
from apps.resources.models import StudyNote, StudyResource


class StudyNoteForm(StudentScopedModelFormMixin, forms.ModelForm):
    """Create or edit a student-owned StudyNote."""

    user_scoped_fields = {"subject": "student"}

    class Meta:
        model = StudyNote
        fields = ("title", "subject", "tags", "content", "is_pinned")
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "e.g., Banker's Algorithm Summary"}),
            "tags": forms.TextInput(attrs={"placeholder": "deadlock, unit-2, revision"}),
            "content": forms.Textarea(attrs={"rows": 8, "placeholder": "Write your structured study notes here..."}),
        }

    def __init__(self, *args, student=None, **kwargs):
        super().__init__(*args, student=student, **kwargs)
        configure_manual_subject_field(self, required=False, placeholder="Enter subject name (optional)")
        apply_form_control_styles(self)


class StudyResourceForm(StudentScopedModelFormMixin, forms.ModelForm):
    """Add a file or external link resource for a student-owned subject."""

    user_scoped_fields = {"subject": "student"}

    class Meta:
        model = StudyResource
        fields = ("title", "subject", "resource_type", "file", "external_url", "description")
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "e.g., MIT OCW Lecture Slides"}),
            "external_url": forms.URLInput(attrs={"placeholder": "https://..."}),
            "description": forms.Textarea(attrs={"rows": 2, "placeholder": "Short description of this resource..."}),
        }

    def __init__(self, *args, student=None, **kwargs):
        super().__init__(*args, student=student, **kwargs)
        configure_manual_subject_field(self, required=True, placeholder="Enter subject name...")
        apply_form_control_styles(self)
