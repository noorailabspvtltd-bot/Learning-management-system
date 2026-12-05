from io import BytesIO

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import IntegrityError, transaction
from openpyxl import load_workbook
from rest_framework import status
from rest_framework.test import APITestCase
from batches.models import Batch
from students.models import Student

from .models import Attendance, Session
from .serializers import BulkAttendanceSerializer, SessionSerializer


User = get_user_model()


class AttendanceSetupMixin:
    def create_user(self, username, role=None, **extra_fields):
        user = User.objects.create_user(
            username=username,
            password="test-password",
            **extra_fields,
        )
        if role:
            user.groups.add(Group.objects.get(name=role))
        return user

    def create_batch(self, batch_code="ATT-01"):
        return Batch.objects.create(
            name="Attendance Batch",
            batch_code=batch_code,
            start_date="2026-12-01",
            end_date="2027-01-31",
            max_students=10,
        )

    def create_student(self, username, first_name, batch, role="STUDENT"):
        user = self.create_user(username, role=role)
        student = Student.objects.create(
            first_name=first_name,
            last_name="Learner",
            email=f"{username}@example.com",
            user=user,
        )
        batch.students.add(student)
        return student


class AttendanceModelTests(AttendanceSetupMixin, APITestCase):
    def test_attendance_is_unique_per_student_and_session(self):
        batch = self.create_batch()
        student = self.create_student("model-student", "Model", batch)
        session = Session.objects.create(
            batch=batch,
            title="Django",
            session_date="2026-12-05",
        )
        Attendance.objects.create(
            session=session,
            student=student,
            status=Attendance.Status.PRESENT,
        )

        with self.assertRaises(IntegrityError), transaction.atomic():
            Attendance.objects.create(
                session=session,
                student=student,
                status=Attendance.Status.ABSENT,
            )

    def test_session_and_attendance_fields_are_persisted(self):
        batch = self.create_batch()
        student = self.create_student("fields-student", "Field", batch)
        session = Session.objects.create(
            batch=batch,
            title="Testing",
            session_date="2026-12-05",
        )
        record = Attendance.objects.create(
            session=session,
            student=student,
            status=Attendance.Status.ABSENT,
        )

        self.assertEqual(session.batch, batch)
        self.assertEqual(record.status, Attendance.Status.ABSENT)
        self.assertIsNotNone(record.marked_at)


class AttendanceSerializerTests(AttendanceSetupMixin, APITestCase):
    def test_session_serializer_accepts_existing_batch(self):
        batch = self.create_batch()
        serializer = SessionSerializer(
            data={
                "batch": batch.pk,
                "title": "Python",
                "session_date": "2026-12-05",
            }
        )

        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.validated_data["batch"], batch)

    def test_bulk_serializer_requires_exact_roster_without_duplicates(self):
        batch = self.create_batch()
        first = self.create_student("roster-a", "Roster A", batch)
        second = self.create_student("roster-b", "Roster B", batch)
        session = Session.objects.create(
            batch=batch,
            title="Python",
            session_date="2026-12-05",
        )

        valid = BulkAttendanceSerializer(
            data={
                "session": session.pk,
                "records": [
                    {"student": first.pk, "status": "PRESENT"},
                    {"student": second.pk, "status": "ABSENT"},
                ],
            }
        )
        self.assertTrue(valid.is_valid(), valid.errors)

        incomplete = BulkAttendanceSerializer(
            data={
                "session": session.pk,
                "records": [{"student": first.pk, "status": "PRESENT"}],
            }
        )
        self.assertFalse(incomplete.is_valid())

        duplicate = BulkAttendanceSerializer(
            data={
                "session": session.pk,
                "records": [
                    {"student": first.pk, "status": "PRESENT"},
                    {"student": first.pk, "status": "ABSENT"},
                ],
            }
        )
        self.assertFalse(duplicate.is_valid())

    def test_bulk_serializer_rejects_invalid_status(self):
        batch = self.create_batch()
        student = self.create_student("invalid-status", "Invalid", batch)
        session = Session.objects.create(
            batch=batch,
            title="Python",
            session_date="2026-12-05",
        )
        serializer = BulkAttendanceSerializer(
            data={
                "session": session.pk,
                "records": [{"student": student.pk, "status": "LATE"}],
            }
        )

        self.assertFalse(serializer.is_valid())
        self.assertIn("records", serializer.errors)


