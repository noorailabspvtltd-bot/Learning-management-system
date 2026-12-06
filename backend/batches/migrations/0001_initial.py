from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True
    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Batch",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("name", models.CharField(max_length=100)),
                ("batch_code", models.CharField(max_length=30, unique=True)),
                ("start_date", models.DateField()),
                ("end_date", models.DateField()),
                ("max_students", models.PositiveIntegerField(default=30)),
                ("status", models.CharField(choices=[("PLANNED", "Planned"), ("ONGOING", "Ongoing"), ("COMPLETED", "Completed"), ("CANCELLED", "Cancelled")], default="PLANNED", max_length=20)),
            ],
        ),
    ]
