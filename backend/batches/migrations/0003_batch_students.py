from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("batches", "0002_batch_model_constraints"),
        ("students", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="batch",
            name="students",
            field=models.ManyToManyField(blank=True, related_name="batches", to="students.student"),
        ),
    ]
