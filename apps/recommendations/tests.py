"""Tests for all 6 rule-driven Smart Study Recommendation conditions and deduplication."""
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.academics.models import Subject
from apps.exams.models import Exam, ExamResult
from apps.recommendations.models import StudyRecommendation
from apps.recommendations.services import generate_recommendations_for_student
from apps.tasks.models import Task
from apps.timer.models import StudySession

User = get_user_model()


class SmartRecommendationEngineTests(TestCase):
    """Verify all 6 rules, deduplication, priority levels, and complete/dismiss actions."""

    def setUp(self):
        self.now = timezone.now()
        self.alice = User.objects.create_user(
            username="alice",
            email="alice@edu.test",
            password="Password123!",
            date_joined=self.now - timedelta(days=10),
        )
        self.bob = User.objects.create_user(
            username="bob",
            email="bob@edu.test",
            password="Password123!",
            date_joined=self.now - timedelta(days=10),
        )
        self.alice.profile.daily_study_target_minutes = 120
        self.alice.profile.save()
        self.bob.profile.daily_study_target_minutes = 120
        self.bob.profile.save()

    def test_rules_1_to_5_trigger_deduplicate_and_support_complete_dismiss(self):
        subj = Subject.objects.create(student=self.alice, name="Theory of Computation", code="CS502")

        # Rule 1: Exam percentage < 40%
        past_exam = Exam.objects.create(
            student=self.alice,
            subject=subj,
            title="TOC Quiz 1",
            exam_date=self.now - timedelta(days=2),
            is_completed=True,
        )
        ExamResult.objects.create(exam=past_exam, max_marks=100, obtained_marks=32)

        # Rule 2: Subject not studied for 6 days
        StudySession.objects.create(
            student=self.alice,
            subject=subj,
            mode="manual",
            started_at=self.now - timedelta(days=6),
            ended_at=self.now - timedelta(days=6) + timedelta(minutes=30),
            duration_minutes=30,
        )

        # Rule 3: Overdue assignment
        Task.objects.create(
            student=self.alice,
            subject=subj,
            title="DFA Minimization Sheet",
            due_date=self.now - timedelta(days=1),
        )

        # Rule 4: Missed daily goal on >= 3 of last 5 days (only 1 session 6 days ago!)
        # Rule 5: Approaching exam in 2 days
        Exam.objects.create(
            student=self.alice,
            subject=subj,
            title="TOC Midterm",
            exam_date=self.now + timedelta(days=2),
        )

        recs = list(generate_recommendations_for_student(self.alice))
        codes = {r.reason_code for r in recs}
        self.assertIn("low_exam_score", codes)
        self.assertIn("neglected_subject", codes)
        self.assertIn("overdue_tasks", codes)
        self.assertIn("incomplete_daily_goals", codes)
        self.assertIn("exam_soon", codes)

        # Repeated generation must NOT create duplicates
        initial_count = StudyRecommendation.objects.filter(student=self.alice).count()
        generate_recommendations_for_student(self.alice)
        generate_recommendations_for_student(self.alice, force_refresh=True)
        self.assertEqual(StudyRecommendation.objects.filter(student=self.alice).count(), initial_count)

        # Mark one completed and another dismissed; Bob must get 404 on Alice's item
        first_rec = recs[0]
        second_rec = recs[1]

        self.client.force_login(self.bob)
        self.assertEqual(
            self.client.post(reverse("recommendations:complete", kwargs={"pk": first_rec.pk})).status_code,
            404,
        )

        self.client.force_login(self.alice)
        self.client.post(reverse("recommendations:complete", kwargs={"pk": first_rec.pk}))
        self.client.post(reverse("recommendations:dismiss", kwargs={"pk": second_rec.pk}))

        first_rec.refresh_from_db()
        second_rec.refresh_from_db()
        self.assertEqual(first_rec.status, "completed")
        self.assertEqual(second_rec.status, "dismissed")

        # Refreshing must preserve completed/dismissed statuses without duplicating
        generate_recommendations_for_student(self.alice, force_refresh=True)
        first_rec.refresh_from_db()
        self.assertEqual(first_rec.status, "completed")

    def test_rule_6_positive_feedback_when_daily_goals_met_consistently(self):
        subj = Subject.objects.create(student=self.bob, name="Artificial Intelligence", code="CS610")
        for day_offset in (1, 2, 3, 4):
            start = self.now - timedelta(days=day_offset)
            StudySession.objects.create(
                student=self.bob,
                subject=subj,
                mode="pomodoro",
                started_at=start,
                ended_at=start + timedelta(minutes=130),
                duration_minutes=130,
            )

        recs = list(generate_recommendations_for_student(self.bob))
        positive = [r for r in recs if r.reason_code == "positive_feedback"]
        self.assertEqual(len(positive), 1)
        self.assertEqual(positive[0].priority_level, "positive")
