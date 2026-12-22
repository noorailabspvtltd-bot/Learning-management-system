from django.db import migrations


def flag_unlinked_assignments(apps, schema_editor):
    Assignment = apps.get_model("assignments", "Assignment")
    database = schema_editor.connection.alias
    for assignment in Assignment.objects.using(database).filter(
        course__isnull=True
    ).iterator():
        if not assignment.batches.using(database).exists():
            assignment.legacy_links_pending = True
            assignment.save(using=database, update_fields=["legacy_links_pending"])


class Migration(migrations.Migration):
    dependencies = [
        ("assignments", "0004_assignment_course_batch_relations"),
    ]

    operations = [
        migrations.RunPython(flag_unlinked_assignments, migrations.RunPython.noop),
    ]
