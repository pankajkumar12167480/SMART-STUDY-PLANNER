"""Tests for all 9 Performance Analytics ORM metrics and Chart.js JSON endpoints."""
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.academics.models import Subject
from apps.analytics.services import get_analytics_summary
from apps.exams.models import Exam, ExamResult
from apps.planner.models import StudyBlock, StudyGoal
from apps.tasks.models import Task
from apps.timer.models import StudySession

User = get_user_model()


class AnalyticsModuleTests(TestCase):
    """Verify ORM calculations, empty dataset handling, and user isolation for Analytics."""

    def setUp(self):
        self.alice = User.objects.create_user(username="alice", email="alice@edu.test", password="Password123!")
        self.bob = User.objects.create_user(username="bob", email="bob@edu.test", password="Password123!")
        self.subject = Subject.objects.create(student=self.alice, name="Cloud Computing", code="CS802")

    def test_empty_dataset_handles_zeroes_cleanly(self):
        summary = get_analytics_summary(self.bob)
        self.assertEqual(summary["daily_study_hours"], 0.0)
        self.assertEqual(summary["weekly_study_hours"], 0.0)
        self.assertEqual(summary["monthly_study_hours"], 0.0)
        self.assertEqual(summary["task_completion_rate"], 0)
        self.assertEqual(summary["avg_exam_score"], 0.0)
        self.assertEqual(summary["goal_completion_rate"], 0)
        self.assertEqual(summary["consistency_rate"], 0)

        self.client.force_login(self.bob)
        self.assertEqual(self.client.get(reverse("analytics:dashboard")).status_code, 200)
        self.assertEqual(self.client.get(reverse("analytics:api_weekly_hours")).status_code, 200)
        self.assertEqual(self.client.get(reverse("analytics:api_monthly_hours")).status_code, 200)
        self.assertEqual(self.client.get(reverse("analytics:api_task_completion")).json()["total"], 0)

    def test_all_nine_analytics_metrics_and_apis_compute_from_real_records(self):
        now = timezone.now()
        today = timezone.localdate()

        # Sessions (2h today)
        StudySession.objects.create(
            student=self.alice,
            subject=self.subject,
            mode="manual",
            started_at=now - timedelta(minutes=120),
            ended_at=now,
            duration_minutes=120,
        )
        # Tasks (1 completed, 1 todo -> 50%)
        Task.objects.create(
            student=self.alice,
            subject=self.subject,
            title="Kubernetes Lab",
            status="completed",
            due_date=now + timedelta(days=1),
        )
        Task.objects.create(
            student=self.alice,
            subject=self.subject,
            title="Docker Compose Exercise",
            status="todo",
            due_date=now + timedelta(days=2),
        )
        # Goal (1 hour target -> achieved!)
        StudyGoal.objects.create(
            student=self.alice,
            subject=self.subject,
            title="Cloud Study Goal",
            goal_type="subject_hours",
            target_value=1.0,
            start_date=today - timedelta(days=1),
            end_date=today + timedelta(days=3),
        )
        # Planner Block (completed)
        StudyBlock.objects.create(
            student=self.alice,
            subject=self.subject,
            title="Cloud Reading",
            scheduled_date=today,
            start_time=timezone.localtime(now).replace(hour=8, minute=0).time(),
            end_time=timezone.localtime(now).replace(hour=9, minute=0).time(),
            status="completed",
        )
        # Exam Result (90%)
        exam = Exam.objects.create(
            student=self.alice,
            subject=self.subject,
            title="Cloud Midterm",
            exam_date=now - timedelta(days=1),
            is_completed=True,
        )
        ExamResult.objects.create(exam=exam, max_marks=100, obtained_marks=90)

        summary = get_analytics_summary(self.alice)
        self.assertEqual(summary["daily_study_hours"], 2.0)
        self.assertEqual(summary["weekly_study_hours"], 2.0)
        self.assertEqual(summary["monthly_study_hours"], 2.0)
        self.assertEqual(summary["task_completion_rate"], 50)
        self.assertEqual(summary["avg_exam_score"], 90.0)
        self.assertEqual(summary["goal_completion_rate"], 100)
        self.assertEqual(summary["active_study_days_30d"], 1)
        self.assertEqual(summary["schedule_adherence_rate"], 100)

        self.client.force_login(self.alice)
        self.assertEqual(self.client.get(reverse("analytics:api_weekly_hours")).json()["hours"][-1], 2.0)
        self.assertEqual(self.client.get(reverse("analytics:api_monthly_hours")).json()["hours"][-1], 2.0)
        self.assertEqual(self.client.get(reverse("analytics:api_task_completion")).json()["completion_percentage"], 50)
        self.assertEqual(self.client.get(reverse("analytics:api_exam_trends")).json()["scores"], [90.0])

        # Bob must not see Alice's analytics data
        self.client.force_login(self.bob)
        self.assertEqual(self.client.get(reverse("analytics:api_subject_distribution")).json()["hours"], [])
