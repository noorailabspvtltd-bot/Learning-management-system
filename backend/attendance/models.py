from django.conf import settings
from django.db import models
from batches.models import Batch
from students.models import Student


class StudentPortalProfile(models.Model):
    """Legacy: only keeps old student numbers.

    Logins no longer use this model. Students log in with their own user account
    (``Student.user``) and the STUDENT role. Remove it once ``Student`` has its own number.
    """

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_portal_profile",
    )
    student = models.OneToOneField(
        Student,
        on_delete=models.CASCADE,
        related_name="portal_profile",
    )
    student_number = models.CharField(max_length=32, unique=True)

    def __str__(self):
        return f"{self.student_number} - {self.student}"


class Session(models.Model):
    batch = models.ForeignKey(Batch, on_delete=models.CASCADE, related_name="sessions")
    date = models.DateField()
    topic = models.CharField(max_length=200, blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="attendance_sessions",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-id"]
        constraints = [
            models.UniqueConstraint(fields=["batch", "date", "topic"], name="unique_batch_session_date_topic"),
        ]

    def __str__(self):
        return f"{self.batch.name} - {self.date}"


class Attendance(models.Model):
    class Status(models.TextChoices):
        PRESENT = "PRESENT", "Present"
        ABSENT = "ABSENT", "Absent"
        LATE = "LATE", "Late"
        EXCUSED = "EXCUSED", "Excused"

    session = models.ForeignKey(Session, on_delete=models.CASCADE, related_name="attendance")
    student = models.ForeignKey(Student, on_delete=models.CASCADE, related_name="attendance")
    status = models.CharField(max_length=10, choices=Status.choices)
    recorded_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("session", "student")
        ordering = ["student__first_name", "student__last_name"]
