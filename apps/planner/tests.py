"""Tests for StudyBlock overlap validation and StudyGoal progress calculation."""
from datetime import date, time, timedelta
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.academics.models import Subject
from apps.planner.models import StudyBlock, StudyGoal
from apps.planner.services import compute_goal_progress
from apps.timer.models import StudySession

User = get_user_model()


class PlannerModuleTests(TestCase):
    """Verify StudyBlock conflict checks, CRUD, and live StudyGoal computation."""

    def setUp(self):
        self.user = User.objects.create_user(username="neha", email="neha@edu.test", password="Password123!")
        self.subject = Subject.objects.create(student=self.user, name="Computer Networks", code="CS603")

    def test_study_block_prevents_overlapping_times_on_same_day(self):
        today = date(2026, 12, 5)
        StudyBlock.objects.create(
            student=self.user,
            subject=self.subject,
            title="TCP Lecture Review",
            scheduled_date=today,
            start_time=time(9, 0),
            end_time=time(10, 30),
        )
        overlap = StudyBlock(
            student=self.user,
            subject=self.subject,
            title="Overlapping Block",
            scheduled_date=today,
            start_time=time(10, 0),
            end_time=time(11, 0),
        )
        with self.assertRaises(ValidationError):
            overlap.full_clean()

    def test_study_goal_computes_progress_from_logged_sessions(self):
        today = timezone.localdate()
        goal = StudyGoal.objects.create(
            student=self.user,
            subject=self.subject,
            title="Weekly Networks Study",
            goal_type="subject_hours",
            target_value=4.00,
            start_date=today - timedelta(days=1),
            end_date=today + timedelta(days=5),
        )
        now = timezone.now()
        StudySession.objects.create(
            student=self.user,
            subject=self.subject,
            mode="manual",
            started_at=now - timedelta(minutes=120),
            ended_at=now,
            duration_minutes=120,
        )
        progress = compute_goal_progress(goal)
        self.assertEqual(progress["current_value"], 2.0)
        self.assertEqual(progress["percent"], 50)

        self.client.force_login(self.user)
        resp = self.client.get(reverse("planner:goals"))
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Weekly Networks Study")
