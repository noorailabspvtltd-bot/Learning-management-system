import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("accounts", "0002_create_role_groups"),
        ("batches", "0003_batch_students"),
        ("courses", "0004_lessonprogress"),
    ]

    operations = [
        migrations.AddField(
            model_name="batch",
            name="course",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="batches",
                to="courses.practicecourse",
            ),
        ),
        migrations.AddField(
            model_name="batch",
            name="trainer",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="batches",
                to="accounts.trainer",
            ),
        ),
    ]
