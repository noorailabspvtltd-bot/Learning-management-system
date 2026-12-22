from django.core.management.base import BaseCommand

from students.models import Student


class Command(BaseCommand):
    help = "Seed mock student data for the LMS presentation"

    def handle(self, *args, **options):
        students = [
            ("Aarav", "Sharma", "aarav.sharma@example.com"),
            ("Mia", "Patel", "mia.patel@example.com"),
            ("Noah", "Khan", "noah.khan@example.com"),
            ("Sara", "Ahmed", "sara.ahmed@example.com"),
            ("Ishaan", "Rao", "ishaan.rao@example.com"),
            ("Zoya", "Ali", "zoya.ali@example.com"),
        ]
        for first_name, last_name, email in students:
            Student.objects.update_or_create(
                email=email,
                defaults={
                    "first_name": first_name,
                    "last_name": last_name,
                    "phone": "",
                    "gender": "",
                    "address": "",
                    "is_active": True,
                },
            )

        self.stdout.write(
            self.style.SUCCESS("Demo data ready: 6 students.")
        )
