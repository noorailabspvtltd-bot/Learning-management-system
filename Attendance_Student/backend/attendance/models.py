from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class StudentProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_profile",
    )
    student_number = models.CharField(max_length=32, unique=True)

    def __str__(self):
        return f"{self.student_number} - {self.user.get_full_name() or self.user.username}"


class Course(models.Model):
    code = models.CharField(max_length=24, unique=True)
    name = models.CharField(max_length=160)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.code} - {self.name}"


class Enrollment(models.Model):
    student = models.ForeignKey(
        StudentProfile, on_delete=models.CASCADE, related_name="enrollments"
    )
    course = models.ForeignKey(
        Course, on_delete=models.CASCADE, related_name="enrollments"
    )
    enrolled_at = models.DateField(auto_now_add=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["student", "course"], name="unique_student_course_enrollment"
            )
        ]
        indexes = [models.Index(fields=["student", "is_active"])]

    def __str__(self):
        return f"{self.student} - {self.course}"


class ClassSession(models.Model):
    course = models.ForeignKey(
        Course, on_delete=models.PROTECT, related_name="sessions"
    )
    name = models.CharField(max_length=160)
    date = models.DateField(db_index=True)
    starts_at = models.TimeField()
    ends_at = models.TimeField()

    class Meta:
        ordering = ["-date", "-starts_at"]
        indexes = [models.Index(fields=["course", "date"])]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(ends_at__gt=models.F("starts_at")),
                name="session_ends_after_start",
            )
        ]

    def clean(self):
        if self.starts_at and self.ends_at and self.ends_at <= self.starts_at:
            raise ValidationError({"ends_at": "Session end must be after its start."})

    @property
    def duration_minutes(self):
        start = self.starts_at.hour * 60 + self.starts_at.minute
        end = self.ends_at.hour * 60 + self.ends_at.minute
        return end - start

    def __str__(self):
        return f"{self.course.code}: {self.name} ({self.date})"


class AttendanceRecord(models.Model):
    class Status(models.TextChoices):
        PRESENT = "present", "Present"
        LATE = "late", "Late"
        ABSENT = "absent", "Absent"

    student = models.ForeignKey(
        StudentProfile, on_delete=models.CASCADE, related_name="attendance_records"
    )
    session = models.ForeignKey(
        ClassSession, on_delete=models.PROTECT, related_name="attendance_records"
    )
    date = models.DateField(db_index=True)
    status = models.CharField(max_length=8, choices=Status.choices)
    remarks = models.TextField(blank=True)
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
        ordering = ["-date", "-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["student", "date"], name="unique_student_attendance_per_date"
            )
        ]
        indexes = [
            models.Index(fields=["student", "status", "date"]),
            models.Index(fields=["session", "student"]),
        ]

    def clean(self):
        errors = {}
        if self.session_id and self.date and self.session.date != self.date:
            errors["date"] = "Attendance date must match the class session date."
        if self.student_id and self.session_id and not Enrollment.objects.filter(
            student_id=self.student_id,
            course_id=self.session.course_id,
            is_active=True,
        ).exists():
            errors["student"] = "Student must be actively enrolled in the session course."
        if errors:
            raise ValidationError(errors)

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.student} - {self.date} - {self.get_status_display()}"
