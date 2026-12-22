from datetime import date, timedelta
from contextlib import redirect_stdout
from io import StringIO

from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse
from django.utils import timezone
from django.test import TransactionTestCase
from rest_framework import status
from rest_framework.test import APITestCase

from batches.models import Batch
from courses.models import PracticeCourse
from students.models import Student
from .models import Assignment


class AssignmentAPITests(APITestCase):
    def setUp(self):
        self.course = PracticeCourse.objects.create(title="Python Fundamentals")
        self.other_course = PracticeCourse.objects.create(title="Web Development Basics")
        today = date.today()
        self.batch = Batch.objects.create(
            name="Python Demo Batch",
            batch_code="DEMO-PY-01",
            start_date=today,
            end_date=today + timedelta(days=90),
        )
        self.other_batch = Batch.objects.create(
            name="Other Python Batch",
            batch_code="DEMO-PY-02",
            start_date=today,
            end_date=today + timedelta(days=90),
        )
        self.mismatched_batch = Batch.objects.create(
            name="Web Demo Batch",
            batch_code="DEMO-WEB-01",
            start_date=today,
            end_date=today + timedelta(days=90),
        )
        self.students = [
            Student.objects.create(
                first_name=f"Student {number}",
                last_name="Test",
                email=f"student{number}@example.com",
            )
            for number in range(2)
        ]
        self.batch.students.add(*self.students)
        now = timezone.now()
        self.assignment = Assignment.objects.create(
            title="Existing assignment",
            description="Created for the tests",
            instructions="Complete the test assignment.",
            course=self.course,
            posting_date=now,
            due_date=now + timedelta(days=7),
            max_marks=50,
        )
        self.assignment.batches.add(self.batch, self.other_batch)
        self.list_url = reverse("assignment-list")

    def test_list_assignments(self):
        response = self.client.get(self.list_url)
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        assignment_data = response.data["results"][0]
        self.assertEqual(assignment_data["course_name"], "Python Fundamentals")
        self.assertCountEqual(
            assignment_data["batch_names"],
            ["Other Python Batch", "Python Demo Batch"],
        )
        self.assertEqual(assignment_data["total_students"], 2)

    def test_create_assignment(self):
        now = timezone.now()
        data = {
            "title": "New assignment",
            "description": "Written by a test",
            "instructions": "Submit a short response.",
            "course": self.course.pk,
            "batches": [self.batch.pk],
            "posting_date": now.isoformat(),
            "due_date": (now + timedelta(days=3)).isoformat(),
            "max_marks": 20,
        }
        response = self.client.post(self.list_url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Assignment.objects.count(), 2)
        self.assertEqual(response.data["status"], "draft")
        self.assertEqual(response.data["total_students"], 2)
        self.assertEqual(response.data["batch_names"], ["Python Demo Batch"])

    def test_create_assignment_with_multipart_batch_ids(self):
        now = timezone.now()
        response = self.client.post(
            self.list_url,
            {
                "title": "Multipart assignment",
                "description": "Multipart request",
                "instructions": "Submit a short response.",
                "course": str(self.course.pk),
                "batches": [str(self.batch.pk), str(self.other_batch.pk)],
                "posting_date": now.isoformat(),
                "due_date": (now + timedelta(days=3)).isoformat(),
                "max_marks": "20",
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            set(response.data["batches"]), {self.batch.pk, self.other_batch.pk}
        )

    def test_batch_membership_changes_update_total_students(self):
        self.assertEqual(self.assignment.total_students, 2)
        self.other_batch.students.add(self.students[0])
        self.assertEqual(self.assignment.total_students, 2)
        self.students[0].is_active = False
        self.students[0].save(update_fields=["is_active"])
        self.assertEqual(self.assignment.total_students, 1)
        self.batch.students.remove(self.students[0])
        self.assertEqual(self.assignment.total_students, 1)
        self.batch.students.clear()
        self.assertEqual(self.assignment.total_students, 0)
        self.other_batch.students.clear()
        self.assertEqual(self.assignment.total_students, 0)

    def test_assignment_can_link_a_course_and_batch_independently(self):
        now = timezone.now()
        response = self.client.post(
            self.list_url,
            {
                "title": "Assignment with an independent batch",
                "description": "Test",
                "instructions": "Test",
                "course": self.course.pk,
                "batches": [self.mismatched_batch.pk],
                "posting_date": now.isoformat(),
                "due_date": (now + timedelta(days=3)).isoformat(),
                "max_marks": 20,
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["batches"], [self.mismatched_batch.pk])

    def test_assignment_without_links_serializes_null_course_and_empty_batches(self):
        self.assignment.course = None
        self.assignment.legacy_links_pending = True
        self.assignment.save(
            update_fields=["course", "legacy_links_pending"]
        )
        self.assignment.batches.clear()

        response = self.client.get(
            reverse("assignment-detail", args=[self.assignment.pk])
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNone(response.data["course"])
        self.assertIsNone(response.data["course_name"])
        self.assertEqual(response.data["batches"], [])
        self.assertEqual(response.data["batch_names"], [])
        self.assertTrue(response.data["legacy_links_pending"])

    def test_create_rejects_cancelled_batches(self):
        self.mismatched_batch.status = Batch.Status.CANCELLED
        self.mismatched_batch.save(update_fields=["status"])
        now = timezone.now()
        response = self.client.post(
            self.list_url,
            {
                "title": "Cancelled batch assignment",
                "description": "Test",
                "instructions": "Test",
                "course": self.course.pk,
                "batches": [self.mismatched_batch.pk],
                "posting_date": now.isoformat(),
                "due_date": (now + timedelta(days=3)).isoformat(),
                "max_marks": 20,
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("batches", response.data)

    def test_update_rejects_assignments_linked_to_cancelled_batches(self):
        self.mismatched_batch.status = Batch.Status.CANCELLED
        self.mismatched_batch.save(update_fields=["status"])
        self.assignment.batches.set([self.mismatched_batch])

        response = self.client.patch(
            reverse("assignment-detail", args=[self.assignment.pk]),
            {"title": "Edited assignment"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("batches", response.data)

    def test_updating_pending_assignment_links_clears_flag(self):
        self.assignment.course = None
        self.assignment.legacy_links_pending = True
        self.assignment.save(update_fields=["course", "legacy_links_pending"])
        self.assignment.batches.clear()

        response = self.client.patch(
            reverse("assignment-detail", args=[self.assignment.pk]),
            {"course": self.course.pk, "batches": [self.batch.pk]},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(response.data["legacy_links_pending"])

    def test_student_outside_assigned_batches_cannot_submit(self):
        self.assignment.status = Assignment.Status.PUBLISHED
        self.assignment.save(update_fields=["status"])
        outsider = Student.objects.create(
            first_name="Outside",
            last_name="Student",
            email="outside@example.com",
        )
        response = self.client.post(
            f"{self.list_url}{self.assignment.pk}/submissions/",
            {
                "student": outsider.pk,
                "file": SimpleUploadedFile("answer.txt", b"answer"),
            },
            format="multipart",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(Assignment.objects.get(pk=self.assignment.pk).submissions.count(), 0)

    def test_reject_past_due_date(self):
        now = timezone.now()
        data = {
            "title": "Late",
            "description": "Past date",
            "instructions": "This assignment is overdue.",
            "course": self.course.pk,
            "batches": [self.batch.pk],
            "posting_date": (now - timedelta(days=2)).isoformat(),
            "due_date": (now - timedelta(days=1)).isoformat(),
            "max_marks": 10,
        }
        response = self.client.post(self.list_url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("due_date", response.data)

    def test_reject_zero_max_marks(self):
        now = timezone.now()
        data = {
            "title": "Zero",
            "description": "No marks",
            "instructions": "This assignment has invalid marks.",
            "course": self.course.pk,
            "batches": [self.batch.pk],
            "posting_date": now.isoformat(),
            "due_date": (now + timedelta(days=3)).isoformat(),
            "max_marks": 0,
        }
        response = self.client.post(self.list_url, data, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("max_marks", response.data)


class AssignmentLinkMigrationTests(TransactionTestCase):
    migrate_from = [
        ("assignments", "0003_alter_assignment_options_alter_assignment_max_marks_and_more"),
        ("batches", "0003_batch_students"),
        ("courses", "0004_lessonprogress"),
    ]
    migrate_to = [("assignments", "0005_flag_unlinked_assignments_pending")]

    def setUp(self):
        super().setUp()
        executor = MigrationExecutor(connection)
        executor.migrate(self.migrate_from)
        old_apps = executor.loader.project_state(self.migrate_from).apps
        OldAssignment = old_apps.get_model("assignments", "Assignment")
        OldCourse = old_apps.get_model("courses", "PracticeCourse")
        OldBatch = old_apps.get_model("batches", "Batch")
        OldCourse.objects.create(title="Python Fundamentals")
        OldCourse.objects.create(title="Data Science")
        today = date.today()
        OldBatch.objects.create(
            name="DS Morning",
            batch_code="DS-MORN",
            start_date=today,
            end_date=today + timedelta(days=90),
        )
        now = timezone.now()
        self.mapped_assignment_id = OldAssignment.objects.create(
            title="Legacy labels",
            description="Keep the existing assignment",
            instructions="Use the original labels exactly.",
            course="  DATA SCIENCE  ",
            batches=[" ds morning "],
            posting_date=now,
            due_date=now + timedelta(days=5),
            max_marks=50,
            total_students=4,
        ).pk
        self.pending_assignment_id = OldAssignment.objects.create(
            title="Pending fake batch labels",
            description="Keep the existing assignment",
            instructions="Unknown batch labels need trainer repair.",
            course="Python Fundamentals",
            batches=["Python Batch A", "Python Batch B"],
            posting_date=now,
            due_date=now + timedelta(days=5),
            max_marks=40,
            total_students=1,
        ).pk
        self.blank_assignment_id = OldAssignment.objects.create(
            title="Legacy empty labels",
            description="Keep missing labels unchanged",
            instructions="No legacy course or batch was specified.",
            course="",
            batches=[],
            posting_date=now,
            due_date=now + timedelta(days=5),
            max_marks=25,
            status="closed",
            total_students=0,
        ).pk

    def tearDown(self):
        executor = MigrationExecutor(connection)
        executor.migrate(executor.loader.graph.leaf_nodes())
        super().tearDown()

    def test_legacy_links_match_generically_and_preserve_unresolved_labels(self):
        executor = MigrationExecutor(connection)
        output = StringIO()
        with redirect_stdout(output):
            executor.migrate(self.migrate_to)
        self.assertIn("WARNING:", output.getvalue())
        self.assertIn(str(self.blank_assignment_id), output.getvalue())
        self.assertIn(str(self.pending_assignment_id), output.getvalue())
        apps = executor.loader.project_state(self.migrate_to).apps
        Assignment = apps.get_model("assignments", "Assignment")
        assignment = Assignment.objects.get(title="Legacy labels")

        self.assertEqual(assignment.course.title, "Data Science")
        self.assertEqual(
            list(assignment.batches.order_by("name").values_list("name", flat=True)),
            ["DS Morning"],
        )
        self.assertEqual(
            sum(batch.students.count() for batch in assignment.batches.all()), 0
        )
        self.assertEqual(
            assignment.legacy_batch_labels,
            [" ds morning "],
        )
        self.assertEqual(assignment.legacy_course_label, "  DATA SCIENCE  ")
        self.assertFalse(assignment.legacy_links_pending)
        self.assertNotIn(
            "total_students", [field.name for field in Assignment._meta.fields]
        )

        pending_assignment = Assignment.objects.get(pk=self.pending_assignment_id)
        self.assertEqual(pending_assignment.course.title, "Python Fundamentals")
        self.assertEqual(pending_assignment.batches.count(), 0)
        self.assertEqual(
            pending_assignment.legacy_batch_labels,
            ["Python Batch A", "Python Batch B"],
        )
        self.assertTrue(pending_assignment.legacy_links_pending)

        empty_assignment = Assignment.objects.get(title="Legacy empty labels")
        self.assertIsNone(empty_assignment.course_id)
        self.assertEqual(empty_assignment.batches.count(), 0)
        self.assertEqual(empty_assignment.status, "closed")
        self.assertTrue(empty_assignment.legacy_links_pending)
