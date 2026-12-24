from django.db import models
from django.db.models import F, Q
from django.core.validators import MinValueValidator
from students.models import Student
from courses.models import PracticeCourse
from accounts.models import Trainer


class Batch(models.Model):

    class Status(models.TextChoices):
        PLANNED = "PLANNED", "Planned"
        ONGOING = "ONGOING", "Ongoing"
        COMPLETED = "COMPLETED", "Completed"
        CANCELLED = "CANCELLED", "Cancelled"

    name = models.CharField(max_length=100)

    batch_code = models.CharField(
        max_length=30,
        unique=True
    )

    start_date = models.DateField()
    end_date = models.DateField()

    max_students = models.PositiveIntegerField(default=30, validators=[MinValueValidator(1)])
    course = models.ForeignKey(
        PracticeCourse,
        on_delete=models.PROTECT,
        related_name="batches",
        null=True,
        blank=True,
    )
    trainer = models.ForeignKey(
        Trainer,
        on_delete=models.PROTECT,
        related_name="batches",
        null=True,
        blank=True,
    )
    students = models.ManyToManyField(
        Student,
        blank=True,
        related_name="batches",
    )

    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PLANNED
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(max_students__gte=1),
                name="batch_max_students_gte_1",
            ),
            models.CheckConstraint(
                condition=Q(end_date__gte=F("start_date")),
                name="batch_end_date_on_or_after_start",
            ),
        ]

    def __str__(self):
        return f"{self.name} ({self.batch_code})"