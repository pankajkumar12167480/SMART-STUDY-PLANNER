"""Tests for Landing Page, Student Dashboard live DB context, and core filters."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.core.templatetags.core_tags import format_minutes, hours_from_minutes

User = get_user_model()


class DashboardAndCoreTests(TestCase):
    """Verify landing page, dashboard access control, DB-backed context, and filters."""

    def test_home_renders_landing_page_for_anonymous_and_redirects_authenticated(self):
        anon_resp = self.client.get(reverse("home"))
        self.assertEqual(anon_resp.status_code, 200)
        self.assertContains(anon_resp, "StudyFlow")

        user = User.objects.create_user(
            username="landinguser",
            email="landing@college.edu",
            password="Password123!",
        )
        self.client.force_login(user)
        auth_resp = self.client.get(reverse("home"))
        self.assertRedirects(auth_resp, reverse("dashboard:index"))

    def test_dashboard_requires_login_and_renders_live_profile_data(self):
        anon_resp = self.client.get(reverse("dashboard:index"))
        self.assertEqual(anon_resp.status_code, 302)

        user = User.objects.create_user(
            username="rohan",
            email="rohan@college.edu",
            password="Password123!",
            first_name="Rohan",
            last_name="Verma",
        )
        user.profile.daily_study_target_minutes = 210
        user.profile.semester = 8
        user.profile.save()

        self.client.force_login(user)
        resp = self.client.get(reverse("dashboard:index"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Rohan Verma")
        self.assertContains(resp, "3h 30m")
        self.assertContains(resp, "Semester 8")

    def test_duration_template_filters(self):
        self.assertEqual(format_minutes(0), "0m")
        self.assertEqual(format_minutes(45), "45m")
        self.assertEqual(format_minutes(120), "2h")
        self.assertEqual(format_minutes(150), "2h 30m")
        self.assertEqual(hours_from_minutes(90), "1.5")
