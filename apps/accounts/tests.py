"""Tests for student authentication, email/username login, and profile management."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import StudentProfile

User = get_user_model()


class AuthenticationAndProfileTests(TestCase):
    """Verify registration, dual-identifier login, profile auto-creation, and updates."""

    def test_registration_creates_user_and_profile_and_logs_in(self):
        response = self.client.post(
            reverse("accounts:register"),
            {
                "first_name": "Priya",
                "last_name": "Sharma",
                "username": "priya.sharma",
                "email": "Priya.Sharma@University.edu",
                "password1": "StrongPass123!",
                "password2": "StrongPass123!",
            },
        )
        self.assertRedirects(response, reverse("dashboard:index"))
        user = User.objects.get(username="priya.sharma")
        self.assertEqual(user.email, "priya.sharma@university.edu")
        self.assertTrue(StudentProfile.objects.filter(user=user).exists())

    def test_login_accepts_email_or_username(self):
        User.objects.create_user(
            username="arjun",
            email="arjun@college.edu",
            password="Password123!",
            first_name="Arjun",
            last_name="Rao",
        )
        # Login via email
        resp_email = self.client.post(
            reverse("accounts:login"),
            {"username": "ARJUN@college.edu", "password": "Password123!"},
        )
        self.assertRedirects(resp_email, reverse("dashboard:index"))
        self.client.post(reverse("accounts:logout"))

        # Login via username
        resp_user = self.client.post(
            reverse("accounts:login"),
            {"username": "arjun", "password": "Password123!"},
        )
        self.assertRedirects(resp_user, reverse("dashboard:index"))

    def test_profile_edit_requires_login_and_updates_atomically(self):
        resp_anon = self.client.get(reverse("accounts:profile_edit"))
        self.assertEqual(resp_anon.status_code, 302)

        user = User.objects.create_user(
            username="maya",
            email="maya@college.edu",
            password="Password123!",
            first_name="Maya",
            last_name="Lin",
        )
        self.client.force_login(user)

        resp = self.client.post(
            reverse("accounts:profile_edit"),
            {
                "first_name": "Maya",
                "last_name": "Lin",
                "email": "maya@college.edu",
                "institution": "National Tech University",
                "course_name": "B.E. Computer Engineering",
                "semester": 7,
                "target_gpa": "9.10",
                "daily_study_target_minutes": 240,
                "timezone": "Asia/Kolkata",
                "bio": "Preparing final year capstone and distributed systems.",
            },
        )
        self.assertRedirects(resp, reverse("accounts:profile"))
        user.refresh_from_db()
        self.assertEqual(user.profile.institution, "National Tech University")
        self.assertEqual(user.profile.semester, 7)
        self.assertEqual(user.profile.daily_study_target_minutes, 240)
        self.assertGreaterEqual(user.profile.completion_percentage, 80)
