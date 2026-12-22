"""Create the demo logins and sample data for the LMS demo.

Usage:
    DEMO_PASSWORD must be set (for example in backend/.env), then:
    python manage.py seed_demo

Safe to run more than once: existing rows are reused, never duplicated.
Every demo user's password is (re)set to DEMO_PASSWORD on each run.
It stops without changing anything if a demo username belongs to a real
(non-demo) account.
"""

import os
from collections import Counter
from datetime import timedelta

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from accounts.models import Trainer
from assignments.models import Assignment
from batches.models import Batch
from courses.models import Lesson, PracticeCourse
from students.models import Student

PASSWORD_ENV = "DEMO_PASSWORD"
EMAIL_DOMAIN = "example.com"
ADMIN, TRAINER, STUDENT = "ADMIN", "TRAINER", "STUDENT"

# (username, first name, last name)
ADMINS = [("admin1", "Demo", "Admin")]
TRAINERS = [
    ("trainer1", "Ayesha", "Khan"),
    ("trainer2", "Rahul", "Verma"),
]
STUDENTS = [
    ("student1", "Aditi", "Kumar"),
    ("student2", "Rohan", "Mehta"),
    ("student3", "Sana", "Shaikh"),
    ("student4", "Vikram", "Iyer"),
    ("student5", "Neha", "Reddy"),
]

COURSES = [
    {
        "title": "Python Fundamentals",
        "description": "Variables, loops and functions for beginners.",
        "is_published": True,
        "lessons": [
            ("Getting Started with Python", "Install Python and run your first program."),
            ("Loops and Conditions", "Use if, for and while to control your program."),
            ("Functions", "Write reusable functions with parameters and return values."),
        ],
    },
    {
        "title": "Web Development Basics",
        "description": "Build simple web pages with HTML and CSS.",
        "is_published": False,
        "lessons": [
            ("HTML Structure", "Headings, paragraphs, links and images."),
            ("Styling with CSS", "Colours, fonts, spacing and the box model."),
            ("Responsive Layouts", "Flexbox and media queries for mobile screens."),
        ],
    },
]

BATCHES = [
    {
        "batch_code": "DEMO-PY-01",
        "name": "Python Demo Batch",
        "status": Batch.Status.ONGOING,
        "students": ["student1", "student2", "student3"],
    },
    {
        "batch_code": "DEMO-WEB-01",
        "name": "Web Demo Batch",
        "status": Batch.Status.PLANNED,
        "students": ["student4", "student5"],
    },
]

LEGACY_BATCH_CODES = {
    "Python Batch A": "DEMO-PY-01",
    "Python Batch B": "DEMO-PY-01",
    "Python Demo Batch": "DEMO-PY-01",
    "Web Development Batch": "DEMO-WEB-01",
    "Web Demo Batch": "DEMO-WEB-01",
}

LEGACY_COURSE_TITLES = {
    "Python Fundamentals": "Python Fundamentals",
    "Web Development": "Web Development Basics",
    "Web Development Basics": "Web Development Basics",
}

ASSIGNMENTS = [
    {
        "title": "Python Loops Exercise",
        "description": "Practise for and while loops.",
        "instructions": "Write three small programs that use loops and explain each one in a comment.",
        "course": "Python Fundamentals",
        "batch_code": "DEMO-PY-01",
        "max_marks": 50,
    },
    {
        "title": "Personal Landing Page",
        "description": "Build a one-page site about yourself.",
        "instructions": "Use HTML and CSS only. Submit your files and a screenshot of the page.",
        "course": "Web Development Basics",
        "batch_code": "DEMO-WEB-01",
        "max_marks": 100,
    },
]


