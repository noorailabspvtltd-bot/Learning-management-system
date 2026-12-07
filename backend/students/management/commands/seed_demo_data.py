from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta

from students.models import Student
from assignments.models import Assignment


class Command(BaseCommand):
    help = "Seed mock data for the LMS presentation"

    def handle(self, *args, **options):
        students = [
            ("Aarav", "Sharma", "aarav.sharma@example.com", "Python Batch A"),
            ("Mia", "Patel", "mia.patel@example.com", "Python Batch A"),
            ("Noah", "Khan", "noah.khan@example.com", "Python Batch B"),
            ("Sara", "Ahmed", "sara.ahmed@example.com", "Python Batch B"),
            ("Ishaan", "Rao", "ishaan.rao@example.com", "Web Development Batch"),
            ("Zoya", "Ali", "zoya.ali@example.com", "Web Development Batch"),
        ]
        for first_name, last_name, email, batch in students:
            Student.objects.update_or_create(
                email=email,
                defaults={
                    "first_name": first_name,
                    "last_name": last_name,
                    "phone": "",
                    "gender": "",
                    "address": "",
                    "batch": batch,
                    "is_active": True,
                },
            )

        now = timezone.now()
        assignments = [
            {
                "title": "Python Loops Practice",
                "description": "Practice iteration and problem-solving with Python.",
                "instructions": "Write five programs using for and while loops. Include a short explanation for each program.",
                "course": "Python Fundamentals",
                "batches": ["Python Batch A", "Python Batch B"],
                "posting_date": now - timedelta(days=12),
                "due_date": now + timedelta(days=5),
                "max_marks": 50,
                "status": "published",
                "total_students": 4,
            },
            {
                "title": "Functions and Modules",
                "description": "Organize reusable Python code.",
                "instructions": "Create a module with three reusable functions and include a small test for each one.",
                "course": "Python Fundamentals",
                "batches": ["Python Batch B"],
                "posting_date": now - timedelta(days=8),
                "due_date": now + timedelta(days=8),
                "max_marks": 100,
                "status": "published",
                "total_students": 2,
            },
            {
                "title": "Build a Landing Page",
                "description": "Build a responsive landing page with HTML and CSS.",
                "instructions": "Submit your HTML and CSS files and include screenshots at mobile and desktop widths.",
                "course": "Web Development",
                "batches": ["Web Development Batch"],
                "posting_date": now - timedelta(days=2),
                "due_date": now + timedelta(days=3),
                "max_marks": 75,
                "status": "draft",
                "total_students": 2,
            },
        ]
        for data in assignments:
            Assignment.objects.update_or_create(title=data["title"], defaults=data)

        self.stdout.write(self.style.SUCCESS(
            "Demo data ready: 6 students and 3 assignments."
        ))
