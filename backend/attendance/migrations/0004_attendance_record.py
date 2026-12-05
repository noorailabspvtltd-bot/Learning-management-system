import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("attendance", "0003_session_attendance_batch_date_idx"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("students", "0002_student_user"),
    ]

    operations = [
        migrations.DeleteModel(
            name="Attendance",
        ),
        migrations.DeleteModel(
            name="Session",
        ),
        migrations.CreateModel(
            name="AttendanceRecord",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("date", models.DateField(db_index=True)),
                ("status", models.CharField(choices=[("PRESENT", "Present"), ("ABSENT", "Absent")], max_length=7)),
                ("remarks", models.TextField(blank=True, default="")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("marked_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name="marked_attendance_records", to=settings.AUTH_USER_MODEL)),
                ("student", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="attendance_records", to="students.student")),
            ],
            options={
                "ordering": ("-date", "student_id"),
                "indexes": [models.Index(fields=["date", "student"], name="attendance_date_student_idx")],
                "constraints": [models.UniqueConstraint(fields=("student", "date"), name="unique_attendance_per_student_date")],
            },
        ),
    ]
