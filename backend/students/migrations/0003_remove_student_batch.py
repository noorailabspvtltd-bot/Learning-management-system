from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ("students", "0002_student_batch"),
    ]

    operations = [
        migrations.RemoveField(
            model_name="student",
            name="batch",
        ),
    ]
