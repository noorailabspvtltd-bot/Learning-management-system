from django.db import models


class Session(models.Model):
    batch = models.ForeignKey(
        "batches.Batch",
        on_delete=models.CASCADE,
        related_name="sessions",
    )
    title = models.CharField(max_length=255)
    session_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-session_date", "-id")
        indexes = [
            models.Index(
                fields=("batch", "session_date"),
                name="attendance_batch_date_idx",
            )
        ]

    def __str__(self):
        return f"{self.title} ({self.session_date})"


class Attendance(models.Model):
    class Status(models.TextChoices):
        PRESENT = "PRESENT", "Present"
        ABSENT = "ABSENT", "Absent"

    session = models.ForeignKey(
        Session,
        on_delete=models.CASCADE,
        related_name="attendance_records",
    )
    student = models.ForeignKey(
        "students.Student",
        on_delete=models.CASCADE,
        related_name="attendance_records",
    )
    status = models.CharField(max_length=7, choices=Status.choices)
    marked_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("session", "student"),
                name="unique_attendance_per_session_student",
            )
        ]
        ordering = ("student_id",)

    def __str__(self):
        return f"{self.student} - {self.status} ({self.session})"
