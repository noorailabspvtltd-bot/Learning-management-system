from datetime import date, time, timedelta

from django.contrib.auth import get_user_model
from rest_framework.test import APIClient, APITestCase

from attendance.models import AttendanceRecord, ClassSession, Course, Enrollment, StudentProfile


class AttendanceApiTests(APITestCase):
    def setUp(self):
        user_model = get_user_model()
        self.user = user_model.objects.create_user("student1", password="safe-test-password")
        self.other_user = user_model.objects.create_user("student2", password="safe-test-password")
        self.student = StudentProfile.objects.create(user=self.user, student_number="S-100")
        self.other_student = StudentProfile.objects.create(
            user=self.other_user, student_number="S-200"
        )
        self.course = Course.objects.create(code="PY101", name="Python")
        Enrollment.objects.create(student=self.student, course=self.course)
        Enrollment.objects.create(student=self.other_student, course=self.course)
        previous_month_last_day = date.today().replace(day=1) - timedelta(days=1)
        self.session_date = previous_month_last_day
        self.unmarked_date = previous_month_last_day - timedelta(days=1)
        self.session = ClassSession.objects.create(
            course=self.course, name="Python foundations",
            date=self.session_date, starts_at=time(9), ends_at=time(10),
        )
        self.unmarked_session = ClassSession.objects.create(
            course=self.course, name="Python practice",
            date=self.unmarked_date, starts_at=time(9), ends_at=time(10),
        )
        AttendanceRecord.objects.create(
            student=self.student, session=self.session, date=self.session.date,
            status=AttendanceRecord.Status.PRESENT,
        )
        AttendanceRecord.objects.create(
            student=self.other_student, session=self.session, date=self.session.date,
            status=AttendanceRecord.Status.ABSENT,
        )
        self.client.force_authenticate(self.user)

    def test_summary_is_scoped_to_logged_in_student(self):
        response = self.client.get("/api/attendance/summary/")
        self.assertEqual(response.status_code, 200, getattr(response, "data", None))
        self.assertEqual(response.data["total_classes"], 2)
        self.assertEqual(response.data["attendance_percentage"], 50)

    def test_records_list_never_includes_other_students(self):
        response = self.client.get("/api/attendance/records/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(response.data["results"][0]["status"], "present")

    def test_record_detail_cannot_expose_another_student(self):
        other_record_id = AttendanceRecord.objects.get(student=self.other_student).id
        response = self.client.get(f"/api/attendance/records/{other_record_id}/")
        self.assertEqual(response.status_code, 404)

    def test_session_wise_and_recent_are_student_scoped(self):
        sessions = self.client.get("/api/attendance/session-wise/?status=present")
        recent = self.client.get("/api/attendance/recent/?limit=5")
        self.assertEqual(sessions.data["count"], 1)
        self.assertEqual(sessions.data["results"][0]["course_name"], "Python")
        self.assertEqual(len(recent.data), 1)
        self.assertEqual(recent.data[0]["status"], "present")

    def test_monthly_report_and_calendar_use_requested_month(self):
        year, month = self.session_date.year, self.session_date.month
        report = self.client.get(
            f"/api/attendance/monthly-report/?year={year}&month={month}"
        )
        calendar = self.client.get(
            f"/api/attendance/calendar/?year={year}&month={month}"
        )
        self.assertEqual(report.data["present_count"], 1)
        self.assertEqual(report.data["total_classes"], 2)
        self.assertEqual(report.data["attendance_percentage"], 50)
        day = next(
            item for item in calendar.data["days"]
            if item["date"] == self.session_date.isoformat()
        )
        self.assertEqual(day["status"], "present")
        unmarked = next(
            item for item in calendar.data["days"]
            if item["date"] == self.unmarked_date.isoformat()
        )
        self.assertEqual(unmarked["status"], "unmarked")
        no_class_date = self.session_date - timedelta(days=2)
        no_class = next(
            item for item in calendar.data["days"]
            if item["date"] == no_class_date.isoformat()
        )
        self.assertEqual(no_class["status"], "no_class")

    def test_coursewise_totals_include_unmarked_scheduled_sessions(self):
        response = self.client.get("/api/attendance/coursewise/")
        self.assertEqual(response.status_code, 200)
        course = response.data["results"][0]
        self.assertEqual(course["total_classes"], 2)
        self.assertEqual(course["present_count"], 1)
        self.assertEqual(course["attendance_percentage"], 50)

    def test_upcoming_sessions_do_not_count_as_completed_attendance(self):
        tomorrow = date.today() + timedelta(days=1)
        ClassSession.objects.create(
            course=self.course, name="Future class", date=tomorrow,
            starts_at=time(9), ends_at=time(10),
        )
        response = self.client.get("/api/attendance/summary/")
        calendar = self.client.get(
            f"/api/attendance/calendar/?year={tomorrow.year}&month={tomorrow.month}"
        )
        self.assertEqual(response.data["total_classes"], 2)
        self.assertEqual(response.data["attendance_percentage"], 50)
        day = next(item for item in calendar.data["days"] if item["date"] == tomorrow.isoformat())
        self.assertEqual(day["status"], "scheduled")

    def test_month_query_validation(self):
        response = self.client.get("/api/attendance/calendar/?year=2026&month=13")
        self.assertEqual(response.status_code, 400)

    def test_export_is_downloadable_csv(self):
        response = self.client.get("/api/attendance/export/?format=csv")
        self.assertEqual(response.status_code, 200, getattr(response, "data", None))
        self.assertIn("text/csv", response["Content-Type"])
        self.assertIn("attachment;", response["Content-Disposition"])

    def test_export_supports_excel_and_pdf(self):
        excel = self.client.get("/api/attendance/export/?format=xlsx")
        pdf = self.client.get("/api/attendance/export/?format=pdf")
        self.assertEqual(excel.status_code, 200)
        self.assertIn("spreadsheetml", excel["Content-Type"])
        self.assertEqual(pdf.status_code, 200)
        self.assertEqual(pdf["Content-Type"], "application/pdf")

    def test_session_login_requires_csrf_and_authenticates(self):
        login_user = get_user_model().objects.create_user(
            "login-student", password="safe-test-password"
        )
        StudentProfile.objects.create(user=login_user, student_number="S-300")
        client = APIClient(enforce_csrf_checks=True)
        csrf = client.get("/api/attendance/auth/csrf/")
        response = client.post(
            "/api/attendance/auth/login/",
            {"username": "login-student", "password": "safe-test-password"},
            format="json",
            HTTP_X_CSRFTOKEN=csrf.data["csrfToken"],
        )
        self.assertEqual(response.status_code, 200, getattr(response, "data", None))
        profile = client.get("/api/attendance/auth/me/")
        self.assertEqual(profile.data["student_number"], "S-300")

    def test_unauthenticated_student_data_is_denied(self):
        self.client.force_authenticate(user=None)
        response = self.client.get("/api/attendance/summary/")
        self.assertIn(response.status_code, (401, 403))
