"""Tests for persistent ActiveStudyTimer lifecycle, duplicate prevention, and Pomodoro API."""
import json
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.academics.models import Subject
from apps.achievements.models import StudentBadge, StudyStreak
from apps.timer.models import ActiveStudyTimer, StudySession

User = get_user_model()


class TimerAndAchievementsTests(TestCase):
    """Verify persistent timer start/pause/resume/stop, duplicate blocking, and streak updates."""

    def setUp(self):
        self.alice = User.objects.create_user(username="alice", email="alice@edu.test", password="Password123!")
        self.bob = User.objects.create_user(username="bob", email="bob@edu.test", password="Password123!")
        self.subject = Subject.objects.create(student=self.alice, name="Compiler Design", code="CS701")

    def test_persistent_timer_lifecycle_blocks_duplicates_and_persists_across_refresh(self):
        self.client.force_login(self.alice)

        # Start focus timer
        start_resp = self.client.post(
            reverse("timer:api_start"),
            data=json.dumps({"timer_mode": "focus", "subject_id": self.subject.pk}),
            content_type="application/json",
        )
        self.assertEqual(start_resp.status_code, 201)
        self.assertTrue(ActiveStudyTimer.objects.filter(student=self.alice).exists())

        # Attempt duplicate start -> must return 409 Conflict
        dup_resp = self.client.post(
            reverse("timer:api_start"),
            data=json.dumps({"timer_mode": "focus", "subject_id": self.subject.pk}),
            content_type="application/json",
        )
        self.assertEqual(dup_resp.status_code, 409)
        self.assertEqual(ActiveStudyTimer.objects.filter(student=self.alice).count(), 1)

        # Pause & simulate elapsed time before pause
        timer = ActiveStudyTimer.objects.get(student=self.alice)
        fifteen_mins_ago = timezone.now() - timedelta(minutes=15)
        timer.started_at = fifteen_mins_ago
        timer.last_resumed_at = fifteen_mins_ago
        timer.save(update_fields=["started_at", "last_resumed_at"])

        pause_resp = self.client.post(reverse("timer:api_pause"))
        self.assertEqual(pause_resp.status_code, 200)
        self.assertEqual(pause_resp.json()["active_timer"]["status"], "paused")
        self.assertGreaterEqual(pause_resp.json()["active_timer"]["elapsed_seconds"], 890)

        # Refresh workspace -> paused state & elapsed time persist
        workspace_resp = self.client.get(reverse("timer:workspace"))
        self.assertEqual(workspace_resp.status_code, 200)
        self.assertContains(workspace_resp, "Compiler Design")

        # Resume & Stop -> saves StudySession and updates daily/weekly totals
        resume_resp = self.client.post(reverse("timer:api_resume"))
        self.assertEqual(resume_resp.status_code, 200)
        self.assertEqual(resume_resp.json()["active_timer"]["status"], "running")

        stop_resp = self.client.post(
            reverse("timer:api_stop"),
            data=json.dumps({"save": True, "notes": "Finished LR(1) tables"}),
            content_type="application/json",
        )
        self.assertEqual(stop_resp.status_code, 200)
        stop_data = stop_resp.json()
        self.assertIsNotNone(stop_data["saved_session_id"])
        self.assertGreaterEqual(stop_data["duration_minutes"], 15)
        self.assertGreater(stop_data["totals"]["daily_hours"], 0)
        self.assertGreater(stop_data["totals"]["weekly_hours"], 0)
        self.assertFalse(ActiveStudyTimer.objects.filter(student=self.alice).exists())

    def test_pomodoro_api_logs_session_updates_streak_and_awards_badge(self):
        self.client.force_login(self.alice)
        resp = self.client.post(
            reverse("timer:api_log_session"),
            data=json.dumps(
                {
                    "subject_id": self.subject.pk,
                    "duration_minutes": 60,
                    "pomodoro_cycles": 2,
                    "notes": "Lexical analysis & parser trees",
                }
            ),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 201)
        payload = resp.json()
        self.assertEqual(payload["current_streak"], 1)
        self.assertIn("First Focus", payload["new_badges"])
        self.assertEqual(StudySession.objects.filter(student=self.alice).count(), 1)
        self.assertEqual(StudyStreak.objects.get(student=self.alice).current_streak, 1)
        self.assertTrue(StudentBadge.objects.filter(student=self.alice, badge__code="first-spark").exists())

    def test_pomodoro_api_rejects_other_users_subject(self):
        self.client.force_login(self.bob)
        resp = self.client.post(
            reverse("timer:api_log_session"),
            data=json.dumps({"subject_id": self.subject.pk, "duration_minutes": 25}),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 400)
