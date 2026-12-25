from django.contrib.auth.models import Group
from django.urls import reverse
from django.test import TestCase
from django.contrib.auth import get_user_model

from rest_framework import status
from rest_framework.test import APITestCase

from .models import Student


class StudentModelTests(TestCase):
    def test_string_representation_uses_full_name(self):
        student = Student.objects.create(
            first_name="Aditi",
            last_name="Kumar",
            email="aditi.kumar@example.com",
        )

        self.assertEqual(str(student), "Aditi Kumar")

    def test_optional_fields_and_active_status_have_expected_defaults(self):
        student = Student.objects.create(
            first_name="Rahul",
            last_name="Sharma",
            email="rahul.sharma@example.com",
        )

        self.assertEqual(student.phone, "")
        self.assertIsNone(student.date_of_birth)
        self.assertEqual(student.gender, "")
        self.assertEqual(student.address, "")
        self.assertTrue(student.is_active)
        self.assertIsNotNone(student.enrollment_date)
        self.assertIsNotNone(student.created_at)
        self.assertIsNotNone(student.updated_at)


class StudentApiTests(APITestCase):
    list_url = reverse("student-list")

    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(
            username="student-api-test",
            password="test-password",
        )
        self.client.force_authenticate(user=self.user)

    def create_student(self, **overrides):
        data = {
            "first_name": "Aditi",
            "last_name": "Kumar",
            "email": "aditi.kumar@example.com",
            "phone": "9876543210",
            "gender": "female",
            "address": "Pune",
            "is_active": True,
        }
        data.update(overrides)
        return Student.objects.create(**data)

    def test_unauthenticated_users_cannot_access_student_api(self):
        self.client.force_authenticate(user=None)

        student = self.create_student()
        detail_url = reverse("student-detail", args=[student.pk])

        responses = [
            self.client.get(self.list_url),
            self.client.post(
                self.list_url,
                {
                    "first_name": "Test",
                    "last_name": "User",
                    "email": "test@example.com",
                },
                format="json",
            ),
            self.client.get(detail_url),
            self.client.patch(
                detail_url,
                {"first_name": "Updated"},
                format="json",
            ),
            self.client.delete(detail_url),
        ]

        for response in responses:
            self.assertEqual(
                response.status_code,
                status.HTTP_401_UNAUTHORIZED,
            )

        student.refresh_from_db()
        self.assertEqual(student.first_name, "Aditi")

    def test_list_returns_empty_paginated_results(self):
        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 0)
        self.assertEqual(response.data["results"], [])
    def test_student_can_only_see_own_profile(self):
        student_user = get_user_model().objects.create_user(
            username="linked-student",
            password="test-password",
        )
        student_group, _ = Group.objects.get_or_create(name="STUDENT")
        student_user.groups.add(student_group)

        own_student = self.create_student(
            user=student_user,
        )
        self.create_student(
            first_name="Other",
            last_name="Student",
            email="other@example.com",
        )

        self.client.force_authenticate(user=student_user)

        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 1)
        self.assertEqual(
            response.data["results"][0]["id"],
            own_student.id,
        )

    def test_student_cannot_retrieve_another_students_profile(self):
        student_user = get_user_model().objects.create_user(
            username="linked-student-detail",
            password="test-password",
        )
        student_group, _ = Group.objects.get_or_create(name="STUDENT")
        student_user.groups.add(student_group)

        own_student = self.create_student(user=student_user)
        other_student = self.create_student(
            first_name="Other",
            last_name="Student",
            email="other@example.com",
        )

        self.client.force_authenticate(user=student_user)

        own_response = self.client.get(
            reverse("student-detail", args=[own_student.pk])
        )
        other_response = self.client.get(
            reverse("student-detail", args=[other_student.pk])
        )

        self.assertEqual(own_response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            other_response.status_code,
            status.HTTP_404_NOT_FOUND,
        )
    def test_create_returns_student_and_persists_it(self):
        payload = {
            "first_name": "Aditi",
            "last_name": "Kumar",
            "email": "aditi.kumar@example.com",
            "phone": "9876543210",
            "gender": "female",
            "address": "Pune",
        }

        response = self.client.post(self.list_url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["first_name"], "Aditi")
        self.assertEqual(response.data["email"], "aditi.kumar@example.com")
        self.assertTrue(Student.objects.filter(email=payload["email"]).exists())

    def test_create_rejects_invalid_email(self):
        response = self.client.post(
            self.list_url,
            {
                "first_name": "Aditi",
                "last_name": "Kumar",
                "email": "not-an-email",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)
        self.assertEqual(Student.objects.count(), 0)

    def test_create_requires_name_and_email(self):
        response = self.client.post(
            self.list_url,
            {"first_name": "Aditi"},
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("last_name", response.data)
        self.assertIn("email", response.data)

    def test_create_rejects_duplicate_email(self):
        self.create_student()

        response = self.client.post(
            self.list_url,
            {
                "first_name": "Another",
                "last_name": "Student",
                "email": "aditi.kumar@example.com",
            },
            format="json",
        )

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("email", response.data)
        self.assertEqual(Student.objects.count(), 1)

    def test_retrieve_returns_student_and_unknown_id_is_not_found(self):
        student = self.create_student()

        response = self.client.get(reverse("student-detail", args=[student.pk]))
        missing_response = self.client.get(reverse("student-detail", args=[999999]))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["email"], student.email)
        self.assertEqual(missing_response.status_code, status.HTTP_404_NOT_FOUND)

    def test_partial_update_changes_only_submitted_fields(self):
        student = self.create_student()

        response = self.client.patch(
            reverse("student-detail", args=[student.pk]),
            {"first_name": "Aditi Noor"},
            format="json",
        )

        student.refresh_from_db()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(student.first_name, "Aditi Noor")
        self.assertEqual(student.last_name, "Kumar")
        self.assertEqual(student.email, "aditi.kumar@example.com")

    def test_delete_removes_student(self):
        student = self.create_student()

        response = self.client.delete(reverse("student-detail", args=[student.pk]))

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Student.objects.filter(pk=student.pk).exists())

    def test_search_matches_student_name_and_email(self):
        self.create_student()
        self.create_student(
            first_name="Rahul",
            last_name="Sharma",
            email="rahul.sharma@example.com",
        )

        name_response = self.client.get(self.list_url, {"search": "Rahul"})
        email_response = self.client.get(self.list_url, {"search": "aditi.kumar"})

        self.assertEqual(name_response.status_code, status.HTTP_200_OK)
        self.assertEqual(name_response.data["count"], 1)
        self.assertEqual(name_response.data["results"][0]["email"], "rahul.sharma@example.com")
        self.assertEqual(email_response.data["count"], 1)
        self.assertEqual(email_response.data["results"][0]["email"], "aditi.kumar@example.com")

    def test_list_paginates_results(self):
        for index in range(12):
            self.create_student(
                first_name=f"Student{index}",
                last_name="Test",
                email=f"student{index}@example.com",
            )

        response = self.client.get(self.list_url, {"page": 2})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 12)
        self.assertEqual(len(response.data["results"]), 2)
        self.assertIsNotNone(response.data["previous"])
        self.assertIsNone(response.data["next"])
