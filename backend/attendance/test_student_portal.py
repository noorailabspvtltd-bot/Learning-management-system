from datetime import timedelta

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils.timezone import localdate
from rest_framework.test import APIClient

from batches.models import Batch
from students.models import Student

from .models import Attendance, Session, StudentPortalProfile


class StudentAttendancePortalTests(TestCase):
    def setUp(self):
        user_model = get_user_model()
        self.user = user_model.objects.create_user(
            username="student",
            password="safe-test-password",
            email="student@example.com",
        )
        self.student = Student.objects.create(
            first_name="Sam",
            last_name="Student",
            email="student@example.com",
        )
        StudentPortalProfile.objects.create(
            user=self.user,
            student=self.student,
            student_number="S-100",
        )
        self.other_user = user_model.objects.create_user(
            username="other",
            password="safe-test-password",
            email="other@example.com",
        )
        self.other_student = Student.objects.create(
            first_name="Other",
            last_name="Student",
            email="other@example.com",
        )
        StudentPortalProfile.objects.create(
            user=self.other_user,
            student=self.other_student,
            student_number="S-200",
        )

        self.batch = Batch.objects.create(
            name="Python",
            batch_code="PY-101",
            start_date=localdate() - timedelta(days=30),
            end_date=localdate() + timedelta(days=30),
        )
        self.batch.students.add(self.student)
        self.session = Session.objects.create(
            batch=self.batch,
            date=localdate() - timedelta(days=2),
            topic="Foundations",
        )
        self.unmarked_session = Session.objects.create(
            batch=self.batch,
            date=localdate() - timedelta(days=1),
            topic="Practice",
        )
        self.future_session = Session.objects.create(
            batch=self.batch,
            date=localdate() + timedelta(days=1),
            topic="Upcoming",
        )
        Attendance.objects.create(
            session=self.session,
            student=self.student,
            status=Attendance.Status.PRESENT,
        )

        other_batch = Batch.objects.create(
            name="Other batch",
            batch_code="OT-101",
            start_date=localdate() - timedelta(days=30),
            end_date=localdate() + timedelta(days=30),
        )
        other_batch.students.add(self.other_student)
        other_session = Session.objects.create(
            batch=other_batch,
            date=localdate() - timedelta(days=2),
            topic="Private session",
        )
        Attendance.objects.create(
            session=other_session,
            student=self.other_student,
            status=Attendance.Status.ABSENT,
        )

        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def test_summary_and_batch_totals_use_the_linked_student(self):
        summary = self.client.get("/api/attendance/summary/")
        batches = self.client.get("/api/attendance/coursewise/")

        self.assertEqual(summary.status_code, 200)
        self.assertEqual(summary.data["total_classes"], 2)
        self.assertEqual(summary.data["classes_attended"], 1)
        self.assertEqual(summary.data["attendance_percentage"], 50)
        self.assertEqual(batches.data["count"], 1)
        self.assertEqual(batches.data["results"][0]["code"], "PY-101")
        self.assertEqual(batches.data["results"][0]["total_classes"], 2)

    def test_student_record_endpoints_do_not_leak_other_students(self):
        records = self.client.get("/api/attendance/records/")
        recent = self.client.get("/api/attendance/recent/")
        other_record_id = Attendance.objects.get(student=self.other_student).id
        other_record = self.client.get(
            f"/api/attendance/records/{other_record_id}/"
        )

        self.assertEqual(records.data["count"], 1)
        self.assertEqual(records.data["results"][0]["course_name"], "Python")
        self.assertEqual(len(recent.data), 1)
        self.assertEqual(other_record.status_code, 404)

    def test_calendar_and_monthly_report_include_unmarked_sessions(self):
        year, month = self.session.date.year, self.session.date.month
        calendar = self.client.get(
            "/api/attendance/calendar/",
            {"year": year, "month": month},
        )
        report = self.client.get(
            "/api/attendance/monthly-report/",
            {"year": year, "month": month},
        )

        self.assertEqual(report.data["total_classes"], 2)
        self.assertEqual(report.data["attendance_percentage"], 50)
        day_statuses = {item["date"]: item["status"] for item in calendar.data["days"]}
        self.assertEqual(day_statuses[self.session.date.isoformat()], "present")
        self.assertEqual(
            day_statuses[self.unmarked_session.date.isoformat()],
            "unmarked",
        )
        future_calendar = self.client.get(
            "/api/attendance/calendar/",
            {
                "year": self.future_session.date.year,
                "month": self.future_session.date.month,
            },
        )
        future_statuses = {
            item["date"]: item["status"] for item in future_calendar.data["days"]
        }
        self.assertEqual(
            future_statuses[self.future_session.date.isoformat()],
            "scheduled",
        )

    def test_student_login_requires_an_associated_active_profile(self):
        client = APIClient(enforce_csrf_checks=True)
        csrf = client.get("/api/attendance/auth/csrf/")
        response = client.post(
            "/api/attendance/auth/login/",
            {"username": "student", "password": "safe-test-password"},
            format="json",
            HTTP_X_CSRFTOKEN=csrf.data["csrfToken"],
        )
        profile = client.get("/api/attendance/auth/me/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(profile.data["student_number"], "S-100")

    def test_filters_reject_invalid_month_and_status(self):
        invalid_month = self.client.get(
            "/api/attendance/calendar/",
            {"year": localdate().year, "month": 13},
        )
        invalid_status = self.client.get(
            "/api/attendance/session-wise/",
            {"status": "unknown"},
        )

        self.assertEqual(invalid_month.status_code, 400)
        self.assertEqual(invalid_status.status_code, 400)

    def test_export_is_downloadable(self):
        csv_export = self.client.get("/api/attendance/export/?format=csv")
        excel_export = self.client.get("/api/attendance/export/?format=xlsx")
        pdf_export = self.client.get("/api/attendance/export/?format=pdf")

        self.assertEqual(csv_export.status_code, 200, csv_export.content)
        self.assertIn("text/csv", csv_export["Content-Type"])
        self.assertIn("attachment;", csv_export["Content-Disposition"])
        self.assertEqual(excel_export.status_code, 200)
        self.assertIn("spreadsheetml", excel_export["Content-Type"])
        self.assertEqual(pdf_export.status_code, 200)
        self.assertEqual(pdf_export["Content-Type"], "application/pdf")
