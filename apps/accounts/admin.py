"""Django Admin registration for User and StudentProfile."""
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from apps.accounts.models import StudentProfile, User


class StudentProfileInline(admin.StackedInline):
    """Inline profile editor on the User admin detail page."""

    model = StudentProfile
    can_delete = False
    verbose_name_plural = "Student Profile"


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """Customized User admin with inline StudentProfile."""

    inlines = (StudentProfileInline,)
    list_display = ("username", "email", "first_name", "last_name", "is_staff", "date_joined")
    search_fields = ("username", "email", "first_name", "last_name")
