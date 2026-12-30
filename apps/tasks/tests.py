"""Tests for Task CRUD, filtering, completion toggle, and IDOR protection."""
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.academics.models import Subject
from apps.tasks.models import Task

User = get_user_model()


class TasksModuleTests(TestCase):
    """Verify Task CRUD, status toggling, and cross-user isolation."""

    def setUp(self):
        self.alice = User.objects.create_user(username="alice", email="alice@edu.test", password="Password123!")
        self.bob = User.objects.create_user(username="bob", email="bob@edu.test", password="Password123!")
        self.alice_subj = Subject.objects.create(student=self.alice, name="Algorithms", code="CS501")
        self.alice_task = Task.objects.create(
            student=self.alice,
            subject=self.alice_subj,
            title="Graph Theory Lab",
            due_date=timezone.now() + timedelta(days=2),
        )

    def test_task_create_and_toggle_completion(self):
        self.client.force_login(self.alice)
        due_str = (timezone.localtime(timezone.now()) + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
        resp = self.client.post(
            reverse("tasks:create"),
            {
                "title": "Dynamic Programming Worksheet",
                "subject": self.alice_subj.pk,
                "task_type": "assignment",
                "priority": "high",
                "status": "todo",
                "due_date": due_str,
                "estimated_minutes": 90,
            },
        )
        self.assertRedirects(resp, reverse("tasks:list"))
        task = Task.objects.get(title="Dynamic Programming Worksheet")

        self.client.post(reverse("tasks:toggle", kwargs={"pk": task.pk}))
        task.refresh_from_db()
        self.assertEqual(task.status, "completed")
        self.assertIsNotNone(task.completed_at)

    def test_bob_cannot_modify_alice_task_or_link_alice_subject(self):
        self.client.force_login(self.bob)
        self.assertEqual(self.client.post(reverse("tasks:toggle", kwargs={"pk": self.alice_task.pk})).status_code, 404)
        self.assertEqual(self.client.post(reverse("tasks:delete", kwargs={"pk": self.alice_task.pk})).status_code, 404)

        due_str = (timezone.localtime(timezone.now()) + timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
        resp = self.client.post(
            reverse("tasks:create"),
            {
                "title": "Forged Subject Task",
                "subject": self.alice_subj.pk,
                "task_type": "assignment",
                "priority": "medium",
                "status": "todo",
                "due_date": due_str,
                "estimated_minutes": 30,
            },
        )
        self.assertEqual(resp.status_code, 200)
        self.assertFalse(Task.objects.filter(title="Forged Subject Task").exists())
