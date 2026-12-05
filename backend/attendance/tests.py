from io import BytesIO

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import IntegrityError, transaction
from openpyxl import load_workbook
from rest_framework import status
from rest_framework.test import APITestCase

from students.models import Student

from .models import AttendanceRecord


User = get_user_model()


class AttendanceTestMixin:
    def setUp(self):
        self.admin = User.objects.create_user(
            username="attendance-admin",
            password="test-password",
            is_staff=True,
        )
        self.student_user = User.objects.create_user(
            username="attendance-student",
            password="test-password",
        )
        student_group, _ = Group.objects.get_or_create(name="STUDENT")
        self.student_user.groups.add(student_group)
        self.first = Student.objects.create(
            first_name="Aditi",
            last_name="K",
            email="aditi@example.com",
            user=self.student_user,
        )
        self.second = Student.objects.create(
            first_name="Rahul",
            last_name="S",
            email="rahul@example.com",
        )


class AttendanceRecordModelTests(AttendanceTestMixin, APITestCase):
    def test_record_is_unique_per_student_and_date(self):
        AttendanceRecord.objects.create(
            student=self.first,
            date="2026-12-05",
            status=AttendanceRecord.Status.PRESENT,
            marked_by=self.admin,
        )
        with self.assertRaises(IntegrityError), transaction.atomic():
            AttendanceRecord.objects.create(
                student=self.first,
                date="2026-12-05",
                status=AttendanceRecord.Status.ABSENT,
                marked_by=self.admin,
            )


class AttendanceRecordApiTests(AttendanceTestMixin, APITestCase):
    def test_staff_can_create_list_update_and_filter_attendance(self):
        self.client.force_authenticate(self.admin)
        created = self.client.post(
            "/api/attendance/",
            {
                "student": self.first.pk,
                "date": "2026-12-05",
                "status": "PRESENT",
                "remarks": "On time",
            },
            format="json",
        )
        self.assertEqual(created.status_code, status.HTTP_201_CREATED)
        record_id = created.data["id"]

        listed = self.client.get("/api/attendance/?month=2026-12&student=" + str(self.first.pk))
        self.assertEqual(listed.status_code, status.HTTP_200_OK)
        self.assertEqual(listed.data["count"], 1)

        updated = self.client.patch(
            f"/api/attendance/{record_id}/",
            {"status": "ABSENT", "remarks": "Sick"},
            format="json",
        )
        self.assertEqual(updated.status_code, status.HTTP_200_OK)
        self.assertEqual(updated.data["status"], "ABSENT")

    def test_student_can_only_read_own_attendance(self):
        AttendanceRecord.objects.create(
            student=self.first,
            date="2026-12-05",
            status=AttendanceRecord.Status.PRESENT,
            marked_by=self.admin,
        )
        AttendanceRecord.objects.create(
            student=self.second,
            date="2026-12-05",
            status=AttendanceRecord.Status.ABSENT,
            marked_by=self.admin,
        )
        self.client.force_authenticate(self.student_user)

        listed = self.client.get("/api/attendance/")
        self.assertEqual(listed.status_code, status.HTTP_200_OK)
        self.assertEqual(listed.data["count"], 1)
        denied = self.client.post(
            "/api/attendance/",
            {
                "student": self.second.pk,
                "date": "2026-12-05",
                "status": "PRESENT",
            },
            format="json",
        )
        self.assertEqual(denied.status_code, status.HTTP_403_FORBIDDEN)

    def test_bulk_create_update_is_atomic_and_idempotent(self):
        self.client.force_authenticate(self.admin)
        payload = {
            "date": "2026-12-05",
            "records": [
                {"student": self.first.pk, "status": "PRESENT", "remarks": ""},
                {"student": self.second.pk, "status": "ABSENT", "remarks": "Sick"},
            ],
        }
        created = self.client.post("/api/attendance/bulk/", payload, format="json")
        self.assertEqual(created.status_code, status.HTTP_200_OK)
        self.assertEqual(AttendanceRecord.objects.count(), 2)

        payload["records"][0]["status"] = "ABSENT"
        updated = self.client.post("/api/attendance/bulk/", payload, format="json")
        self.assertEqual(updated.status_code, status.HTTP_200_OK)
        self.assertEqual(AttendanceRecord.objects.count(), 2)
        self.assertEqual(
            AttendanceRecord.objects.get(student=self.first).status,
            AttendanceRecord.Status.ABSENT,
        )

    def test_bulk_rejects_duplicate_students(self):
        self.client.force_authenticate(self.admin)
        response = self.client.post(
            "/api/attendance/bulk/",
            {
                "date": "2026-12-05",
                "records": [
                    {"student": self.first.pk, "status": "PRESENT"},
                    {"student": self.first.pk, "status": "ABSENT"},
                ],
            },
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_monthly_summary_and_history(self):
        AttendanceRecord.objects.create(
            student=self.first,
            date="2026-12-05",
            status=AttendanceRecord.Status.PRESENT,
            marked_by=self.admin,
        )
        AttendanceRecord.objects.create(
            student=self.second,
            date="2026-12-05",
            status=AttendanceRecord.Status.ABSENT,
            marked_by=self.admin,
            remarks="Sick",
        )
        self.client.force_authenticate(self.admin)

        summary = self.client.get("/api/attendance/summary/?month=12&year=2026")
        self.assertEqual(summary.status_code, status.HTTP_200_OK)
        self.assertEqual(summary.data["average_attendance"], 50)
        self.assertEqual(summary.data["total_students"], 2)
        self.assertEqual(summary.data["present_students"], 1)
        self.assertEqual(summary.data["absent_students"], 1)
        self.assertEqual(len(summary.data["students"]), 2)

        history = self.client.get("/api/attendance/history/?month=12&year=2026&search=Aditi")
        self.assertEqual(history.status_code, status.HTTP_200_OK)
        self.assertEqual(history.data["count"], 1)
        self.assertEqual(history.data["results"][0]["student_name"], "Aditi K")

    def test_export_generates_excel(self):
        AttendanceRecord.objects.create(
            student=self.first,
            date="2026-12-05",
            status=AttendanceRecord.Status.PRESENT,
            marked_by=self.admin,
        )
        self.client.force_authenticate(self.admin)
        response = self.client.get("/api/attendance/export/?month=12&year=2026")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response["Content-Type"],
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        workbook = load_workbook(BytesIO(response.content))
        self.assertEqual(workbook.active["A2"].value, "Aditi K")

    def test_anonymous_requests_are_rejected(self):
        response = self.client.get("/api/attendance/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
