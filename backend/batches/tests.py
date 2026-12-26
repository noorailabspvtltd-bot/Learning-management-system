from django.db import IntegrityError, transaction
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from rest_framework import status
from rest_framework.test import APIClient, APITestCase

from .models import Batch
from accounts.models import Trainer
from students.models import Student
from courses.models import PracticeCourse


User = get_user_model()


class BatchPermissionTests(APITestCase):
    def setUp(self):
        self.staff = User.objects.create_user(
            username="batch-staff",
            password="test-password",
            is_staff=True,
        )
        self.regular_user = User.objects.create_user(
            username="batch-user",
            password="test-password",
        )

    def test_anonymous_user_cannot_access_batch_endpoints(self):
        self.assertEqual(self.client.get("/api/batches/").status_code, status.HTTP_403_FORBIDDEN)
        self.assertEqual(
            self.client.post("/api/batches/", {}).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_non_staff_user_cannot_read_or_mutate_batches(self):
        self.client.force_authenticate(self.regular_user)

        self.assertEqual(self.client.get("/api/batches/").status_code, status.HTTP_403_FORBIDDEN)
        batch = Batch.objects.create(
            name="Protected batch",
            batch_code="PROTECTED-01",
            start_date="2026-12-01",
            end_date="2026-12-10",
            max_students=10,
        )
        self.assertEqual(
            self.client.get(f"/api/batches/{batch.pk}/").status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.post("/api/batches/", {}).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.patch(
                f"/api/batches/{batch.pk}/",
                {"status": Batch.Status.CANCELLED},
                format="json",
            ).status_code,
            status.HTTP_403_FORBIDDEN,
        )
        self.assertEqual(
            self.client.delete(f"/api/batches/{batch.pk}/").status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_staff_user_can_read_batches(self):
        self.client.force_authenticate(self.staff)
        response = self.client.get("/api/batches/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 0)

    def test_trainer_can_read_batches_but_cannot_manage_them(self):
        trainer_group, _ = Group.objects.get_or_create(name="TRAINER")
        trainer = User.objects.create_user(
            username="batch-trainer",
            password="test-password",
        )
        trainer.groups.add(trainer_group)
        self.client.force_authenticate(trainer)

        self.assertEqual(self.client.get("/api/batches/").status_code, status.HTTP_200_OK)
        self.assertEqual(
            self.client.post("/api/batches/", {}).status_code,
            status.HTTP_403_FORBIDDEN,
        )

    def test_student_can_read_only_rostered_batches(self):
        student_group, _ = Group.objects.get_or_create(name="STUDENT")
        student_user = User.objects.create_user(
            username="batch-student",
            password="test-password",
        )
        student_user.groups.add(student_group)
        student = Student.objects.create(
            first_name="Roster",
            last_name="Student",
            email="roster-batch@example.com",
            user=student_user,
        )
        rostered = Batch.objects.create(
            name="Rostered Batch",
            batch_code="ROSTERED-01",
            start_date="2026-12-01",
            end_date="2026-12-31",
            max_students=10,
        )
        rostered.students.add(student)
        Batch.objects.create(
            name="Unrelated Batch",
            batch_code="UNRELATED-01",
            start_date="2026-12-01",
            end_date="2026-12-31",
            max_students=10,
        )
        self.client.force_authenticate(student_user)

        response = self.client.get("/api/batches/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        batch_ids = [batch["id"] for batch in response.data["results"]]
        self.assertEqual(batch_ids, [rostered.pk])


class BatchCrudAndValidationTests(APITestCase):
    def setUp(self):
        self.staff = User.objects.create_user(
            username="batch-manager",
            password="test-password",
            is_staff=True,
        )
        self.client.force_authenticate(self.staff)
        self.course = PracticeCourse.objects.create(
            title="AI Foundations",
            description="AI foundations course",
        )
        trainer_user = User.objects.create_user(
            username="batch-course-trainer",
            password="test-password",
        )
        trainer_group, _ = Group.objects.get_or_create(name="TRAINER")
        trainer_user.groups.add(trainer_group)
        self.trainer = Trainer.objects.create(user=trainer_user)
        self.payload = {
            "name": "AI Foundations",
            "batch_code": "AI-2026-01",
            "start_date": "2026-12-01",
            "end_date": "2026-12-15",
            "max_students": 20,
            "status": Batch.Status.PLANNED,
            "course": self.course.pk,
            "trainer": self.trainer.pk,
        }

    def orm_payload(self, **overrides):
        payload = {**self.payload, **overrides}
        payload["course"] = self.course
        payload["trainer"] = self.trainer
        return payload

    def test_staff_can_create_retrieve_update_transition_and_delete_batch(self):
        created = self.client.post("/api/batches/", self.payload, format="json")
        self.assertEqual(created.status_code, status.HTTP_201_CREATED)
        batch_id = created.data["id"]

        detail = self.client.get(f"/api/batches/{batch_id}/")
        self.assertEqual(detail.status_code, status.HTTP_200_OK)
        self.assertEqual(detail.data["batch_code"], self.payload["batch_code"])

        update_payload = {**self.payload, "name": "AI Foundations Updated"}
        updated = self.client.put(
            f"/api/batches/{batch_id}/",
            update_payload,
            format="json",
        )
        self.assertEqual(updated.status_code, status.HTTP_200_OK)
        self.assertEqual(updated.data["name"], "AI Foundations Updated")

        ongoing = self.client.patch(
            f"/api/batches/{batch_id}/",
            {"status": Batch.Status.ONGOING},
            format="json",
        )
        self.assertEqual(ongoing.status_code, status.HTTP_200_OK)
        ongoing_refresh = self.client.get(f"/api/batches/{batch_id}/")
        self.assertEqual(ongoing_refresh.data["status"], Batch.Status.ONGOING)

        completed = self.client.patch(
            f"/api/batches/{batch_id}/",
            {"status": Batch.Status.COMPLETED},
            format="json",
        )
        self.assertEqual(completed.status_code, status.HTTP_200_OK)
        completed_refresh = self.client.get(f"/api/batches/{batch_id}/")
        self.assertEqual(completed_refresh.data["status"], Batch.Status.COMPLETED)

        deleted = self.client.delete(f"/api/batches/{batch_id}/")
        self.assertEqual(deleted.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Batch.objects.filter(pk=batch_id).exists())

    def test_ongoing_batch_cannot_be_deleted(self):
        batch = Batch.objects.create(
            **self.orm_payload(status=Batch.Status.ONGOING),
        )

        response = self.client.delete(f"/api/batches/{batch.pk}/")

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertTrue(Batch.objects.filter(pk=batch.pk).exists())
        self.assertEqual(
            response.data["detail"],
            "Ongoing batches cannot be deleted. Cancel or complete the batch first.",
        )

    def test_invalid_batch_updates_are_rejected_without_changing_existing_values(self):
        batch = Batch.objects.create(**self.orm_payload())
        invalid_updates = (
            {"end_date": "2026-11-30"},
            {"max_students": 0},
            {"max_students": 501},
        )

        for update in invalid_updates:
            with self.subTest(update=update):
                response = self.client.patch(
                    f"/api/batches/{batch.pk}/",
                    update,
                    format="json",
                )
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

                batch.refresh_from_db()
                self.assertEqual(batch.end_date.isoformat(), self.payload["end_date"])
                self.assertEqual(batch.max_students, self.payload["max_students"])

    def test_invalid_dates_and_capacity_are_rejected(self):
        invalid_payloads = [
            {**self.payload, "end_date": "2026-11-30"},
            {**self.payload, "max_students": 0},
            {**self.payload, "max_students": -1},
            {**self.payload, "max_students": 501},
        ]

        for payload in invalid_payloads:
            with self.subTest(payload=payload):
                response = self.client.post("/api/batches/", payload, format="json")
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        self.assertEqual(Batch.objects.count(), 0)

    def test_capacity_upper_bound_is_accepted_and_has_clear_error(self):
        at_limit = self.client.post(
            "/api/batches/",
            {**self.payload, "max_students": 500},
            format="json",
        )
        self.assertEqual(at_limit.status_code, status.HTTP_201_CREATED)
        self.assertEqual(at_limit.data["max_students"], 500)

        over_limit = self.client.post(
            "/api/batches/",
            {
                **self.payload,
                "batch_code": "AI-2026-02",
                "max_students": 501,
            },
            format="json",
        )
        self.assertEqual(over_limit.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            over_limit.data["max_students"][0],
            "Capacity cannot exceed 500 students.",
        )

    def test_batch_roster_is_saved_and_cannot_exceed_capacity(self):
        first_student = Student.objects.create(
            first_name="First",
            last_name="Student",
            email="first-roster@example.com",
        )
        second_student = Student.objects.create(
            first_name="Second",
            last_name="Student",
            email="second-roster@example.com",
        )
        payload = {
            **self.payload,
            "max_students": 1,
            "students": [first_student.pk],
        }
        created = self.client.post("/api/batches/", payload, format="json")
        self.assertEqual(created.status_code, status.HTTP_201_CREATED)
        self.assertEqual(created.data["students"], [first_student.pk])

        rejected = self.client.patch(
            f"/api/batches/{created.data['id']}/",
            {"students": [first_student.pk, second_student.pk]},
            format="json",
        )
        self.assertEqual(rejected.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            list(Batch.objects.get(pk=created.data["id"]).students.values_list("id", flat=True)),
            [first_student.pk],
        )

    def test_allowed_statuses_are_saved_and_returned_in_batch_list(self):
        create_statuses = (
            Batch.Status.PLANNED,
            Batch.Status.ONGOING,
        )
        for index, batch_status in enumerate(create_statuses, start=1):
            payload = {
                **self.payload,
                "batch_code": f"AI-2026-{index:02d}",
                "status": batch_status,
            }
            with self.subTest(status=batch_status):
                response = self.client.post("/api/batches/", payload, format="json")
                self.assertEqual(response.status_code, status.HTTP_201_CREATED)
                self.assertEqual(response.data["status"], batch_status)
                self.assertEqual(
                    Batch.objects.get(pk=response.data["id"]).status,
                    batch_status,
                )

        list_response = self.client.get("/api/batches/")
        self.assertEqual(list_response.status_code, status.HTTP_200_OK)
        listed_statuses = {
            batch["batch_code"]: batch["status"]
            for batch in list_response.data["results"]
        }
        for index, batch_status in enumerate(create_statuses, start=1):
            self.assertEqual(listed_statuses[f"AI-2026-{index:02d}"], batch_status)

    def test_completed_and_cancelled_statuses_cannot_be_set_on_new_batches(self):
        for index, invalid_status in enumerate(
            (Batch.Status.COMPLETED, Batch.Status.CANCELLED),
            start=1,
        ):
            with self.subTest(status=invalid_status):
                response = self.client.post(
                    "/api/batches/",
                    {
                        **self.payload,
                        "batch_code": f"INVALID-{index}",
                        "status": invalid_status,
                    },
                    format="json",
                )
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
                self.assertEqual(
                    response.data["status"][0],
                    "New batches must have Planned or Ongoing status.",
                )

        omitted_status = {key: value for key, value in self.payload.items() if key != "status"}
        response = self.client.post(
            "/api/batches/",
            omitted_status,
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["status"], Batch.Status.PLANNED)

    def test_approved_status_transitions_persist_after_refresh(self):
        allowed_transitions = (
            (Batch.Status.PLANNED, Batch.Status.ONGOING),
            (Batch.Status.PLANNED, Batch.Status.CANCELLED),
            (Batch.Status.ONGOING, Batch.Status.COMPLETED),
            (Batch.Status.ONGOING, Batch.Status.CANCELLED),
        )
        for index, (current_status, next_status) in enumerate(allowed_transitions, start=1):
            batch = Batch.objects.create(
                **self.orm_payload(
                    batch_code=f"TRANSITION-{index:02d}",
                    status=current_status,
                ),
            )
            with self.subTest(current=current_status, next=next_status):
                response = self.client.patch(
                    f"/api/batches/{batch.pk}/",
                    {"status": next_status},
                    format="json",
                )
                self.assertEqual(response.status_code, status.HTTP_200_OK)
                self.assertEqual(response.data["status"], next_status)

                refreshed = self.client.get(f"/api/batches/{batch.pk}/")
                self.assertEqual(refreshed.status_code, status.HTTP_200_OK)
                self.assertEqual(refreshed.data["status"], next_status)

                batch.refresh_from_db()
                self.assertEqual(batch.status, next_status)

    def test_invalid_and_terminal_status_transitions_are_rejected_by_api(self):
        invalid_transitions = (
            (Batch.Status.PLANNED, Batch.Status.COMPLETED),
            (Batch.Status.ONGOING, Batch.Status.PLANNED),
            (Batch.Status.COMPLETED, Batch.Status.PLANNED),
            (Batch.Status.COMPLETED, Batch.Status.ONGOING),
            (Batch.Status.COMPLETED, Batch.Status.CANCELLED),
            (Batch.Status.CANCELLED, Batch.Status.PLANNED),
            (Batch.Status.CANCELLED, Batch.Status.ONGOING),
            (Batch.Status.CANCELLED, Batch.Status.COMPLETED),
        )
        for index, (current_status, next_status) in enumerate(invalid_transitions, start=1):
            batch = Batch.objects.create(
                **self.orm_payload(
                    batch_code=f"INVALID-TRANSITION-{index:02d}",
                    status=current_status,
                ),
            )
            with self.subTest(current=current_status, next=next_status):
                response = self.client.patch(
                    f"/api/batches/{batch.pk}/",
                    {"status": next_status},
                    format="json",
                )
                self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

                refreshed = self.client.get(f"/api/batches/{batch.pk}/")
                self.assertEqual(refreshed.data["status"], current_status)

    def test_database_constraints_reject_invalid_batch_data(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Batch.objects.create(**self.orm_payload(max_students=0))
        with self.assertRaises(IntegrityError), transaction.atomic():
            Batch.objects.create(**self.orm_payload(end_date="2026-11-30"))


class BatchSessionAuthenticationTests(APITestCase):
    def setUp(self):
        self.staff = User.objects.create_user(
            username="session-staff",
            password="test-password",
            is_staff=True,
        )
        self.course = PracticeCourse.objects.create(title="Session Test Course")
        trainer_group, _ = Group.objects.get_or_create(name="TRAINER")
        trainer_user = User.objects.create_user(
            username="session-trainer",
            password="test-password",
        )
        trainer_user.groups.add(trainer_group)
        self.trainer = Trainer.objects.create(user=trainer_user)

    def test_existing_staff_session_can_access_batch_list(self):
        self.client.force_login(self.staff)
        response = self.client.get("/api/batches/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_session_authentication_requires_csrf_for_batch_writes(self):
        csrf_client = APIClient(enforce_csrf_checks=True)
        csrf_client.get("/admin/login/")
        csrf_client.force_login(self.staff)
        payload = {
            "name": "CSRF Protected Batch",
            "batch_code": "CSRF-2026",
            "start_date": "2026-12-01",
            "end_date": "2026-12-10",
            "max_students": 10,
            "status": Batch.Status.PLANNED,
            "course": self.course.pk,
            "trainer": self.trainer.pk,
        }

        missing_token = csrf_client.post("/api/batches/", payload, format="json")
        self.assertEqual(missing_token.status_code, status.HTTP_403_FORBIDDEN)

        csrf_token = csrf_client.cookies["csrftoken"].value
        accepted = csrf_client.post(
            "/api/batches/",
            payload,
            format="json",
            HTTP_X_CSRFTOKEN=csrf_client.cookies["csrftoken"].value,
        )
        self.assertEqual(accepted.status_code, status.HTTP_201_CREATED)


class BatchRelationshipAndEnrollmentTests(APITestCase):
    def setUp(self):
        self.admin = User.objects.create_user(
            username="batch-admin",
            password="test-password",
            is_staff=True,
        )
        admin_group, _ = Group.objects.get_or_create(name="ADMIN")
        self.admin.groups.add(admin_group)
        self.client.force_authenticate(self.admin)

        self.course = PracticeCourse.objects.create(title="Django REST")
        trainer_group, _ = Group.objects.get_or_create(name="TRAINER")
        trainer_user = User.objects.create_user(
            username="assigned-trainer",
            password="test-password",
        )
        trainer_user.groups.add(trainer_group)
        self.trainer = Trainer.objects.create(user=trainer_user)

        self.batch_payload = {
            "name": "Django REST 2026",
            "batch_code": "DRF-2026",
            "start_date": "2026-12-01",
            "end_date": "2026-12-31",
            "max_students": 2,
            "status": Batch.Status.PLANNED,
            "course": self.course.pk,
            "trainer": self.trainer.pk,
        }

    def create_batch(self, **overrides):
        payload = {**self.batch_payload, **overrides}
        return self.client.post("/api/batches/", payload, format="json")

    def test_relationship_creation_and_retrieval(self):
        response = self.create_batch()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["course"], self.course.pk)
        self.assertEqual(response.data["trainer"], self.trainer.pk)
        self.assertEqual(response.data["course_name"], self.course.title)
        self.assertEqual(response.data["trainer_name"], self.trainer.name)

        batch = Batch.objects.get(pk=response.data["id"])
        self.assertEqual(batch.course, self.course)
        self.assertEqual(batch.trainer, self.trainer)

    def test_missing_course_or_trainer_is_rejected(self):
        payload = {**self.batch_payload}
        payload.pop("course")
        response = self.client.post("/api/batches/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("course", response.data)

        payload = {**self.batch_payload, "batch_code": "DRF-2026-B"}
        payload.pop("trainer")
        response = self.client.post("/api/batches/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("trainer", response.data)

    def test_invalid_course_and_trainer_ids_are_rejected(self):
        response = self.create_batch(
            batch_code="BAD-COURSE",
            course=999999,
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("course", response.data)

        response = self.create_batch(
            batch_code="BAD-TRAINER",
            trainer=999999,
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("trainer", response.data)

    def test_trainer_without_role_is_rejected(self):
        user = User.objects.create_user(
            username="no-trainer-role",
            password="test-password",
        )
        trainer = Trainer.objects.create(user=user)

        response = self.create_batch(
            batch_code="NO-TRAINER-ROLE",
            trainer=trainer.pk,
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("trainer", response.data)

    def test_inactive_trainer_profile_or_account_is_rejected(self):
        inactive_profile = Trainer.objects.create(
            user=User.objects.create_user(
                username="inactive-profile",
                password="test-password",
                is_active=True,
            ),
            is_active=False,
        )
        inactive_profile.user.groups.add(
            Group.objects.get(name="TRAINER")
        )
        response = self.create_batch(
            batch_code="INACTIVE-PROFILE",
            trainer=inactive_profile.pk,
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        inactive_user = User.objects.create_user(
            username="inactive-trainer-account",
            password="test-password",
            is_active=False,
        )
        inactive_user.groups.add(Group.objects.get(name="TRAINER"))
        inactive_account = Trainer.objects.create(user=inactive_user)
        response = self.create_batch(
            batch_code="INACTIVE-ACCOUNT",
            trainer=inactive_account.pk,
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_regular_and_anonymous_users_cannot_manage_relationships_or_rosters(self):
        regular = User.objects.create_user(
            username="regular-user",
            password="test-password",
        )
        self.client.force_authenticate(regular)
        response = self.create_batch()
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        batch = Batch.objects.create(
            name="Protected",
            batch_code="PROTECTED",
            start_date="2026-12-01",
            end_date="2026-12-31",
            max_students=2,
            course=self.course,
            trainer=self.trainer,
        )
        student = Student.objects.create(
            first_name="Unauthorized",
            last_name="Student",
            email="unauthorized@student.example",
        )
        response = self.client.post(
            f"/api/batches/{batch.pk}/enrol/",
            {"student_id": student.pk},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(None)
        response = self.client.post(
            f"/api/batches/{batch.pk}/enrol/",
            {"student_id": student.pk},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_successful_enrolment_duplicate_capacity_and_terminal_status(self):
        batch_response = self.create_batch()
        batch = Batch.objects.get(pk=batch_response.data["id"])
        first = Student.objects.create(
            first_name="First",
            last_name="Student",
            email="first-enrol@student.example",
        )
        second = Student.objects.create(
            first_name="Second",
            last_name="Student",
            email="second-enrol@student.example",
        )

        response = self.client.post(
            f"/api/batches/{batch.pk}/enrol/",
            {"student_id": first.pk},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(batch.students.filter(pk=first.pk).exists())

        response = self.client.post(
            f"/api/batches/{batch.pk}/enrol/",
            {"student_id": first.pk},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)

        response = self.client.post(
            f"/api/batches/{batch.pk}/enrol/",
            {"student_id": second.pk},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        third = Student.objects.create(
            first_name="Third",
            last_name="Student",
            email="third-enrol@student.example",
        )
        response = self.client.post(
            f"/api/batches/{batch.pk}/enrol/",
            {"student_id": third.pk},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)

        batch.status = Batch.Status.CANCELLED
        batch.save(update_fields=["status"])
        response = self.client.post(
            f"/api/batches/{batch.pk}/enrol/",
            {"student_id": third.pk},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertFalse(batch.students.filter(pk=third.pk).exists())

        batch.status = Batch.Status.COMPLETED
        batch.save(update_fields=["status"])
        third = Student.objects.create(
            first_name="Terminal",
            last_name="Student",
            email="terminal-enrol@student.example",
        )
        response = self.client.post(
            f"/api/batches/{batch.pk}/enrol/",
            {"student_id": third.pk},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)

    def test_enrolment_rejects_missing_batch_student_and_inactive_student(self):
        student = Student.objects.create(
            first_name="Missing",
            last_name="Links",
            email="missing-enrol@student.example",
        )
        response = self.client.post(
            "/api/batches/999999/enrol/",
            {"student_id": student.pk},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        batch = Batch.objects.create(
            name="Existing",
            batch_code="EXISTING-ENROL",
            start_date="2026-12-01",
            end_date="2026-12-31",
            max_students=10,
            course=self.course,
            trainer=self.trainer,
        )
        response = self.client.post(
            f"/api/batches/{batch.pk}/enrol/",
            {"student_id": 999999},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        inactive = Student.objects.create(
            first_name="Inactive",
            last_name="Student",
            email="inactive-enrol@student.example",
            is_active=False,
        )
        response = self.client.post(
            f"/api/batches/{batch.pk}/enrol/",
            {"student_id": inactive.pk},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        response = self.client.post(
            f"/api/batches/{batch.pk}/enrol/",
            {},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_successful_removal_preserves_student_and_handles_unenrolled(self):
        batch = Batch.objects.create(
            name="Removal",
            batch_code="REMOVAL-2026",
            start_date="2026-12-01",
            end_date="2026-12-31",
            max_students=10,
            course=self.course,
            trainer=self.trainer,
        )
        student = Student.objects.create(
            first_name="Remove",
            last_name="Me",
            email="remove-me@student.example",
        )
        batch.students.add(student)

        response = self.client.delete(
            f"/api/batches/{batch.pk}/students/{student.pk}/remove/"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(batch.students.filter(pk=student.pk).exists())
        self.assertTrue(Student.objects.filter(pk=student.pk).exists())

        response = self.client.delete(
            f"/api/batches/{batch.pk}/students/{student.pk}/remove/"
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_removal_rejects_invalid_batch_and_student(self):
        batch = Batch.objects.create(
            name="Invalid Removal",
            batch_code="INVALID-REMOVAL",
            start_date="2026-12-01",
            end_date="2026-12-31",
            max_students=10,
            course=self.course,
            trainer=self.trainer,
        )

        response = self.client.delete(
            f"/api/batches/{batch.pk}/students/999999/remove/"
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

        response = self.client.delete(
            "/api/batches/999999/students/999999/remove/"
        )
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_anonymous_and_regular_users_cannot_remove_students(self):
        batch = Batch.objects.create(
            name="Protected Removal",
            batch_code="PROTECTED-REMOVAL",
            start_date="2026-12-01",
            end_date="2026-12-31",
            max_students=10,
            course=self.course,
            trainer=self.trainer,
        )
        student = Student.objects.create(
            first_name="Protected",
            last_name="Student",
            email="protected-removal@student.example",
        )
        batch.students.add(student)
        regular = User.objects.create_user(
            username="regular-removal",
            password="test-password",
        )

        self.client.force_authenticate(regular)
        response = self.client.delete(
            f"/api/batches/{batch.pk}/students/{student.pk}/remove/"
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        self.client.force_authenticate(None)
        response = self.client.delete(
            f"/api/batches/{batch.pk}/students/{student.pk}/remove/"
        )
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertTrue(batch.students.filter(pk=student.pk).exists())
