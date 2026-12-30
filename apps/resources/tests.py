"""Tests for StudyNote, StudyResource, Notifications, Analytics, and Recommendations."""
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.academics.models import Subject
from apps.exams.models import Exam, ExamResult
from apps.notifications.models import Notification
from apps.notifications.services import sync_student_reminders
from apps.resources.models import StudyNote
from apps.tasks.models import Task
from apps.timer.models import StudySession

User = get_user_model()


class ResourcesNotificationsAnalyticsTests(TestCase):
    """Verify notes, automated reminders, Chart.js APIs, and smart recommendations."""

    def setUp(self):
        self.user = User.objects.create_user(username="sara", email="sara@edu.test", password="Password123!")
        self.other = User.objects.create_user(username="dev", email="dev@edu.test", password="Password123!")
        self.subject = Subject.objects.create(
            student=self.user, name="Distributed Systems", code="CS801", target_percentage=90
        )

    def test_notes_crud_and_pin_isolation(self):
        self.client.force_login(self.user)
        self.client.post(
            reverse("resources:note_create"),
            {
                "title": "Raft Consensus Notes",
                "subject": self.subject.pk,
                "tags": "consensus,raft",
                "content": "Leader election and log replication invariants.",
                "is_pinned": False,
            },
        )
        note = StudyNote.objects.get(student=self.user)
        self.client.post(reverse("resources:note_pin", kwargs={"pk": note.pk}))
        note.refresh_from_db()
        self.assertTrue(note.is_pinned)

        self.client.force_login(self.other)
        self.assertEqual(self.client.post(reverse("resources:note_delete", kwargs={"pk": note.pk})).status_code, 404)

    def test_notifications_sync_and_mark_read(self):
        Task.objects.create(
            student=self.user,
            subject=self.subject,
            title="Paxos Paper Summary",
            due_date=timezone.now() + timedelta(hours=12),
        )
        created = sync_student_reminders(self.user)
        self.assertEqual(len(created), 1)
        # Re-running sync on the same day must not create duplicates
        self.assertEqual(len(sync_student_reminders(self.user)), 0)

        self.client.force_login(self.user)
        self.client.post(reverse("notifications:mark_all_read"))
        self.assertEqual(Notification.objects.filter(student=self.user, is_read=False).count(), 0)

    def test_analytics_apis_and_smart_recommendations(self):
        now = timezone.now()
        StudySession.objects.create(
            student=self.user,
            subject=self.subject,
            mode="manual",
            started_at=now - timedelta(minutes=90),
            ended_at=now,
            duration_minutes=90,
        )
        exam = Exam.objects.create(
            student=self.user,
            subject=self.subject,
            title="DS Quiz 1",
            exam_date=now + timedelta(days=3),
        )
        ExamResult.objects.create(exam=exam, max_marks=100, obtained_marks=72)

        self.client.force_login(self.user)
        hours_resp = self.client.get(reverse("analytics:api_study_hours"))
        self.assertEqual(hours_resp.status_code, 200)
        self.assertEqual(len(hours_resp.json()["labels"]), 7)

        dist_resp = self.client.get(reverse("analytics:api_subject_distribution"))
        self.assertEqual(dist_resp.json()["hours"], [1.5])

        rec_resp = self.client.get(reverse("recommendations:list"))
        self.assertEqual(rec_resp.status_code, 200)
        self.assertContains(rec_resp, "Distributed Systems")
