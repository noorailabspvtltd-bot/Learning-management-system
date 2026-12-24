from importlib import import_module
from types import SimpleNamespace

from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser, Group
from django.db import IntegrityError, connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase
from rest_framework import status
from rest_framework.test import APIRequestFactory, APITestCase

from students.models import Student

from .models import Trainer
from .permissions import IsAdmin, IsAdminOrTrainer, IsStudent, IsTrainer
from .utils import get_linked_trainer, get_role


class TrainerListEndpointTests(APITestCase):
    def setUp(self):
        self.User = get_user_model()
        self.trainer_group, _ = Group.objects.get_or_create(name="TRAINER")
        self.student_group, _ = Group.objects.get_or_create(name="STUDENT")

    def make_trainer(self, username, *, first_name="", last_name="", is_active=True, profile_active=True):
        user = self.User.objects.create_user(
            username=username,
            first_name=first_name,
            last_name=last_name,
            password="safe-password",
            is_active=is_active,
        )
        user.groups.add(self.trainer_group)
        trainer = Trainer.objects.create(user=user, is_active=profile_active)
        return user, trainer

    def test_admin_can_list_active_trainers_with_only_required_fields(self):
        admin = self.User.objects.create_superuser(
            username="trainer-list-admin",
            email="trainer-list-admin@example.com",
            password="safe-password",
        )
        _, active_named = self.make_trainer(
            "active-trainer",
            first_name="Ayesha",
            last_name="Khan",
        )
        _, active_unnamed = self.make_trainer("unnamed-trainer")
        self.make_trainer("inactive-user-trainer", is_active=False)
        self.make_trainer("inactive-profile-trainer", profile_active=False)

        self.client.force_authenticate(admin)
        response = self.client.get("/api/trainers/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data,
            [
                {"id": active_named.id, "name": "Ayesha Khan"},
                {"id": active_unnamed.id, "name": "unnamed-trainer"},
            ],
        )
        for item in response.data:
            self.assertEqual(set(item), {"id", "name"})

    def test_trainer_cannot_list_trainers(self):
        _, trainer_profile = self.make_trainer("trainer-role-user")

        self.client.force_authenticate(trainer_profile.user)
        response = self.client.get("/api/trainers/")

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_student_cannot_list_trainers(self):
        student = self.User.objects.create_user(
            username="student-role-user",
            password="safe-password",
        )
        student.groups.add(self.student_group)

        self.client.force_authenticate(student)
        response = self.client.get("/api/trainers/")

        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)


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

    def test_get_linked_trainer_requires_active_user_and_profile(self):
        user = self.User.objects.create_user(username="linked-trainer", password="safe-password")
        trainer = Trainer.objects.create(user=user)
        self.assertEqual(get_linked_trainer(user), trainer)

        missing_profile = self.User.objects.create_user(
            username="no-trainer-profile",
            password="safe-password",
        )
        self.assertIsNone(get_linked_trainer(missing_profile))
        self.assertIsNone(get_linked_trainer(AnonymousUser()))

        trainer.is_active = False
        trainer.save(update_fields=["is_active"])
        self.assertIsNone(get_linked_trainer(user))

        trainer.is_active = True
        trainer.save(update_fields=["is_active"])
        user.is_active = False
        user.save(update_fields=["is_active"])
        self.assertIsNone(get_linked_trainer(user))

    def test_trainer_name_uses_full_name_then_username(self):
        named_user = self.User.objects.create_user(
            username="named-trainer",
            first_name="Rohit",
            last_name="Lohar",
            password="safe-password",
        )
        unnamed_user = self.User.objects.create_user(
            username="unnamed-trainer",
            password="safe-password",
        )

        self.assertEqual(Trainer.objects.create(user=named_user).name, "Rohit Lohar")
        self.assertEqual(Trainer.objects.create(user=unnamed_user).name, "unnamed-trainer")

    def test_role_group_migration_forward_and_reverse(self):
        migration_module = import_module("accounts.migrations.0002_create_role_groups")
        migration_apps = MigrationExecutor(connection).loader.project_state(
            [("accounts", "0001_initial"), ("auth", "0012_alter_user_first_name_max_length")]
        ).apps
        GroupModel = migration_apps.get_model("auth", "Group")
        GroupModel.objects.filter(name__in=migration_module.ROLE_NAMES).delete()
        existing_admin = Group.objects.create(name="ADMIN")
        existing_admin_id = existing_admin.pk
        schema_editor = SimpleNamespace(connection=connection)

        migration_module.create_role_groups(migration_apps, schema_editor)

        self.assertEqual(
            set(Group.objects.filter(name__in=migration_module.ROLE_NAMES).values_list("name", flat=True)),
            set(migration_module.ROLE_NAMES),
        )
        self.assertEqual(Group.objects.get(name="ADMIN").pk, existing_admin_id)

        Group.objects.get_or_create(name="UNRELATED")
        migration_module.remove_role_groups(migration_apps, schema_editor)

        self.assertFalse(Group.objects.filter(name__in=migration_module.ROLE_NAMES).exists())
        self.assertTrue(Group.objects.filter(name="UNRELATED").exists())

        migration_module.remove_role_groups(migration_apps, schema_editor)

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

        unlinked_trainer = self.User.objects.create_user(username="p-unlinked", password="safe-password")
        self.add_role(unlinked_trainer, "TRAINER")
        unlinked_request = self.factory.get("/")
        unlinked_request.user = unlinked_trainer
        self.assertFalse(IsTrainer().has_permission(unlinked_request, None))
        self.assertFalse(IsAdminOrTrainer().has_permission(unlinked_request, None))

        anonymous_request = self.factory.get("/")
        anonymous_request.user = AnonymousUser()
        self.assertFalse(IsAdmin().has_permission(anonymous_request, None))
        self.assertFalse(IsTrainer().has_permission(anonymous_request, None))
        self.assertFalse(IsStudent().has_permission(anonymous_request, None))
        self.assertFalse(IsAdminOrTrainer().has_permission(anonymous_request, None))

        trainer_profile = trainer_user.trainer_profile
        trainer_profile.is_active = False
        trainer_profile.save(update_fields=["is_active"])
        self.assertFalse(IsTrainer().has_permission(trainer_request, None))
        self.assertFalse(IsAdminOrTrainer().has_permission(trainer_request, None))
