from django.db import models
from django.core.validators import MinValueValidator

from students.models import Student


class Assignment(models.Model):
    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"
        CLOSED = "closed", "Closed"

    title = models.CharField(max_length=255)
    description = models.TextField()
    instructions = models.TextField()
    course = models.CharField(max_length=255)
    batches = models.JSONField(default=list)
    posting_date = models.DateTimeField()
    due_date = models.DateTimeField()
    max_marks = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    total_students = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class AssignmentAttachment(models.Model):
    assignment = models.ForeignKey(
        Assignment, related_name="attachments", on_delete=models.CASCADE
    )
    file = models.FileField(upload_to="assignment-attachments/")
    name = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name


class AssignmentSubmission(models.Model):
    class Status(models.TextChoices):
        SUBMITTED = "submitted", "Submitted"
        GRADED = "graded", "Graded"

    assignment = models.ForeignKey(
        Assignment, related_name="submissions", on_delete=models.CASCADE
    )
    student = models.ForeignKey(Student, on_delete=models.CASCADE)
    file = models.FileField(upload_to="assignment-submissions/")
    submitted_at = models.DateTimeField(auto_now=True)
    status = models.CharField(
        max_length=20, choices=Status.choices, default=Status.SUBMITTED
    )
    marks = models.DecimalField(
        max_digits=8, decimal_places=2, null=True, blank=True
    )
    feedback = models.TextField(blank=True)

    class Meta:
        ordering = ["-submitted_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["assignment", "student"], name="unique_assignment_submission"
            )
        ]
