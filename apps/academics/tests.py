"""Tests for Subject CRUD, SyllabusTopic tracking, and ownership isolation."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from apps.academics.models import Subject, SyllabusTopic

User = get_user_model()


class AcademicsModuleTests(TestCase):
    """Verify Subject & SyllabusTopic operations and student isolation."""

    def setUp(self):
        self.alice = User.objects.create_user(username="alice", email="alice@edu.test", password="Password123!")
        self.bob = User.objects.create_user(username="bob", email="bob@edu.test", password="Password123!")
        self.alice_subject = Subject.objects.create(
            student=self.alice, name="Operating Systems", code="CS601", credits=4.0
        )

    def test_subject_crud_and_syllabus_toggle(self):
        self.client.force_login(self.alice)
        create_resp = self.client.post(
            reverse("academics:create"),
            {
                "name": "Database Systems",
                "code": "cs602",
                "instructor": "Dr. Rao",
                "credits": "3.0",
                "target_percentage": "85.00",
                "color_hex": "#0ea5e9",
            },
        )
        self.assertRedirects(create_resp, reverse("academics:list"))
        created = Subject.objects.get(student=self.alice, code="CS602")
        self.assertEqual(created.name, "Database Systems")

        topic_resp = self.client.post(
            reverse("academics:topic_add", kwargs={"pk": created.pk}),
            {"title": "Normalization", "order": 1},
        )
        self.assertRedirects(topic_resp, reverse("academics:detail", kwargs={"pk": created.pk}))
        topic = SyllabusTopic.objects.get(subject=created)
        self.assertFalse(topic.is_completed)

        self.client.post(reverse("academics:topic_toggle", kwargs={"topic_id": topic.pk}))
        topic.refresh_from_db()
        self.assertTrue(topic.is_completed)
        self.assertEqual(created.syllabus_progress_percent, 100)

    def test_cannot_access_or_modify_other_students_subject(self):
        self.client.force_login(self.bob)
        self.assertEqual(self.client.get(reverse("academics:detail", kwargs={"pk": self.alice_subject.pk})).status_code, 404)
        self.assertEqual(self.client.get(reverse("academics:edit", kwargs={"pk": self.alice_subject.pk})).status_code, 404)
        self.assertEqual(self.client.post(reverse("academics:delete", kwargs={"pk": self.alice_subject.pk})).status_code, 404)
        self.assertTrue(Subject.objects.filter(pk=self.alice_subject.pk).exists())
