"""Tests for Exam CRUD, ExamResult validation, and marks grading."""
from datetime import timedelta
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from apps.academics.models import Subject
from apps.exams.models import Exam, ExamResult

User = get_user_model()


class ExamsModuleTests(TestCase):
    """Verify Exam scheduling, marks entry, and validation constraints."""

    def setUp(self):
        self.user = User.objects.create_user(username="kiran", email="kiran@edu.test", password="Password123!")
        self.subject = Subject.objects.create(student=self.user, name="Machine Learning", code="CS702")
        self.exam = Exam.objects.create(
            student=self.user,
            subject=self.subject,
            title="ML Midterm",
            exam_type="midterm",
            exam_date=timezone.now() + timedelta(days=4),
        )

    def test_exam_result_cannot_exceed_max_marks(self):
        invalid = ExamResult(exam=self.exam, max_marks=100, obtained_marks=105)
        with self.assertRaises(ValidationError):
            invalid.full_clean()

    def test_marks_entry_updates_exam_completion_and_calculates_grade(self):
        self.client.force_login(self.user)
        resp = self.client.post(
            reverse("exams:result", kwargs={"pk": self.exam.pk}),
            {
                "max_marks": "100",
                "obtained_marks": "88",
                "weightage_percent": "40",
                "remarks": "Strong performance on regression problems.",
            },
        )
        self.assertRedirects(resp, reverse("exams:list"))
        self.exam.refresh_from_db()
        self.assertTrue(self.exam.is_completed)
        self.assertEqual(self.exam.result.percentage, 88.0)
        self.assertEqual(self.exam.result.letter_grade, "A")
