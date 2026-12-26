from datetime import date

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from rest_framework.test import APIClient

from accounts.models import Trainer
from batches.models import Batch
from students.models import Student
from .models import PracticeCourse, Lesson, LessonProgress


PASSWORD = "safe-test-password"


class CourseAPIPermissionTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        User = get_user_model()

        self.admin = User.objects.create_superuser(
            username="course-admin",
            email="admin@example.com",
            password=PASSWORD,
        )

        self.trainer_user = User.objects.create_user(
            username="course-trainer",
            password=PASSWORD,
        )
        self.trainer_user.groups.add(Group.objects.get(name="TRAINER"))
        Trainer.objects.create(user=self.trainer_user)

        self.student_user = User.objects.create_user(
            username="course-student",
            password=PASSWORD,
        )
        self.student_user.groups.add(Group.objects.get(name="STUDENT"))
        self.student = Student.objects.create(
            first_name="Test",
            last_name="Student",
            email="course-student@example.com",
            user=self.student_user,
        )

        self.other_user = User.objects.create_user(
            username="other-student",
            password=PASSWORD,
        )
        self.other_user.groups.add(Group.objects.get(name="STUDENT"))
        self.other_student = Student.objects.create(
            first_name="Other",
            last_name="Student",
            email="other-student@example.com",
            user=self.other_user,
        )

        self.published_course = PracticeCourse.objects.create(
            title="Published course",
            is_published=True,
        )
        self.unpublished_course = PracticeCourse.objects.create(
            title="Unpublished course",
            is_published=False,
        )

        # A published course that the student's batch does not teach.
        self.other_course = PracticeCourse.objects.create(
            title="Other batch course",
            is_published=True,
        )
        self.other_course_lesson = Lesson.objects.create(
            course=self.other_course,
            title="Other batch lesson",
        )

        batch = Batch.objects.create(
            name="Course batch",
            batch_code="COURSE-01",
            start_date=date(2027, 1, 1),
            end_date=date(2027, 3, 1),
            course=self.published_course,
        )
        batch.students.add(self.student)

        self.published_lesson = Lesson.objects.create(
            course=self.published_course,
            title="Published lesson",
        )
        self.unpublished_lesson = Lesson.objects.create(
            course=self.unpublished_course,
            title="Unpublished lesson",
        )

        self.my_progress = LessonProgress.objects.create(
            student=self.student,
            lesson=self.published_lesson,
        )
        self.other_progress = LessonProgress.objects.create(
            student=self.other_student,
            lesson=self.published_lesson,
        )

    def authenticate(self, user):
        self.client.force_authenticate(user=user)

    def test_anonymous_users_cannot_access_course_apis(self):
        for url in (
            "/api/courses/",
            "/api/lessons/",
            "/api/progress/",
        ):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 401)

    def test_admin_can_create_course(self):
        self.authenticate(self.admin)

        response = self.client.post(
            "/api/courses/",
            {"title": "New course", "description": "Test"},
            format="json",
        )
        self.assertEqual(response.status_code, 201)

    def test_trainer_can_read_but_not_create_course(self):
        self.authenticate(self.trainer_user)

        self.assertEqual(
            self.client.get("/api/courses/").status_code, 200
        )

        response = self.client.post(
            "/api/courses/",
            {"title": "Trainer course"},
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_student_can_read_but_not_create_course(self):
        self.authenticate(self.student_user)

        self.assertEqual(
            self.client.get("/api/courses/").status_code, 200
        )

        response = self.client.post(
            "/api/courses/",
            {"title": "Student course"},
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_student_sees_only_published_courses(self):
        self.authenticate(self.student_user)

        response = self.client.get("/api/courses/")
        self.assertEqual(response.status_code, 200)
        course_ids = [item["id"] for item in response.data["results"]]
        self.assertIn(self.published_course.id, course_ids)
        self.assertNotIn(self.unpublished_course.id, course_ids)

        response = self.client.get(f"/api/courses/{self.unpublished_course.id}/")
        self.assertEqual(response.status_code, 404)

    def test_trainer_and_admin_see_unpublished_courses(self):
        for user in (self.trainer_user, self.admin):
            with self.subTest(user=user.username):
                self.authenticate(user)
                response = self.client.get("/api/courses/")
                self.assertEqual(response.status_code, 200)
                course_ids = [item["id"] for item in response.data["results"]]
                self.assertIn(self.unpublished_course.id, course_ids)

    def test_student_sees_only_published_lessons(self):
        self.authenticate(self.student_user)

        response = self.client.get("/api/lessons/")
        self.assertEqual(response.status_code, 200)

        lesson_ids = [item["id"] for item in response.data["results"]]
        self.assertIn(self.published_lesson.id, lesson_ids)
        self.assertNotIn(self.unpublished_lesson.id, lesson_ids)

    def test_student_sees_only_courses_of_own_batches(self):
        self.authenticate(self.student_user)

        response = self.client.get("/api/courses/")
        course_ids = [item["id"] for item in response.data["results"]]
        self.assertEqual(course_ids, [self.published_course.id])
        self.assertEqual(
            self.client.get(f"/api/courses/{self.other_course.id}/").status_code,
            404,
        )

        response = self.client.get("/api/lessons/")
        lesson_ids = [item["id"] for item in response.data["results"]]
        self.assertNotIn(self.other_course_lesson.id, lesson_ids)

    def test_student_without_batch_sees_no_courses(self):
        self.authenticate(self.other_user)

        for url in ("/api/courses/", "/api/lessons/"):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.data["results"], [])

    def test_trainer_sees_all_courses(self):
        self.authenticate(self.trainer_user)

        response = self.client.get("/api/courses/")
        course_ids = [item["id"] for item in response.data["results"]]
        self.assertIn(self.other_course.id, course_ids)

    def test_student_sees_only_own_progress(self):
        self.authenticate(self.student_user)

        response = self.client.get("/api/progress/")
        self.assertEqual(response.status_code, 200)

        progress_ids = [item["id"] for item in response.data["results"]]
        self.assertIn(self.my_progress.id, progress_ids)
        self.assertNotIn(self.other_progress.id, progress_ids)

    def test_student_cannot_change_another_students_progress(self):
        self.authenticate(self.student_user)

        response = self.client.patch(
            f"/api/progress/{self.other_progress.id}/",
            {"is_completed": True},
            format="json",
        )
        self.assertEqual(response.status_code, 404)

    def test_student_cannot_create_progress_for_unpublished_lesson(self):
        self.authenticate(self.student_user)

        response = self.client.post(
            "/api/progress/",
            {
                "lesson": self.unpublished_lesson.id,
                "is_completed": False,
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_student_progress_is_assigned_to_logged_in_student(self):
        self.authenticate(self.student_user)

        new_lesson = Lesson.objects.create(
            course=self.published_course,
            title="Another published lesson",
        )

        response = self.client.post(
            "/api/progress/",
            {
                "lesson": new_lesson.id,
                "is_completed": True,
                "student": self.other_student.id,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["student"], self.student.id)
