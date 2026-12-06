from datetime import date, time

from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.test import TestCase

from attendance.models import (
    AttendanceRecord,
    ClassSession,
    Course,
    Enrollment,
    StudentProfile,
)


class AttendanceModelTests(TestCase):
    def setUp(self):
        user = get_user_model().objects.create_user("student", password="safe-test-password")
        self.student = StudentProfile.objects.create(user=user, student_number="S-100")
        self.course = Course.objects.create(code="PY101", name="Python")
        Enrollment.objects.create(student=self.student, course=self.course)
        self.session = ClassSession.objects.create(
            course=self.course,
            name="Python foundations",
            date=date(2026, 11, 3),
            starts_at=time(9),
            ends_at=time(10, 30),
        )

    def test_one_attendance_record_per_student_per_date(self):
        AttendanceRecord.objects.create(
            student=self.student, session=self.session, date=self.session.date,
            status=AttendanceRecord.Status.PRESENT,
        )
        duplicate = AttendanceRecord(
            student=self.student, session=self.session, date=self.session.date,
            status=AttendanceRecord.Status.ABSENT,
        )
        with self.assertRaises(ValidationError):
            duplicate.save()

    def test_record_date_must_match_session_date(self):
        record = AttendanceRecord(
            student=self.student, session=self.session, date=date(2026, 11, 4),
            status=AttendanceRecord.Status.PRESENT,
        )
        with self.assertRaises(ValidationError):
            record.save()

    def test_student_must_be_enrolled_in_session_course(self):
        another_user = get_user_model().objects.create_user("other", password="safe-test-password")
        another_student = StudentProfile.objects.create(
            user=another_user, student_number="S-101"
        )
        record = AttendanceRecord(
            student=another_student, session=self.session, date=self.session.date,
            status=AttendanceRecord.Status.PRESENT,
        )
        with self.assertRaises(ValidationError):
            record.save()
