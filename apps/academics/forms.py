"""Forms for Subject and SyllabusTopic CRUD operations."""
from django import forms

from apps.academics.models import Subject, SyllabusTopic
from apps.core.forms import apply_form_control_styles


class SubjectForm(forms.ModelForm):
    """Create or update a student-owned Subject."""

    class Meta:
        model = Subject
        fields = (
            "name",
            "code",
            "instructor",
            "credits",
            "target_percentage",
            "color_hex",
            "description",
            "is_archived",
        )
        widgets = {
            "name": forms.TextInput(attrs={"placeholder": "e.g., Operating Systems"}),
            "code": forms.TextInput(attrs={"placeholder": "e.g., CS601"}),
            "instructor": forms.TextInput(attrs={"placeholder": "e.g., Dr. Kavita Rao"}),
            "credits": forms.NumberInput(attrs={"step": "0.5", "min": "0.5", "max": "12"}),
            "target_percentage": forms.NumberInput(attrs={"step": "0.5", "min": "0", "max": "100"}),
            "description": forms.Textarea(attrs={"rows": 3, "placeholder": "Key course objectives or notes..."}),
        }

    def __init__(self, *args, student=None, **kwargs):
        self.student = student
        super().__init__(*args, **kwargs)
        apply_form_control_styles(self)

    def clean_code(self):
        code = (self.cleaned_data.get("code") or "").strip().upper()
        if code and self.student is not None:
            qs = Subject.objects.filter(student=self.student, code=code)
            if self.instance.pk:
                qs = qs.exclude(pk=self.instance.pk)
            if qs.exists():
                raise forms.ValidationError("You already have a subject with this course code.")
        return code


class SyllabusTopicForm(forms.ModelForm):
    """Quick form to add a syllabus topic to a subject."""

    class Meta:
        model = SyllabusTopic
        fields = ("title", "order")
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "e.g., Unit 1: Process Synchronization"}),
            "order": forms.NumberInput(attrs={"min": 1}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        apply_form_control_styles(self)