class AttendanceApiTests(AttendanceSetupMixin, APITestCase):
    def setUp(self):
        self.admin = self.create_user("attendance-admin", is_staff=True)
        self.trainer = self.create_user("attendance-trainer", role="TRAINER")
        self.student_one = self.create_user("attendance-student-one", role="STUDENT")
        self.student_two = self.create_user("attendance-student-two", role="STUDENT")
        self.batch = self.create_batch("API-01")
        self.first_student = Student.objects.create(
            first_name="Aditi",
            last_name="K",
            email="aditi@example.com",
            user=self.student_one,
        )
        self.second_student = Student.objects.create(
            first_name="Rahul",
            last_name="S",
            email="rahul@example.com",
            user=self.student_two,
        )
        self.batch.students.add(self.first_student, self.second_student)
        self.session = Session.objects.create(
            batch=self.batch,
            title="API Design",
            session_date="2026-12-05",
        )
        self.bulk_payload = {
            "session": self.session.pk,
            "records": [
                {"student": self.first_student.pk, "status": "PRESENT"},
                {"student": self.second_student.pk, "status": "ABSENT"},
            ],
        }

    def test_anonymous_requests_are_rejected(self):
        response = self.client.get(
            f"/api/attendance/report?batch={self.batch.pk}&month=2026-12"
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_admin_can_create_session_and_read_dashboard_and_report(self):
        self.client.force_authenticate(self.admin)
        created = self.client.post(
            "/api/sessions/",
            {
                "batch": self.batch.pk,
                "title": "Second session",
                "session_date": "2026-12-08",
            },
            format="json",
        )
        self.assertEqual(created.status_code, status.HTTP_201_CREATED)

        marked = self.client.post(
            "/api/attendance/bulk",
            self.bulk_payload,
            format="json",
        )
        self.assertEqual(marked.status_code, status.HTTP_200_OK)
        self.assertEqual(Attendance.objects.count(), 2)

        dashboard = self.client.get(
            f"/api/attendance/dashboard/?batch={self.batch.pk}&month=2026-12"
        )
        self.assertEqual(dashboard.status_code, status.HTTP_200_OK)
        self.assertEqual(
            dashboard.data,
            {
                "average_attendance": 50,
                "previous_average_attendance": 0,
                "attendance_trend": 50,
                "total_students": 2,
                "present_students": 1,
                "absent_students": 1,
            },
        )

        report = self.client.get(
            f"/api/attendance/report/?batch={self.batch.pk}&month=2026-12"
        )
        self.assertEqual(report.status_code, status.HTTP_200_OK)
        self.assertEqual(report.data["total_sessions"], 2)
        self.assertEqual(report.data["students"][0]["attendance_percentage"], 100)
        self.assertEqual(report.data["students"][1]["attendance_percentage"], 0)

    def test_admin_group_can_manage_attendance(self):
        group_admin = self.create_user("group-admin", role="ADMIN")
        self.client.force_authenticate(group_admin)

        response = self.client.post(
            "/api/sessions/",
            {
                "batch": self.batch.pk,
                "title": "Admin group session",
                "session_date": "2026-12-08",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_dashboard_reports_previous_month_trend(self):
        previous_session = Session.objects.create(
            batch=self.batch,
            title="Previous month",
            session_date="2026-11-20",
        )
        Attendance.objects.create(
            session=previous_session,
            student=self.first_student,
            status=Attendance.Status.PRESENT,
        )
        Attendance.objects.create(
            session=previous_session,
            student=self.second_student,
            status=Attendance.Status.PRESENT,
        )
        Attendance.objects.create(
            session=self.session,
            student=self.first_student,
            status=Attendance.Status.PRESENT,
        )
        Attendance.objects.create(
            session=self.session,
            student=self.second_student,
            status=Attendance.Status.ABSENT,
        )
        self.client.force_authenticate(self.admin)

        response = self.client.get(
            f"/api/attendance/dashboard/?batch={self.batch.pk}&month=2026-12"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["previous_average_attendance"], 100)
        self.assertEqual(response.data["attendance_trend"], -50)

    def test_bulk_marking_is_idempotent_and_requires_full_batch(self):
        self.client.force_authenticate(self.trainer)
        response = self.client.post(
            "/api/attendance/bulk/",
            self.bulk_payload,
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        updated_payload = {
            **self.bulk_payload,
            "records": [
                {"student": self.first_student.pk, "status": "ABSENT"},
                {"student": self.second_student.pk, "status": "ABSENT"},
            ],
        }
        updated = self.client.post(
            "/api/attendance/bulk/",
            updated_payload,
            format="json",
        )
        self.assertEqual(updated.status_code, status.HTTP_200_OK)
        self.assertEqual(Attendance.objects.count(), 2)
        self.assertEqual(
            Attendance.objects.get(student=self.first_student).status,
            Attendance.Status.ABSENT,
        )

        incomplete = self.client.post(
            "/api/attendance/bulk/",
            {
                "session": self.session.pk,
                "records": [{"student": self.first_student.pk, "status": "PRESENT"}],
            },
            format="json",
        )
        self.assertEqual(incomplete.status_code, status.HTTP_400_BAD_REQUEST)

    def test_student_can_read_only_own_attendance(self):
        Attendance.objects.create(
            session=self.session,
            student=self.first_student,
            status=Attendance.Status.PRESENT,
        )
        Attendance.objects.create(
            session=self.session,
            student=self.second_student,
            status=Attendance.Status.ABSENT,
        )
        self.client.force_authenticate(self.student_one)
        report = self.client.get(
            f"/api/attendance/report/?batch={self.batch.pk}&month=2026-12"
        )
        self.assertEqual(report.status_code, status.HTTP_200_OK)
        self.assertEqual([row["id"] for row in report.data["students"]], [self.first_student.pk])

        dashboard = self.client.get(
            f"/api/attendance/dashboard/?batch={self.batch.pk}&month=2026-12"
        )
        self.assertEqual(dashboard.data["total_students"], 1)
        self.assertEqual(dashboard.data["present_students"], 1)
        self.assertEqual(dashboard.data["absent_students"], 0)

        self.assertEqual(
            self.client.post("/api/sessions/", {}, format="json").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.post(
                "/api/attendance/bulk/",
                self.bulk_payload,
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.get(
                f"/api/attendance/export/?batch={self.batch.pk}&month=2026-12"
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_student_cannot_read_another_students_or_batches_attendance(self):
        other_batch = self.create_batch("OTHER-01")
        other_student_user = self.create_user("other-student", role="STUDENT")
        other_student = Student.objects.create(
            first_name="Other",
            last_name="Student",
            email="other@example.com",
            user=other_student_user,
        )
        other_batch.students.add(other_student)
        self.client.force_authenticate(self.student_one)

        response = self.client.get(
            f"/api/attendance/report/?batch={other_batch.pk}&month=2026-12"
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_trainer_can_create_sessions_and_export_excel(self):
        self.client.force_authenticate(self.trainer)
        created = self.client.post(
            "/api/sessions/",
            {
                "batch": self.batch.pk,
                "title": "Trainer session",
                "session_date": "2026-12-10",
            },
            format="json",
        )
        self.assertEqual(created.status_code, status.HTTP_201_CREATED)

        Attendance.objects.create(
            session=self.session,
            student=self.first_student,
            status=Attendance.Status.PRESENT,
        )
        Attendance.objects.create(
            session=self.session,
            student=self.second_student,
            status=Attendance.Status.ABSENT,
        )
        response = self.client.get(
            f"/api/attendance/export/?batch={self.batch.pk}&month=2026-12"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response["Content-Type"],
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        workbook = load_workbook(BytesIO(response.content))
        self.assertEqual(workbook.active["A2"].value, "Aditi K")

    def test_month_filter_validation_and_jwt_token_endpoint(self):
        self.client.force_authenticate(self.admin)
        invalid_month = self.client.get(
            f"/api/attendance/report/?batch={self.batch.pk}&month=December-2026"
        )
        self.assertEqual(invalid_month.status_code, status.HTTP_400_BAD_REQUEST)

        token_client = self.client_class()
        token = token_client.post(
            "/api/token/",
            {"username": self.admin.username, "password": "test-password"},
            format="json",
        )
        self.assertEqual(token.status_code, status.HTTP_200_OK)
        self.assertIn("access", token.data)

        jwt_client = self.client_class()
        jwt_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token.data['access']}")
        sessions = jwt_client.get("/api/sessions/")
        self.assertEqual(sessions.status_code, status.HTTP_200_OK)
