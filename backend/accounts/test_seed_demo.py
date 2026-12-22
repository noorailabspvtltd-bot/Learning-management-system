import os
from datetime import timedelta
from io import StringIO
from unittest import mock

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.utils import timezone

from accounts.models import Trainer
from accounts.utils import get_linked_student, get_linked_trainer, get_role
from assignments.models import Assignment
from batches.models import Batch
from courses.models import Lesson, PracticeCourse
from students.models import Student

TEST_PASSWORD = "seed-test-pass-123"


def run_seed(password=TEST_PASSWORD):
    """Run seed_demo with DEMO_PASSWORD set to `password` (None = not set at all)."""
    env = {key: value for key, value in os.environ.items() if key != "DEMO_PASSWORD"}
    if password is not None:
        env["DEMO_PASSWORD"] = password
    out = StringIO()
    with mock.patch.dict(os.environ, env, clear=True):
        call_command("seed_demo", stdout=out)
    return out.getvalue()


def counts():
    return {
        "users": get_user_model().objects.count(),
        "trainers": Trainer.objects.count(),
        "students": Student.objects.count(),
        "courses": PracticeCourse.objects.count(),
        "lessons": Lesson.objects.count(),
        "batches": Batch.objects.count(),
        "enrolments": Batch.students.through.objects.count(),
        "assignments": Assignment.objects.count(),
    }


class SeedDemoCommandTests(TestCase):
    def test_stops_with_a_clear_error_when_demo_password_is_missing(self):
        with self.assertRaisesMessage(CommandError, "DEMO_PASSWORD is not set"):
            run_seed(password=None)
        self.assertEqual(get_user_model().objects.count(), 0)

    def test_blank_demo_password_is_rejected(self):
        with self.assertRaisesMessage(CommandError, "DEMO_PASSWORD is not set"):
            run_seed(password="   ")

    def test_creates_the_demo_users_with_roles_and_password(self):
        output = run_seed()

        User = get_user_model()
        expected = {
            "admin1": "ADMIN",
            "trainer1": "TRAINER",
            "trainer2": "TRAINER",
            **{f"student{n}": "STUDENT" for n in range(1, 6)},
        }
        self.assertEqual(User.objects.count(), len(expected))
        for username, role in expected.items():
            user = User.objects.get(username=username)
            self.assertEqual(get_role(user), role, username)
            self.assertTrue(user.check_password(TEST_PASSWORD), username)
        self.assertNotIn(TEST_PASSWORD, output)

    def test_links_trainer_and_student_records_to_their_users(self):
        run_seed()

        User = get_user_model()
        for username in ("trainer1", "trainer2"):
            self.assertIsNotNone(get_linked_trainer(User.objects.get(username=username)))
        for n in range(1, 6):
            student = get_linked_student(User.objects.get(username=f"student{n}"))
            self.assertIsNotNone(student)
            self.assertEqual(student.email, f"student{n}@example.com")

    def test_creates_courses_lessons_batches_and_assignments(self):
        run_seed()

        self.assertEqual(PracticeCourse.objects.count(), 2)
        self.assertEqual(PracticeCourse.objects.filter(is_published=True).count(), 1)
        self.assertEqual(PracticeCourse.objects.filter(is_published=False).count(), 1)
        for course in PracticeCourse.objects.all():
            self.assertEqual(course.lessons.count(), 3, course.title)

        self.assertEqual(Batch.objects.count(), 2)
        enrolled = Student.objects.filter(batches__isnull=False).distinct().count()
        self.assertEqual(enrolled, 5)

        self.assertEqual(Assignment.objects.count(), 2)
        python_assignment = Assignment.objects.get(title="Python Loops Exercise")
        web_assignment = Assignment.objects.get(title="Personal Landing Page")
        self.assertEqual(python_assignment.course.title, "Python Fundamentals")
        self.assertEqual(web_assignment.course.title, "Web Development Basics")
        self.assertEqual(
            list(python_assignment.batches.values_list("batch_code", flat=True)),
            ["DEMO-PY-01"],
        )
        self.assertEqual(
            list(web_assignment.batches.values_list("batch_code", flat=True)),
            ["DEMO-WEB-01"],
        )
        self.assertEqual(python_assignment.total_students, 3)
        self.assertEqual(web_assignment.total_students, 2)

    def test_running_twice_does_not_duplicate_anything(self):
        run_seed()
        first = counts()

        run_seed()

        self.assertEqual(counts(), first)

    def test_seed_resolves_pending_legacy_assignment_links(self):
        run_seed()
        now = timezone.now()
        assignment = Assignment.objects.create(
            title="Pending legacy assignment",
            description="Legacy demo record",
            instructions="Complete the exercise.",
            course=None,
            posting_date=now,
            due_date=now + timedelta(days=5),
            max_marks=50,
            status=Assignment.Status.CLOSED,
            legacy_course_label="Web Development",
            legacy_batch_labels=["Web Development Batch"],
            legacy_links_pending=True,
        )

        run_seed()

        assignment.refresh_from_db()
        self.assertEqual(assignment.course.title, "Web Development Basics")
        self.assertEqual(
            list(assignment.batches.values_list("batch_code", flat=True)),
            ["DEMO-WEB-01"],
        )
        self.assertFalse(assignment.legacy_links_pending)
        self.assertEqual(assignment.status, Assignment.Status.CLOSED)

    def test_rerun_updates_the_password(self):
        run_seed()
        run_seed(password="a-new-demo-pass-456")

        admin = get_user_model().objects.get(username="admin1")
        self.assertTrue(admin.check_password("a-new-demo-pass-456"))

    def test_links_an_existing_student_with_the_same_email(self):
        existing = Student.objects.create(first_name="Old", last_name="Record", email="student1@example.com")

        run_seed()

        existing.refresh_from_db()
        self.assertEqual(existing.user.username, "student1")
        self.assertEqual(Student.objects.filter(email="student1@example.com").count(), 1)

    def test_stops_if_a_student_email_belongs_to_another_user(self):
        other = get_user_model().objects.create_user(username="someone-else")
        Student.objects.create(user=other, first_name="X", last_name="Y", email="student1@example.com")

        with self.assertRaisesMessage(CommandError, "already linked to another user"):
            run_seed()
        # The whole run is rolled back.
        self.assertFalse(get_user_model().objects.filter(username="admin1").exists())

    def test_does_not_take_over_a_real_account_with_a_demo_username(self):
        real = get_user_model().objects.create_user(
            username="trainer1", email="real.person@company.com", password="their-own-password"
        )

        with self.assertRaisesMessage(CommandError, "is not a demo account"):
            run_seed()

        real.refresh_from_db()
        self.assertTrue(real.check_password("their-own-password"))
        self.assertFalse(real.groups.exists())
        self.assertFalse(get_user_model().objects.filter(username="admin1").exists())

    def test_reactivates_demo_student_and_trainer_records(self):
        run_seed()
        User = get_user_model()
        Student.objects.filter(email="student1@example.com").update(is_active=False)
        Trainer.objects.filter(user__username="trainer1").update(is_active=False)

        run_seed()

        self.assertIsNotNone(get_linked_student(User.objects.get(username="student1")))
        self.assertIsNotNone(get_linked_trainer(User.objects.get(username="trainer1")))
