"""Database integrity tests for StudyStreak, Badge, and StudentBadge uniqueness."""
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase

from apps.achievements.models import Badge, StudentBadge, StudyStreak

User = get_user_model()


class AchievementsDatabaseTests(TestCase):
    """Verify OneToOne streak uniqueness and StudentBadge duplicate prevention."""

    def setUp(self):
        self.user = User.objects.create_user(username="ach_u", email="ach@edu.test", password="Password123!")
        self.badge = Badge.objects.create(
            code="test-badge",
            name="Test Badge",
            description="Test description",
            rule_type="total_hours",
            threshold=1,
        )

    def test_student_badge_unique_constraint_prevents_duplicates(self):
        StudentBadge.objects.create(student=self.user, badge=self.badge)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                StudentBadge.objects.create(student=self.user, badge=self.badge)

    def test_study_streak_one_to_one_prevents_duplicates(self):
        StudyStreak.objects.create(student=self.user, current_streak=3, longest_streak=5)
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                StudyStreak.objects.create(student=self.user, current_streak=1, longest_streak=1)
