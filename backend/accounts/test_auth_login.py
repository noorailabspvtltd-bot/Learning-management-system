from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import connection
from django.test import TestCase, TransactionTestCase
from django.db.migrations.executor import MigrationExecutor
from rest_framework.test import APIClient, APIRequestFactory

from students.models import Student

from .models import Trainer
from .permissions import IsStudent

PASSWORD = "safe-test-password"


def make_user(username, role=None, **extra):
    user = get_user_model().objects.create_user(username=username, password=PASSWORD, **extra)
    if role:
        user.groups.add(Group.objects.get(name=role))
    return user


class SharedLoginAndMeTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = make_user("admin1", "ADMIN", first_name="Ada", last_name="Admin")
        self.trainer_user = make_user("trainer1", "TRAINER", first_name="Tara", last_name="Trainer")
        self.trainer = Trainer.objects.create(user=self.trainer_user)
        self.student_user = make_user("student1", "STUDENT", first_name="Sam", last_name="Student")
        self.student = Student.objects.create(
            first_name="Sam", last_name="Student", email="sam@example.com", user=self.student_user
        )

    def login(self, username, password=PASSWORD):
        return self.client.post(
            "/api/auth/token/", {"username": username, "password": password}, format="json"
        )

    def me_as(self, username):
        token = self.login(username)
        self.assertEqual(token.status_code, 200, token.data)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.data['access']}")
        return self.client.get("/api/auth/me/")

    def test_each_role_logs_in_and_me_returns_the_role(self):
        expected = {
            "admin1": {"role": "ADMIN", "student_id": None, "trainer_id": None},
            "trainer1": {"role": "TRAINER", "student_id": None, "trainer_id": self.trainer.id},
            "student1": {"role": "STUDENT", "student_id": self.student.id, "trainer_id": None},
        }
        for username, values in expected.items():
            with self.subTest(username=username):
                response = self.me_as(username)
                self.assertEqual(response.status_code, 200)
                user = get_user_model().objects.get(username=username)
                self.assertEqual(
                    response.data,
                    {
                        "id": user.id,
                        "username": username,
                        "first_name": user.first_name,
                        "last_name": user.last_name,
                        **values,
                    },
                )

    def test_superuser_is_admin(self):
        get_user_model().objects.create_superuser(
            username="root", email="root@example.com", password=PASSWORD
        )
        self.assertEqual(self.me_as("root").data["role"], "ADMIN")

    def test_user_without_role_gets_null_role(self):
        make_user("nobody")
        response = self.me_as("nobody")
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.data["role"])

    def test_wrong_password_returns_401(self):
        self.assertEqual(self.login("student1", "wrong-password").status_code, 401)

    def test_me_without_token_returns_401(self):
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 401)

    def test_me_with_bad_token_returns_401(self):
        self.client.credentials(HTTP_AUTHORIZATION="Bearer not-a-real-token")
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 401)

    def test_refresh_token_gives_a_new_access_token(self):
        token = self.login("trainer1")
        response = self.client.post(
            "/api/auth/token/refresh/", {"refresh": token.data["refresh"]}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("access", response.data)


class IsStudentEdgeCaseTests(TestCase):
    """Cases left over from the auth-skeleton review (PR #7)."""

    def setUp(self):
        self.factory = APIRequestFactory()

    def has_permission(self, user):
        request = self.factory.get("/")
        request.user = user
        return IsStudent().has_permission(request, None)

    def test_student_group_without_linked_student_is_refused(self):
        self.assertFalse(self.has_permission(make_user("lonely", "STUDENT")))

    def test_inactive_linked_student_is_refused(self):
        user = make_user("former", "STUDENT")
        Student.objects.create(
            first_name="Former", last_name="Student", email="former@example.com",
            user=user, is_active=False,
        )
        self.assertFalse(self.has_permission(user))


class StudentLoginDataMigrationTests(TransactionTestCase):
    """attendance 0003 copies each old StudentPortalProfile.user into Student.user."""

    before = [
        ("attendance", "0002_student_portal_profile"),
        ("students", "0001_initial"),
    ]
    after = [("attendance", "0003_link_student_portal_profiles")]

    def tearDown(self):
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(executor.loader.graph.leaf_nodes())

    def test_portal_profile_user_is_copied_to_student(self):
        executor = MigrationExecutor(connection)
        executor.migrate(self.before)
        old_apps = executor.loader.project_state(self.before).apps
        User = old_apps.get_model("auth", "User")
        OldStudent = old_apps.get_model("students", "Student")
        Profile = old_apps.get_model("attendance", "StudentPortalProfile")
        user = User.objects.create(username="legacy-student", password="x")
        student = OldStudent.objects.create(
            first_name="Legacy", last_name="Student", email="legacy@example.com"
        )
        Profile.objects.create(user=user, student=student, student_number="L-1")

        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(self.after)

        new_apps = executor.loader.project_state(self.after).apps
        NewStudent = new_apps.get_model("students", "Student")
        self.assertEqual(NewStudent.objects.get(pk=student.pk).user_id, user.pk)
