"""Forms for student registration, authentication, and profile management."""
from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import AuthenticationForm, PasswordChangeForm, UserCreationForm

from apps.accounts.models import StudentProfile
from apps.core.forms import apply_form_control_styles

User = get_user_model()


class StudentRegistrationForm(UserCreationForm):
    """Registration form capturing student identity and validated unique email."""

    first_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={"placeholder": "Alex"}),
    )
    last_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={"placeholder": "Morgan"}),
    )
    username = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={"placeholder": "alex.morgan"}),
    )
    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={"placeholder": "alex@university.edu"}),
    )

    class Meta:
        model = User
        fields = ("first_name", "last_name", "username", "email", "password1", "password2")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["password1"].widget.attrs["placeholder"] = "Minimum 8 characters"
        self.fields["password2"].widget.attrs["placeholder"] = "Repeat your password"
        apply_form_control_styles(self)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("An account with this email address already exists.")
        return email


class StudentLoginForm(AuthenticationForm):
    """Login form supporting username or email and optional session persistence."""

    username = forms.CharField(
        label="Username or Email",
        widget=forms.TextInput(
            attrs={"placeholder": "Enter username or email", "autofocus": True}
        ),
    )
    password = forms.CharField(
        label="Password",
        strip=False,
        widget=forms.PasswordInput(attrs={"placeholder": "Enter your password"}),
    )
    remember_me = forms.BooleanField(required=False, initial=True, label="Keep me signed in")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        apply_form_control_styles(self)


class UserAccountUpdateForm(forms.ModelForm):
    """Form for updating core User identity fields."""

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        apply_form_control_styles(self)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        qs = User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk)
        if qs.exists():
            raise forms.ValidationError("Another student account already uses this email.")
        return email


class StudentProfileForm(forms.ModelForm):
    """Form for updating academic profile metadata and study goals."""

    class Meta:
        model = StudentProfile
        fields = (
            "institution",
            "course_name",
            "semester",
            "target_gpa",
            "daily_study_target_minutes",
            "timezone",
            "bio",
            "avatar",
        )
        widgets = {
            "institution": forms.TextInput(attrs={"placeholder": "e.g., State Institute of Technology"}),
            "course_name": forms.TextInput(attrs={"placeholder": "e.g., B.Tech Computer Science"}),
            "semester": forms.NumberInput(attrs={"min": 1, "max": 16}),
            "target_gpa": forms.NumberInput(attrs={"step": "0.01", "min": "0", "max": "10", "placeholder": "e.g., 3.85 or 9.00"}),
            "daily_study_target_minutes": forms.NumberInput(attrs={"min": 15, "max": 960, "step": 15}),
            "bio": forms.Textarea(attrs={"rows": 3, "placeholder": "Share your academic focus for this semester..."}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        apply_form_control_styles(self)


class StudentPasswordChangeForm(PasswordChangeForm):
    """Styled password change form."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        apply_form_control_styles(self)
