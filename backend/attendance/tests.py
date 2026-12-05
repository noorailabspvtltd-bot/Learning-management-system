from datetime import date
from django.contrib.auth import get_user_model
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from batches.models import Batch
from students.models import Student
from .models import Attendance, Session


class AttendanceAPITest(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="trainer",
            password="test-password",
            is_staff=True,
        )
        token = str(RefreshToken.for_user(self.user).access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        self.batch = Batch.objects.create(
            name="Batch A",
            batch_code="BA-001",
            start_date=date(2026, 1, 1),
            end_date=date(2026, 12, 31),
        )
        self.student = Student.objects.create(
            first_name="Aditi",
            last_name="K",
            email="aditi@example.com",
        )
        self.batch.students.add(self.student)
        self.session = Session.objects.create(
            batch=self.batch,
            date=date(2026, 12, 5),
            topic="Django",
            created_by=self.user,
        )
        Attendance.objects.create(
            session=self.session,
            student=self.student,
            status=Attendance.Status.PRESENT,
        )

    def test_dashboard_and_report(self):
        dashboard = self.client.get("/api/attendance/dashboard", {"month": "2026-12", "batch": self.batch.id})
        report = self.client.get("/api/attendance/report", {"month": "2026-12", "batch": self.batch.id})
        self.assertEqual(dashboard.status_code, 200)
        self.assertEqual(dashboard.data["average_attendance"], 100)
        self.assertEqual(dashboard.data["total_students"], 1)
        self.assertEqual(report.status_code, 200)
        self.assertEqual(report.data[0]["percentage"], 100)

    def test_bulk_attendance_and_export(self):
        response = self.client.post(
            "/api/attendance/bulk",
            {
                "session_id": self.session.id,
                "records": [{"student_id": self.student.id, "status": "ABSENT"}],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            Attendance.objects.get(session=self.session, student=self.student).status,
            Attendance.Status.ABSENT,
        )
        export = self.client.get("/api/attendance/export", {"month": "2026-12", "batch": self.batch.id})
        self.assertEqual(export.status_code, 200)
        self.assertTrue(export["Content-Type"].startswith("application/vnd.openxmlformats"))

    def test_role_permissions_reject_non_staff_bulk(self):
        student_user = get_user_model().objects.create_user(
            username="student",
            password="test-password",
        )
        token = str(RefreshToken.for_user(student_user).access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        response = self.client.post(
            "/api/attendance/bulk",
            {
                "session_id": self.session.id,
                "records": [{"student_id": self.student.id, "status": "PRESENT"}],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 403)
