from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import IntegrityError
from django.test import TestCase
from rest_framework.test import APIRequestFactory

from students.models import Student

from .models import Trainer
from .permissions import IsAdmin, IsAdminOrTrainer, IsStudent, IsTrainer
from .utils import get_role


class AccountsRoleTests(TestCase):
    def setUp(self):
        self.factory = APIRequestFactory()
        self.User = get_user_model()

    def add_role(self, user, role):
        user.groups.add(Group.objects.get(name=role))

    def test_role_groups_exist_and_role_priority_is_deterministic(self):
        self.assertEqual(
            set(Group.objects.filter(name__in=["ADMIN", "TRAINER", "STUDENT"]).values_list("name", flat=True)),
            {"ADMIN", "TRAINER", "STUDENT"},
        )
        user = self.User.objects.create_user(username="multi", password="safe-password")
        self.add_role(user, "STUDENT")
        self.add_role(user, "TRAINER")
        self.add_role(user, "ADMIN")
        self.assertEqual(get_role(user), "ADMIN")

    def test_superuser_trainer_student_and_unrecognized_roles(self):
        superuser = self.User.objects.create_superuser(
            username="root",
            email="root@example.com",
            password="safe-password",
        )
        trainer = self.User.objects.create_user(username="trainer", password="safe-password")
        student = self.User.objects.create_user(username="student", password="safe-password")
        neutral = self.User.objects.create_user(username="neutral", password="safe-password")
        inactive = self.User.objects.create_user(
            username="inactive",
            password="safe-password",
            is_active=False,
        )
        self.add_role(trainer, "TRAINER")
        self.add_role(student, "STUDENT")
        self.add_role(inactive, "ADMIN")

        self.assertEqual(get_role(superuser), "ADMIN")
        self.assertEqual(get_role(trainer), "TRAINER")
        self.assertEqual(get_role(student), "STUDENT")
        self.assertIsNone(get_role(neutral))
        self.assertIsNone(get_role(inactive))
        self.assertIsNone(get_role(None))

    def test_trainer_profile_prevents_duplicate_profiles(self):
        user = self.User.objects.create_user(username="trainer-profile", password="safe-password")
        Trainer.objects.create(user=user)
        with self.assertRaises(IntegrityError):
            Trainer.objects.create(user=user)

    def test_permission_classes_for_roles_and_active_profiles(self):
        trainer_user = self.User.objects.create_user(username="p-trainer", password="safe-password")
        student_user = self.User.objects.create_user(username="p-student", password="safe-password")
        admin_user = self.User.objects.create_superuser(
            username="p-admin",
            email="p-admin@example.com",
            password="safe-password",
        )
        self.add_role(trainer_user, "TRAINER")
        self.add_role(student_user, "STUDENT")
        Trainer.objects.create(user=trainer_user)
        Student.objects.create(
            first_name="Active",
            last_name="Student",
            email="active@example.com",
            user=student_user,
            is_active=True,
        )

        trainer_request = self.factory.get("/")
        trainer_request.user = trainer_user
        student_request = self.factory.get("/")
        student_request.user = student_user
        admin_request = self.factory.get("/")
        admin_request.user = admin_user

        self.assertTrue(IsAdmin().has_permission(admin_request, None))
        self.assertFalse(IsAdmin().has_permission(trainer_request, None))
        self.assertTrue(IsTrainer().has_permission(trainer_request, None))
        self.assertFalse(IsTrainer().has_permission(student_request, None))
        self.assertTrue(IsStudent().has_permission(student_request, None))
        self.assertFalse(IsStudent().has_permission(trainer_request, None))
        self.assertTrue(IsAdminOrTrainer().has_permission(admin_request, None))
        self.assertTrue(IsAdminOrTrainer().has_permission(trainer_request, None))
        self.assertFalse(IsAdminOrTrainer().has_permission(student_request, None))
