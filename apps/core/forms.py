"""Shared form styling and manual subject input utilities."""
from django import forms
from django.apps import apps


class SubjectTextField(forms.CharField):
    """Blank text input allowing manual subject entry while keeping student isolation."""

    def __init__(self, student=None, required=True, **kwargs):
        self.student = student
        kwargs.setdefault(
            "widget",
            forms.TextInput(attrs={"placeholder": "Enter subject name..."}),
        )
        super().__init__(required=required, max_length=120, **kwargs)

    def clean(self, value):
        raw = super().clean(value)
        if not raw:
            return None
        raw = raw.strip()
        if not raw:
            if self.required:
                raise forms.ValidationError(self.error_messages["required"])
            return None
        if self.student is None:
            return None

        Subject = apps.get_model("academics", "Subject")
        if raw.isdigit():
            subj = Subject.objects.filter(pk=int(raw), student=self.student).first()
            if subj is None:
                raise forms.ValidationError("Selected subject does not belong to your account.")
            return subj

        subj = Subject.objects.filter(student=self.student, name__iexact=raw).first()
        if subj is None:
            subj = Subject.objects.create(student=self.student, name=raw)
        return subj


def configure_manual_subject_field(form, required=True, placeholder="Enter subject name..."):
    """Replace a Subject ModelChoiceField dropdown with a blank manual text input."""
    if "subject" not in form.fields:
        return
    form.fields["subject"] = SubjectTextField(
        student=getattr(form, "student", None),
        required=required,
        label=form.fields["subject"].label or "Subject",
        widget=forms.TextInput(attrs={"placeholder": placeholder}),
    )
    if getattr(form, "instance", None) and form.instance.pk:
        if form.instance.subject_id:
            form.initial["subject"] = form.instance.subject.name
        else:
            form.initial["subject"] = ""


def apply_form_control_styles(form):
    """Apply consistent Bootstrap 5 + SaaS design-system classes to form widgets."""
    for field in form.fields.values():
        widget = field.widget
        if isinstance(widget, forms.CheckboxInput):
            existing = widget.attrs.get("class", "")
            widget.attrs["class"] = f"form-check-input {existing}".strip()
        elif isinstance(widget, forms.Select):
            existing = widget.attrs.get("class", "")
            widget.attrs["class"] = f"form-select {existing}".strip()
        else:
            existing = widget.attrs.get("class", "")
            widget.attrs["class"] = f"form-control {existing}".strip()
