"""A trainer only sees and manages attendance for their own batches. Admins see everything."""

import os
from io import BytesIO, StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from openpyxl import load_workbook
from rest_framework.test import APIRequestFactory, APITestCase, force_authenticate

from accounts.models import Trainer
from batches.models import Batch
from students.models import Student

from .models import Attendance, Session
from .services import batches_for
from .views import AttendanceViewSet

MONTH = "2026-12"


class TrainerScopeTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        # trainer1 -> Python Demo Batch (student1-3), trainer2 -> Web Demo Batch (student4-5).
        with patch.dict(os.environ, {"DEMO_PASSWORD": "scope-test-pass"}):
            call_command("seed_demo", stdout=StringIO())
        cls.python = Batch.objects.get(batch_code="DEMO-PY-01")
        cls.web = Batch.objects.get(batch_code="DEMO-WEB-01")
        cls.python_student = Student.objects.get(user__username="student1")
        cls.web_student = Student.objects.get(user__username="student4")
        cls.python_session = Session.objects.create(batch=cls.python, date="2026-12-07", topic="Loops")
        cls.web_session = Session.objects.create(batch=cls.web, date="2026-12-08", topic="HTML")
        Attendance.objects.create(session=cls.python_session, student=cls.python_student, status="PRESENT")
        Attendance.objects.create(session=cls.web_session, student=cls.web_student, status="ABSENT")

    def login(self, username):
        self.client.force_authenticate(get_user_model().objects.get(username=username))

    def login_trainer_without_batches(self):
        user = get_user_model().objects.create_user(username="new-trainer", password="test-password")
        user.groups.add(Group.objects.get(name="TRAINER"))
        Trainer.objects.create(user=user)
        self.client.force_authenticate(user)
        return user

    def ids(self, url, **params):
        response = self.client.get(url, params)
        self.assertEqual(response.status_code, 200)
        return [row["id"] for row in response.data["results"]]

    def report_names(self, **params):
        response = self.client.get("/api/attendance/report", {"month": MONTH, **params})
        self.assertEqual(response.status_code, 200)
        return [row["name"] for row in response.data]

    def exported_names(self, **params):
        response = self.client.get("/api/attendance/export", {"month": MONTH, **params})
        self.assertEqual(response.status_code, 200)
        rows = load_workbook(BytesIO(response.content)).active.iter_rows(min_row=2, values_only=True)
        return [row[1] for row in rows]

    def bulk(self, **data):
        return self.client.post("/api/attendance/bulk", data, format="json")

    # Reading

    def test_each_trainer_sees_only_their_own_batch(self):
        cases = [
            ("trainer1", self.python, self.python_session, self.web_session, "Aditi Kumar", (1, 0)),
            ("trainer2", self.web, self.web_session, self.python_session, "Vikram Iyer", (0, 1)),
        ]
        for username, batch, own, other, student, (present, absent) in cases:
            with self.subTest(username=username):
                self.login(username)
                self.assertEqual(self.ids("/api/batches/"), [batch.id])
                self.assertEqual(self.ids("/api/sessions/"), [own.id])
                self.assertEqual(self.client.get(f"/api/sessions/{own.id}/").status_code, 200)
                self.assertEqual(self.client.get(f"/api/sessions/{other.id}/").status_code, 404)
                self.assertEqual(self.report_names(), [student])
                self.assertEqual(self.exported_names(), [student])
                dashboard = self.client.get("/api/attendance/dashboard", {"month": MONTH}).data
                self.assertEqual(dashboard["total_students"], 1)
                self.assertEqual(dashboard["present_students"], present)
                self.assertEqual(dashboard["absent_students"], absent)

    def test_admin_sees_both_batches(self):
        self.login("admin1")
        self.assertCountEqual(self.ids("/api/batches/"), [self.python.id, self.web.id])
        self.assertCountEqual(self.ids("/api/sessions/"), [self.python_session.id, self.web_session.id])
        self.assertEqual(self.report_names(), ["Aditi Kumar", "Vikram Iyer"])
        self.assertEqual(self.exported_names(), ["Aditi Kumar", "Vikram Iyer"])
        self.assertIn("Vikram Iyer", self.report_names(batch=self.web.id))

    def test_asking_for_another_trainers_batch_is_403(self):
        self.login("trainer1")
        for url in ("dashboard", "report", "export"):
            with self.subTest(url=url):
                params = {"month": MONTH, "batch": self.web.id}
                self.assertEqual(self.client.get(f"/api/attendance/{url}", params).status_code, 403)
                params["batch"] = self.python.id
                self.assertEqual(self.client.get(f"/api/attendance/{url}", params).status_code, 200)
        self.assertEqual(self.ids("/api/sessions/", batch=self.web.id), [])

    def test_trainer_without_batches_gets_empty_results(self):
        self.login_trainer_without_batches()
        self.assertEqual(self.ids("/api/batches/"), [])
        self.assertEqual(self.ids("/api/sessions/"), [])
        self.assertEqual(self.report_names(), [])
        self.assertEqual(self.exported_names(), [])
        dashboard = self.client.get("/api/attendance/dashboard", {"month": MONTH})
        self.assertEqual(dashboard.status_code, 200)
        self.assertEqual(dashboard.data["total_students"], 0)

    def test_batches_without_a_trainer_are_not_shown_to_trainers(self):
        Batch.objects.filter(pk=self.web.pk).update(trainer=None)
        user = self.login_trainer_without_batches()
        self.assertEqual(self.ids("/api/batches/"), [])
        user.trainer_profile.is_active = False
        user.trainer_profile.save()
        self.assertEqual(self.ids("/api/batches/"), [])
        self.assertFalse(batches_for(user).exists())

    def test_helper_gives_students_nothing(self):
        student = get_user_model().objects.get(username="student1")
        self.assertFalse(batches_for(student).exists())

    def test_attendance_records_are_scoped(self):
        # AttendanceViewSet has no URL yet, so call it directly.
        def call(username, method, action, data=None):
            request = getattr(APIRequestFactory(), method)("/", data, format="json")
            force_authenticate(request, get_user_model().objects.get(username=username))
            return AttendanceViewSet.as_view({method: action})(request)

        for username, students in (
            ("trainer1", ["Aditi Kumar"]),
            ("trainer2", ["Vikram Iyer"]),
            ("admin1", ["Aditi Kumar", "Vikram Iyer"]),
        ):
            with self.subTest(username=username):
                rows = call(username, "get", "list").data["results"]
                self.assertCountEqual([row["student_name"] for row in rows], students)

        other = {"session": self.web_session.id, "student": self.python_student.id, "status": "PRESENT"}
        self.assertEqual(call("trainer1", "post", "create", other).status_code, 403)
        records = [{"student_id": self.web_student.id, "status": "PRESENT"}]
        bulk = {"session_id": self.web_session.id, "records": records}
        self.assertEqual(call("trainer1", "post", "bulk", bulk).status_code, 403)

    # Percentages

    def report_row(self, student, **params):
        rows = self.client.get("/api/attendance/report", {"month": MONTH, **params}).data
        row = next(row for row in rows if row["id"] == student.id)
        return row["classes"], row["present"], row["percentage"], row["trend"]

    def test_classes_of_other_batches_do_not_lower_the_percentage(self):
        Batch.objects.filter(pk=self.web.pk).update(trainer=self.python.trainer)
        for username in ("trainer1", "admin1"):
            with self.subTest(username=username):
                self.login(username)
                # Same numbers with "All Batches" as with the student's own batch.
                self.assertEqual(self.report_row(self.python_student), (1, 1, 100, None))
                self.assertEqual(self.report_row(self.python_student, batch=self.python.id), (1, 1, 100, None))
                self.assertEqual(self.report_row(self.web_student), (1, 0, 0, None))
                dashboard = self.client.get("/api/attendance/dashboard", {"month": MONTH}).data
                self.assertEqual(dashboard["average_attendance"], 50)

    def test_a_student_in_two_batches_is_counted_in_both(self):
        self.web.students.add(self.python_student)
        self.login("admin1")
        self.assertEqual(self.report_row(self.python_student), (2, 1, 50, None))
        self.assertEqual(self.report_row(self.python_student, batch=self.python.id), (1, 1, 100, None))

    def test_a_student_who_left_the_batch_keeps_their_percentage(self):
        self.python.students.remove(self.python_student)
        self.login("trainer1")
        self.assertEqual(self.report_row(self.python_student), (1, 1, 100, None))

    def test_trend_uses_only_the_students_own_batches(self):
        november = Session.objects.create(batch=self.python, date="2026-11-10", topic="Intro")
        Session.objects.create(batch=self.web, date="2026-11-11", topic="Intro")
        Attendance.objects.create(session=november, student=self.python_student, status="PRESENT")
        self.login("admin1")
        self.assertEqual(self.report_row(self.python_student), (1, 1, 100, 0))

    # Sessions

    def test_trainer_creates_sessions_only_for_their_own_batch(self):
        self.login("trainer1")
        data = {"date": "2026-12-15", "topic": "New"}
        own = self.client.post("/api/sessions/", {**data, "batch": self.python.id}, format="json")
        other = self.client.post("/api/sessions/", {**data, "batch": self.web.id}, format="json")
        self.assertEqual(own.status_code, 201)
        self.assertEqual(other.status_code, 403)
        self.assertEqual(self.web.sessions.count(), 1)

    def test_trainer_cannot_change_or_take_over_other_sessions(self):
        self.login("trainer1")
        other = f"/api/sessions/{self.web_session.id}/"
        self.assertEqual(self.client.patch(other, {"topic": "X"}, format="json").status_code, 404)
        self.assertEqual(self.client.delete(other).status_code, 404)
        move = self.client.patch(
            f"/api/sessions/{self.python_session.id}/", {"batch": self.web.id}, format="json"
        )
        self.assertEqual(move.status_code, 403)
        self.python_session.refresh_from_db()
        self.assertEqual(self.python_session.batch_id, self.python.id)

    # Bulk marking

    def test_trainer_marks_their_own_batch(self):
        self.login("trainer1")
        records = [{"student_id": self.python_student.id, "status": "LATE"}]
        self.assertEqual(self.bulk(session_id=self.python_session.id, records=records).status_code, 200)
        self.assertEqual(self.python_session.attendance.get().status, "LATE")
        created = self.bulk(batch_id=self.python.id, date="2026-12-16", records=records)
        self.assertEqual(created.status_code, 200)
        self.assertEqual(self.python.sessions.count(), 2)

    def test_bulk_marking_another_trainers_batch_is_403(self):
        self.login("trainer1")
        records = [{"student_id": self.web_student.id, "status": "PRESENT"}]
        self.assertEqual(self.bulk(session_id=self.web_session.id, records=records).status_code, 403)
        self.assertEqual(self.bulk(batch_id=self.web.id, date="2026-12-16", records=records).status_code, 403)
        self.assertEqual(self.web_session.attendance.get().status, "ABSENT")
        self.assertEqual(self.web.sessions.count(), 1)

    def test_bulk_marking_a_student_outside_the_batch_is_400_and_saves_nothing(self):
        records = [
            {"student_id": self.python_student.id, "status": "ABSENT"},
            {"student_id": self.web_student.id, "status": "PRESENT"},
        ]
        for username in ("trainer1", "admin1"):
            with self.subTest(username=username):
                self.login(username)
                response = self.bulk(session_id=self.python_session.id, records=records)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(self.python_session.attendance.get().status, "PRESENT")
                response = self.bulk(batch_id=self.python.id, date="2026-12-17", records=records)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(self.python.sessions.count(), 1)

    def test_bulk_marking_a_missing_session_or_batch_is_404(self):
        self.login("admin1")
        records = [{"student_id": self.python_student.id, "status": "PRESENT"}]
        self.assertEqual(self.bulk(session_id=999999, records=records).status_code, 404)
        self.assertEqual(self.bulk(batch_id=999999, date="2026-12-16", records=records).status_code, 404)

    def test_bulk_marking_refuses_invalid_input(self):
        self.login("trainer1")
        session, batch = self.python_session.id, self.python.id
        good = [{"student_id": self.python_student.id, "status": "ABSENT"}]
        cases = {
            "list body": [1, 2],
            "no session or batch": {"records": good},
            "no records": {"session_id": session, "records": []},
            "text session": {"session_id": "abc", "records": good},
            "invalid date": {"batch_id": batch, "date": "nope", "records": good},
            "long topic": {"batch_id": batch, "date": "2026-12-20", "topic": "x" * 201, "records": good},
            "record is not an object": {"session_id": session, "records": ["x"]},
            "unknown status": {"session_id": session, "records": [{**good[0], "status": "SICK"}]},
            "missing student": {"session_id": session, "records": [{"status": "PRESENT"}]},
        }
        for name, data in cases.items():
            with self.subTest(name=name):
                response = self.client.post("/api/attendance/bulk", data, format="json")
                self.assertEqual(response.status_code, 400)
        self.assertEqual(self.python_session.attendance.get().status, "PRESENT")
        self.assertEqual(self.python.sessions.count(), 1)

    def test_bulk_marking_with_two_sessions_on_one_day_uses_the_topic(self):
        second = Session.objects.create(batch=self.python, date=self.python_session.date, topic="Functions")
        self.login("trainer1")
        data = {
            "batch_id": self.python.id,
            "date": self.python_session.date,
            "records": [{"student_id": self.python_student.id, "status": "LATE"}],
        }
        self.assertEqual(self.bulk(**data).status_code, 400)
        self.assertEqual(self.bulk(**data, topic="Functions").status_code, 200)
        self.assertEqual(second.attendance.get().status, "LATE")
        self.assertEqual(self.python_session.attendance.get().status, "PRESENT")

    def test_invalid_filters_are_400(self):
        self.login("trainer1")
        for url in ("/api/attendance/dashboard", "/api/attendance/report", "/api/attendance/export", "/api/sessions/"):
            for params in ({"month": "nope"}, {"month": "2026-13"}, {"month": "2026"}, {"batch": "abc"}):
                with self.subTest(url=url, params=params):
                    self.assertEqual(self.client.get(url, params).status_code, 400)