class Command(BaseCommand):
    help = "Create demo logins (admin1, trainer1-2, student1-5) and sample courses, batches and assignments."

    def handle(self, *args, **options):
        password = os.environ.get(PASSWORD_ENV, "")
        if not password.strip():
            raise CommandError(
                f"{PASSWORD_ENV} is not set. Add it to backend/.env (never commit that file), "
                "then run `python manage.py seed_demo` again."
            )

        self.created = Counter()
        with transaction.atomic():
            groups = {name: Group.objects.get_or_create(name=name)[0] for name in (ADMIN, TRAINER, STUDENT)}

            for username, first, last in ADMINS:
                self._user(username, first, last, groups[ADMIN], password)

            for username, first, last in TRAINERS:
                user = self._user(username, first, last, groups[TRAINER], password)
                self._trainer(user)

            students = {}
            for username, first, last in STUDENTS:
                user = self._user(username, first, last, groups[STUDENT], password)
                students[username] = self._student(user)

            for data in COURSES:
                self._course(data)

            batches = {data["batch_code"]: self._batch(data, students) for data in BATCHES}
            self._link_legacy_assignments(batches)

            for data in ASSIGNMENTS:
                self._assignment(data, batches[data["batch_code"]])

        summary = ", ".join(f"{name}: {count} new" for name, count in self.created.items())
        self.stdout.write(self.style.SUCCESS(f"Demo data ready ({summary})."))
        self.stdout.write(
            "Demo logins: admin1, trainer1, trainer2, student1-student5 "
            f"(password from {PASSWORD_ENV})."
        )

    def _count(self, name, created):
        self.created[name] += int(created)

    def _user(self, username, first_name, last_name, group, password):
        email = f"{username}@{EMAIL_DOMAIN}"
        user, created = get_user_model().objects.get_or_create(
            username=username,
            defaults={"first_name": first_name, "last_name": last_name, "email": email},
        )
        # Never take over a real account that happens to use a demo username.
        if not created and user.email != email:
            raise CommandError(
                f"User {username!r} already exists and is not a demo account (email is not {email}). "
                "Nothing was changed."
            )
        user.set_password(password)
        user.is_active = True
        user.save()
        user.groups.add(group)
        self._count("users", created)
        return user

    def _trainer(self, user):
        trainer, created = Trainer.objects.get_or_create(user=user)
        # get_linked_trainer() ignores inactive trainers, so keep the demo trainer usable.
        if not trainer.is_active:
            trainer.is_active = True
            trainer.save(update_fields=["is_active", "updated_at"])
        self._count("trainer records", created)
        return trainer

    def _student(self, user):
        student = (
            Student.objects.filter(user=user).first()
            or Student.objects.filter(email=user.email).first()
        )
        if student is None:
            student = Student.objects.create(
                user=user,
                first_name=user.first_name,
                last_name=user.last_name,
                email=user.email,
            )
            self._count("student records", True)
            return student

        if student.user_id not in (None, user.id):
            raise CommandError(
                f"Student {student.email} is already linked to another user; "
                f"cannot link it to {user.username}."
            )
        # Link the record and keep it active: get_linked_student() ignores inactive students.
        if student.user_id is None or not student.is_active:
            student.user = user
            student.is_active = True
            student.save(update_fields=["user", "is_active", "updated_at"])
        self._count("student records", False)
        return student

    def _course(self, data):
        # Titles are not unique in the model, so reuse the first match instead of get_or_create.
        course = PracticeCourse.objects.filter(title=data["title"]).first()
        created = course is None
        if created:
            course = PracticeCourse.objects.create(
                title=data["title"],
                description=data["description"],
                is_published=data["is_published"],
            )
        self._count("courses", created)
        for title, description in data["lessons"]:
            _, created = Lesson.objects.get_or_create(
                course=course, title=title, defaults={"description": description}
            )
            self._count("lessons", created)
        return course

    def _batch(self, data, students):
        today = timezone.localdate()
        batch, created = Batch.objects.get_or_create(
            batch_code=data["batch_code"],
            defaults={
                "name": data["name"],
                "status": data["status"],
                "start_date": today - timedelta(days=14),
                "end_date": today + timedelta(days=76),
                "max_students": 30,
            },
        )
        batch.students.add(*(students[username] for username in data["students"]))
        self._count("batches", created)
        return batch

    def _assignment(self, data, batch):
        # Titles are not unique in the model either: an existing one is left as it is.
        if Assignment.objects.filter(title=data["title"]).exists():
            self._count("assignments", False)
            return
        now = timezone.now()
        course = PracticeCourse.objects.get(title=data["course"])
        assignment = Assignment.objects.create(
            title=data["title"],
            description=data["description"],
            instructions=data["instructions"],
            course=course,
            posting_date=now - timedelta(days=2),
            due_date=now + timedelta(days=14),
            max_marks=data["max_marks"],
            status=Assignment.Status.PUBLISHED,
        )
        assignment.batches.set([batch])
        self._count("assignments", True)

    def _link_legacy_assignments(self, batches):
        for assignment in Assignment.objects.filter(
            legacy_links_pending=True
        ).prefetch_related("batches"):
            course_label = assignment.legacy_course_label
            batch_labels = assignment.legacy_batch_labels

            course = None
            if course_label:
                course_title = LEGACY_COURSE_TITLES.get(course_label)
                if course_title:
                    course = PracticeCourse.objects.filter(title=course_title).first()
                if course is None:
                    continue
                assignment.course = course

            resolved_batches = []
            unresolved_labels = []
            for label in batch_labels:
                code = LEGACY_BATCH_CODES.get(label)
                batch = batches.get(code) if code else None
                if batch is None:
                    unresolved_labels.append(label)
                else:
                    resolved_batches.append(batch)
            if batch_labels:
                assignment.batches.add(*resolved_batches)
            if not unresolved_labels:
                assignment.legacy_links_pending = False

            assignment.save(
                update_fields=[
                    "course",
                    "legacy_links_pending",
                ]
            )
