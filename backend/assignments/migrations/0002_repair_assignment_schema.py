# Generated repair migration for the existing presentation database.
import django.db.models.deletion
from django.db import migrations, models
from django.utils import timezone


class Migration(migrations.Migration):
    dependencies = [
        ("assignments", "0001_initial"),
        ("students", "0001_squashed_0003_remove_student_batch"),
    ]

    operations = [
        migrations.AddField(
            model_name="assignment",
            name="instructions",
            field=models.TextField(default=""),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="assignment",
            name="course",
            field=models.CharField(default="", max_length=255),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="assignment",
            name="batches",
            field=models.JSONField(default=list),
        ),
        migrations.AddField(
            model_name="assignment",
            name="posting_date",
            field=models.DateTimeField(default=timezone.now),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name="assignment",
            name="total_students",
            field=models.PositiveIntegerField(default=0),
        ),
        migrations.CreateModel(
            name="AssignmentAttachment",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("file", models.FileField(upload_to="assignment-attachments/")),
                ("name", models.CharField(max_length=255)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("assignment", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="attachments", to="assignments.assignment")),
            ],
        ),
        migrations.CreateModel(
            name="AssignmentSubmission",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("file", models.FileField(upload_to="assignment-submissions/")),
                ("submitted_at", models.DateTimeField(auto_now=True)),
                ("status", models.CharField(choices=[("submitted", "Submitted"), ("graded", "Graded")], default="submitted", max_length=20)),
                ("marks", models.DecimalField(blank=True, decimal_places=2, max_digits=8, null=True)),
                ("feedback", models.TextField(blank=True)),
                ("assignment", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="submissions", to="assignments.assignment")),
                ("student", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to="students.student")),
            ],
            options={
                "ordering": ["-submitted_at"],
                "constraints": [models.UniqueConstraint(fields=("assignment", "student"), name="unique_assignment_submission")],
            },
        ),
    ]
