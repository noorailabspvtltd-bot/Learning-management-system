from django.db import models
from django.conf import settings


class AttendanceRecord(models.Model):
    class Status(models.TextChoices):
        PRESENT = "PRESENT", "Present"
        ABSENT = "ABSENT", "Absent"

    student = models.ForeignKey(
        "students.Student",
        on_delete=models.CASCADE,
        related_name="attendance_records",
    )
    date = models.DateField(db_index=True)
    status = models.CharField(max_length=7, choices=Status.choices)
    remarks = models.TextField(blank=True, default="")
    marked_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="marked_attendance_records",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("student", "date"),
                name="unique_attendance_per_student_date",
            )
        ]
        ordering = ("-date", "student_id")
        indexes = [
            models.Index(fields=("date", "student"), name="attendance_date_student_idx"),
        ]

    def __str__(self):
        return f"{self.student} - {self.status} ({self.date})"
