"""End-to-end integration, security (CSRF/open-redirect), and health-check tests."""
import json
from datetime import date, time, timedelta
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from apps.academics.models import Subject, SyllabusTopic
from apps.exams.models import Exam, ExamResult
from apps.planner.models import StudyBlock, StudyGoal
from apps.recommendations.models import StudyRecommendation
from apps.resources.models import StudyNote
from apps.tasks.models import Task
from apps.timer.models import ActiveStudyTimer, StudySession

User = get_user_model()


class SecurityAndIntegrationTests(TestCase):
    """Verify health check, CSRF enforcement, open-redirect blocking, and full cross-app flow."""

    def test_health_check_endpoint(self):
        resp = self.client.get(reverse("health_check"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json()["status"], "ok")

    def test_open_redirect_is_blocked_on_next_param(self):
        user = User.objects.create_user(username="secuser", email="sec@edu.test", password="Password123!")
        task = Task.objects.create(
            student=user,
            title="Security Test Task",
            due_date=timezone.now() + timedelta(days=1),
        )
        self.client.force_login(user)

        for malicious_next in ("//evil.com/phish", "https://evil.com/steal"):
            resp = self.client.post(
                reverse("tasks:toggle", kwargs={"pk": task.pk}),
                {"next": malicious_next},
            )
            self.assertRedirects(resp, reverse("tasks:list"))

    def test_csrf_enforced_on_state_mutating_endpoints(self):
        user = User.objects.create_user(username="csrfuser", email="csrf@edu.test", password="Password123!")
        subj = Subject.objects.create(student=user, name="Security Engineering", code="CS900")
        csrf_client = Client(enforce_csrf_checks=True)
        csrf_client.force_login(user)

        resp = csrf_client.post(
            reverse("timer:api_start"),
            data=json.dumps({"timer_mode": "focus", "subject_id": subj.pk}),
            content_type="application/json",
        )
        self.assertEqual(resp.status_code, 403)

    def test_full_end_to_end_student_workflow_across_all_modules(self):
        # 1. Register
        reg_resp = self.client.post(
            reverse("accounts:register"),
            {
                "first_name": "Ananya",
                "last_name": "Patel",
                "username": "ananya",
                "email": "ananya@university.edu",
                "password1": "StrongPass123!",
                "password2": "StrongPass123!",
            },
        )
        self.assertRedirects(reg_resp, reverse("dashboard:index"))
        user = User.objects.get(username="ananya")

        # 2. Create Subject & Syllabus Topic
        self.client.post(
            reverse("academics:create"),
            {
                "name": "Software Architecture",
                "code": "CS705",
                "credits": "4.0",
                "target_percentage": "85.00",
                "color_hex": "#4f46e5",
            },
        )
        subject = Subject.objects.get(student=user, code="CS705")
        self.client.post(reverse("academics:topic_add", kwargs={"pk": subject.pk}), {"title": "MVT Pattern", "order": 1})

        # 3. Create Task & Goal & StudyBlock
        now = timezone.now()
        today = timezone.localdate()
        self.client.post(
            reverse("tasks:create"),
            {
                "title": "Architecture Case Study",
                "subject": subject.pk,
                "task_type": "assignment",
                "priority": "high",
                "status": "todo",
                "due_date": (timezone.localtime(now) + timedelta(hours=12)).strftime("%Y-%m-%dT%H:%M"),
                "estimated_minutes": 60,
            },
        )
        StudyGoal.objects.create(
            student=user,
            subject=subject,
            title="Architecture Weekly Target",
            goal_type="subject_hours",
            target_value=1.0,
            start_date=today - timedelta(days=1),
            end_date=today + timedelta(days=5),
        )
        StudyBlock.objects.create(
            student=user,
            subject=subject,
            title="MVT Deep Dive",
            scheduled_date=today,
            start_time=time(10, 0),
            end_time=time(11, 0),
        )

        # 4. Run Study Timer (start -> stop -> saves StudySession & Streak)
        self.client.post(
            reverse("timer:api_start"),
            data=json.dumps({"timer_mode": "focus", "subject_id": subject.pk}),
            content_type="application/json",
        )
        self.client.post(
            reverse("timer:api_stop"),
            data=json.dumps({"save": True}),
            content_type="application/json",
        )

        # 5. Add Exam & Marks + Note
        exam = Exam.objects.create(
            student=user,
            subject=subject,
            title="Architecture Quiz",
            exam_date=now + timedelta(days=2),
        )
        ExamResult.objects.create(exam=exam, max_marks=100, obtained_marks=35)
        self.client.post(
            reverse("resources:note_create"),
            {"title": "Clean Architecture Notes", "subject": subject.pk, "content": "Separation of concerns."},
        )

        # 6. Verify Dashboard, Analytics, Notifications, Achievements, and Recommendations load 200 OK
        for route_name in (
            "dashboard:index",
            "academics:list",
            "tasks:list",
            "planner:daily",
            "planner:weekly",
            "planner:goals",
            "timer:workspace",
            "timer:sessions",
            "exams:list",
            "analytics:dashboard",
            "resources:notes",
            "resources:files",
            "notifications:list",
            "achievements:list",
            "recommendations:list",
            "accounts:profile",
        ):
            resp = self.client.get(reverse(route_name))
            self.assertEqual(resp.status_code, 200, f"Failed loading {route_name}")

        dash_resp = self.client.get(reverse("dashboard:index"))
        self.assertContains(dash_resp, "Software Architecture")
        self.assertContains(dash_resp, "Architecture Case Study")
        self.assertContains(dash_resp, "Urgent Revision Needed in Software Architecture")


class DatabaseIntegrityTests(TestCase):
    """Direct database constraint, on_delete, and state-sync tests across all models."""

    def setUp(self):
        self.user = User.objects.create_user(
            username="db_tester",
            email="DB.Tester@Example.COM",
            password="Password123!",
        )
        self.subject = Subject.objects.create(student=self.user, name="Data Structures", code="cs201")
        self.now = timezone.now()
        self.today = timezone.localdate()

    def test_user_email_normalized_and_ci_unique(self):
        self.assertEqual(self.user.email, "db.tester@example.com")
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                User.objects.create_user(
                    username="db_tester_2",
                    email="db.tester@example.com",
                    password="Password123!",
                )

    def test_subject_protect_set_null_and_cascade_deletion(self):
        # Historical StudySession protects Subject from deletion
        StudySession.objects.create(
            student=self.user,
            subject=self.subject,
            mode="manual",
            started_at=self.now - timedelta(minutes=30),
            ended_at=self.now,
            duration_minutes=30,
        )
        with self.assertRaises(ProtectedError):
            self.subject.delete()

        # SubjectDeleteView handles ProtectedError gracefully and redirects with warning
        self.client.force_login(self.user)
        del_resp = self.client.post(reverse("academics:delete", kwargs={"pk": self.subject.pk}))
        self.assertRedirects(del_resp, reverse("academics:detail", kwargs={"pk": self.subject.pk}))
        self.assertTrue(Subject.objects.filter(pk=self.subject.pk).exists())

        # Subject without sessions/exams can be deleted; Task/Note/Goal use SET_NULL, SyllabusTopic uses CASCADE
        clean_subj = Subject.objects.create(student=self.user, name="Temp Elective", code="EL101")
        SyllabusTopic.objects.create(subject=clean_subj, title="Unit 1")
        task = Task.objects.create(student=self.user, subject=clean_subj, title="Read Ch 1", due_date=self.now)
        note = StudyNote.objects.create(student=self.user, subject=clean_subj, title="Lecture 1", content="Notes")
        goal = StudyGoal.objects.create(
            student=self.user,
            subject=clean_subj,
            title="Elective Goal",
            target_value=2.0,
            start_date=self.today,
            end_date=self.today,
        )

        clean_subj.delete()
        task.refresh_from_db()
        note.refresh_from_db()
        goal.refresh_from_db()
        self.assertIsNone(task.subject)
        self.assertIsNone(note.subject)
        self.assertIsNone(goal.subject)
        self.assertEqual(SyllabusTopic.objects.filter(subject_id=clean_subj.pk).count(), 0)

    def test_exam_result_db_check_constraints(self):
        exam = Exam.objects.create(
            student=self.user,
            subject=self.subject,
            title="Midterm",
            exam_date=self.now,
        )
        for bad_kwargs in (
            {"max_marks": 0, "obtained_marks": 0, "weightage_percent": 50},
            {"max_marks": 100, "obtained_marks": -1, "weightage_percent": 50},
            {"max_marks": 100, "obtained_marks": 101, "weightage_percent": 50},
            {"max_marks": 100, "obtained_marks": 80, "weightage_percent": 110},
        ):
            with self.assertRaises(IntegrityError):
                with transaction.atomic():
                    ExamResult.objects.create(exam=exam, **bad_kwargs)

    def test_recommendation_db_constraints_and_acted_at_sync(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                StudyRecommendation.objects.create(
                    student=self.user,
                    rule_key="",
                    reason_code="exam_soon",
                    title="Blank Rule Key",
                    action_summary="Test",
                    generated_for_date=self.today,
                )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                StudyRecommendation.objects.create(
                    student=self.user,
                    rule_key="bad-score",
                    priority_score=150,
                    reason_code="exam_soon",
                    title="Out of bounds",
                    action_summary="Test",
                    generated_for_date=self.today,
                )

        rec = StudyRecommendation.objects.create(
            student=self.user,
            rule_key="valid-rule-1",
            priority_score=80,
            reason_code="exam_soon",
            title="Revise Trees",
            action_summary="Focus 60m",
            generated_for_date=self.today,
        )
        self.assertIsNone(rec.acted_at)

        rec.status = "completed"
        rec.save(update_fields=["status"])
        rec.refresh_from_db()
        self.assertIsNotNone(rec.acted_at)

        rec.status = "active"
        rec.save(update_fields=["status"])
        rec.refresh_from_db()
        self.assertIsNone(rec.acted_at)

    def test_task_ordering_and_update_fields_and_planner_timer_constraints(self):
        t_done = Task.objects.create(
            student=self.user, title="Done", status="completed", priority="urgent", due_date=self.now
        )
        t_todo = Task.objects.create(
            student=self.user, title="Todo", status="todo", priority="high", due_date=self.now
        )
        self.assertEqual(
            list(Task.objects.filter(student=self.user).values_list("title", flat=True)),
            ["Todo", "Done"],
        )
        t_todo.status = "completed"
        t_todo.save(update_fields=["status"])
        t_todo.refresh_from_db()
        self.assertIsNotNone(t_todo.completed_at)
        t_done.status = "todo"
        t_done.save(update_fields=["status"])
        t_done.refresh_from_db()
        self.assertIsNone(t_done.completed_at)

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                StudyBlock.objects.create(
                    student=self.user,
                    subject=self.subject,
                    title="Bad Block",
                    scheduled_date=self.today,
                    start_time=time(11, 0),
                    end_time=time(10, 0),
                )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                StudyGoal.objects.create(
                    student=self.user,
                    subject=self.subject,
                    title="Zero Target",
                    target_value=0,
                    start_date=self.today,
                    end_date=self.today,
                )

        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                ActiveStudyTimer.objects.create(
                    student=self.user,
                    subject=self.subject,
                    timer_mode="focus",
                    status="running",
                    target_duration_seconds=1500,
                    started_at=self.now,
                    last_resumed_at=None,
                )
