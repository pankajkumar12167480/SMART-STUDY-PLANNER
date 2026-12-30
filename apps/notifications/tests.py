"""Database integrity tests for Notification read/unread sync and constraints."""
from django.contrib.auth import get_user_model
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.utils import timezone

from apps.notifications.models import Notification

User = get_user_model()


class NotificationDatabaseTests(TestCase):
    """Verify Notification read_at sync, unique source_key, and DB CheckConstraint."""

    def setUp(self):
        self.user = User.objects.create_user(username="notif_u", email="nu@edu.test", password="Password123!")

    def test_is_read_and_read_at_synchronize_on_save_and_update_fields(self):
        notif = Notification.objects.create(
            student=self.user,
            category="task_due",
            title="Assignment Reminder",
            message="Due tomorrow",
            source_key="task-1-2026-12-29",
        )
        self.assertFalse(notif.is_read)
        self.assertIsNone(notif.read_at)

        notif.is_read = True
        notif.save(update_fields=["is_read"])
        notif.refresh_from_db()
        self.assertIsNotNone(notif.read_at)

        notif.is_read = False
        notif.save(update_fields=["is_read"])
        notif.refresh_from_db()
        self.assertIsNone(notif.read_at)

    def test_db_constraints_block_inconsistent_read_state_and_duplicate_source_key(self):
        Notification.objects.create(
            student=self.user,
            title="First",
            message="Msg",
            source_key="dup-key-1",
        )
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Notification.objects.create(
                    student=self.user,
                    title="Duplicate",
                    message="Msg",
                    source_key="dup-key-1",
                )

        # Bypass save() via bulk_create to test DB CheckConstraint directly
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Notification.objects.bulk_create(
                    [
                        Notification(
                            student=self.user,
                            title="Bad Read State",
                            message="Msg",
                            is_read=True,
                            read_at=None,
                            created_at=timezone.now(),
                            updated_at=timezone.now(),
                        )
                    ]
                )
