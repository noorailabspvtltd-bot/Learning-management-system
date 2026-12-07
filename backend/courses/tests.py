from django.test import TestCase
from students.models import Student
from .models import PracticeCourse, Lesson, LessonProgress


class PracticeCourseTests(TestCase):

    def test_create_course(self):
        course = PracticeCourse.objects.create(
            title="Python Programming",
            description="Learn Python"
        )

        self.assertEqual(course.title, "Python Programming")
        self.assertFalse(course.is_published)

    def test_course_string_representation(self):
        course = PracticeCourse.objects.create(title="Python")
        self.assertEqual(str(course), "Python")


class LessonTests(TestCase):

    def setUp(self):
        self.course = PracticeCourse.objects.create(
            title="Python Programming"
        )

    def test_create_lesson(self):
        lesson = Lesson.objects.create(
            course=self.course,
            title="Introduction"
        )

        self.assertEqual(lesson.title, "Introduction")
        self.assertEqual(lesson.course, self.course)

    def test_lesson_string_representation(self):
        lesson = Lesson.objects.create(
            course=self.course,
            title="Basics"
        )

        self.assertEqual(str(lesson), "Basics")

    def test_lessons_deleted_when_course_is_deleted(self):
        Lesson.objects.create(
            course=self.course,
            title="Introduction"
        )

        self.course.delete()

        self.assertEqual(Lesson.objects.count(), 0)


class LessonProgressTests(TestCase):

    def setUp(self):
        self.student = Student.objects.create(
            first_name="Test",
            last_name="Student",
            email="teststudent@example.com"
        )

        self.course = PracticeCourse.objects.create(
            title="Python Programming"
        )

        self.lesson = Lesson.objects.create(
            course=self.course,
            title="Introduction"
        )

    def test_create_lesson_progress(self):
        progress = LessonProgress.objects.create(
            student=self.student,
            lesson=self.lesson
        )

        self.assertFalse(progress.is_completed)
        self.assertIsNone(progress.completed_at)

    def test_lesson_progress_string_representation(self):
        progress = LessonProgress.objects.create(
            student=self.student,
            lesson=self.lesson
        )

        self.assertEqual(
            str(progress),
            "Test Student - Introduction"
        )