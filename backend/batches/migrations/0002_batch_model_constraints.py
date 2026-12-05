import django.core.validators
from django.db import migrations, models
import django.db.models


class Migration(migrations.Migration):
    dependencies = [("batches", "0001_initial")]

    operations = [
        migrations.AlterField(
            model_name="batch",
            name="max_students",
            field=models.PositiveIntegerField(default=30, validators=[django.core.validators.MinValueValidator(1)]),
        ),
        migrations.AddConstraint(
            model_name="batch",
            constraint=models.CheckConstraint(condition=django.db.models.Q(("max_students__gte", 1)), name="batch_max_students_gte_1"),
        ),
        migrations.AddConstraint(
            model_name="batch",
            constraint=models.CheckConstraint(condition=django.db.models.Q(("end_date__gte", django.db.models.F("start_date"))), name="batch_end_date_on_or_after_start"),
        ),
    ]
