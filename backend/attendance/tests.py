from datetime import date
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework.test import APITestCase
from rest_framework_simplejwt.tokens import RefreshToken

from accounts.models import Trainer
from batches.models import Batch
from students.models import Student
from .models import Attendance, Session


class AttendanceAPITest(APITestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="trainer",
            password="test-password",
        )
        self.user.groups.add(Group.objects.get(name="TRAINER"))
        self.trainer = Trainer.objects.create(user=self.user)
        token = str(RefreshToken.for_user(self.user).access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        self.batch = Batch.objects.create(
            name="Batch A",
            batch_code="BA-001",
            start_date=date(2026, 1, 1),
            end_date=date(2026, 12, 31),
            trainer=self.trainer,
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

    def use_token_for(self, user):
        token = str(RefreshToken.for_user(user).access_token)
        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")

    def make_student_user(self):
        user = get_user_model().objects.create_user(username="pupil", password="test-password")
        user.groups.add(Group.objects.get(name="STUDENT"))
        self.student.user = user
        self.student.save(update_fields=["user"])
        return user

    def test_admin_can_use_trainer_endpoints(self):
        admin = get_user_model().objects.create_superuser(
            username="boss", email="boss@example.com", password="test-password"
        )
        self.use_token_for(admin)
        response = self.client.get("/api/attendance/dashboard", {"month": "2026-12"})
        self.assertEqual(response.status_code, 200)

    def test_student_cannot_read_or_change_trainer_attendance(self):
        self.use_token_for(self.make_student_user())
        for url in ("/api/attendance/dashboard", "/api/attendance/report", "/api/attendance/export", "/api/sessions/"):
            with self.subTest(url=url):
                response = self.client.get(url, {"month": "2026-12"})
                self.assertEqual(response.status_code, 403)
        response = self.client.post(
            "/api/sessions/",
            {"batch": self.batch.id, "date": "2026-12-10", "topic": "Nope"},
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_staff_flag_alone_is_not_a_role(self):
        staff = get_user_model().objects.create_user(
            username="staff-only", password="test-password", is_staff=True
        )
        self.use_token_for(staff)
        response = self.client.get("/api/attendance/dashboard", {"month": "2026-12"})
        self.assertEqual(response.status_code, 403)

    def test_inactive_trainer_is_refused(self):
        self.user.trainer_profile.is_active = False
        self.user.trainer_profile.save(update_fields=["is_active"])
        response = self.client.get("/api/attendance/dashboard", {"month": "2026-12"})
        self.assertEqual(response.status_code, 403)

    def test_anonymous_gets_401(self):
        self.client.credentials()
        for url in ("/api/attendance/dashboard", "/api/sessions/", "/api/attendance/summary/"):
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 401)
