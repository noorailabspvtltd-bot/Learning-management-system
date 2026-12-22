import django.db.models.deletion
from django.db import migrations, models


COURSE_TITLES = {
    "Python Fundamentals": "Python Fundamentals",
    "Web Development": "Web Development Basics",
    "Web Development Basics": "Web Development Basics",
}

BATCH_CODES = {
    "Python Batch A": "DEMO-PY-01",
    "Python Batch B": "DEMO-PY-01",
    "Python Demo Batch": "DEMO-PY-01",
    "Web Development Batch": "DEMO-WEB-01",
    "Web Demo Batch": "DEMO-WEB-01",
}


def link_legacy_assignment_labels(apps, schema_editor):
    Assignment = apps.get_model("assignments", "Assignment")
    PracticeCourse = apps.get_model("courses", "PracticeCourse")
    Batch = apps.get_model("batches", "Batch")
    database = schema_editor.connection.alias
    unlinked_ids = []
    pending_batch_ids = []

    for assignment in Assignment.objects.using(database).all().iterator():
        course_label = assignment.course.strip()
        batch_labels = assignment.batches
        if not isinstance(batch_labels, list) or not all(
            isinstance(label, str) for label in batch_labels
        ):
            raise ValueError(
                f"Assignment {assignment.pk} has batch data that cannot be linked "
                "without changing it. The migration was rolled back; preserve or "
                "repair this value before retrying."
            )

        assignment.legacy_course_label = course_label
        assignment.legacy_batch_labels = batch_labels
        assignment.legacy_links_pending = False
        if not course_label:
            assignment.course_link_id = None
            unlinked_ids.append(assignment.pk)
            assignment.save(
                using=database,
                update_fields=[
                    "legacy_course_label",
                    "legacy_batch_labels",
                    "legacy_links_pending",
                ],
            )
            continue

        course_title = COURSE_TITLES.get(course_label)
        course = None
        if course_title:
            course = (
                PracticeCourse.objects.using(database)
                .filter(title=course_title)
                .first()
            )
        if course is None:
            assignment.legacy_links_pending = True
        else:
            assignment.course_link_id = course.pk

        linked_batches = []
        unresolved_labels = []
        for label in batch_labels:
            batch_code = BATCH_CODES.get(label)
            batch = None
            if batch_code:
                batch = Batch.objects.using(database).filter(
                    batch_code=batch_code
                ).first()
            if batch is None:
                unresolved_labels.append(label)
            else:
                linked_batches.append(batch)

        assignment.legacy_links_pending |= bool(unresolved_labels)
        assignment.save(
            using=database,
            update_fields=[
                "course_link",
                "legacy_course_label",
                "legacy_batch_labels",
                "legacy_links_pending",
            ],
        )
        assignment.batch_links.set(linked_batches)
        if unresolved_labels:
            pending_batch_ids.append(assignment.pk)

    if unlinked_ids:
        print(
            "WARNING: assignments with blank course labels were left unlinked "
            "(no course, no batches). Assignment IDs: "
            + ", ".join(str(assignment_id) for assignment_id in sorted(unlinked_ids))
        )
    if pending_batch_ids:
        print(
            "WARNING: legacy batch labels were preserved for demo-seed linking. "
            "Assignment IDs: "
            + ", ".join(
                str(assignment_id) for assignment_id in sorted(pending_batch_ids)
            )
        )


def restore_legacy_assignment_labels(apps, schema_editor):
    Assignment = apps.get_model("assignments", "Assignment")
    database = schema_editor.connection.alias
    for assignment in Assignment.objects.using(database).all().iterator():
        if assignment.legacy_course_label:
            assignment.course = assignment.legacy_course_label
        else:
            assignment.course = (
                assignment.course_link.title if assignment.course_link_id else ""
            )
        if assignment.legacy_batch_labels:
            assignment.batches = assignment.legacy_batch_labels
        else:
            assignment.batches = list(
                assignment.batch_links.using(database).values_list(
                    "name", flat=True
                )
            )
        assignment.save(using=database, update_fields=["course", "batches"])


class Migration(migrations.Migration):
    dependencies = [
        ("assignments", "0003_alter_assignment_options_alter_assignment_max_marks_and_more"),
        ("batches", "0003_batch_students"),
        ("courses", "0004_lessonprogress"),
    ]

    operations = [
        migrations.AddField(
            model_name="assignment",
            name="legacy_course_label",
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.AddField(
            model_name="assignment",
            name="legacy_batch_labels",
            field=models.JSONField(blank=True, default=list),
        ),
        migrations.AddField(
            model_name="assignment",
            name="legacy_links_pending",
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name="assignment",
            name="course_link",
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="+",
                to="courses.practicecourse",
            ),
        ),
        migrations.AddField(
            model_name="assignment",
            name="batch_links",
            field=models.ManyToManyField(
                related_name="+", to="batches.batch"
            ),
        ),
        migrations.RunPython(
            link_legacy_assignment_labels, restore_legacy_assignment_labels
        ),
        migrations.RemoveField(
            model_name="assignment",
            name="course",
        ),
        migrations.RemoveField(
            model_name="assignment",
            name="batches",
        ),
        migrations.RemoveField(
            model_name="assignment",
            name="total_students",
        ),
        migrations.RenameField(
            model_name="assignment",
            old_name="course_link",
            new_name="course",
        ),
        migrations.RenameField(
            model_name="assignment",
            old_name="batch_links",
            new_name="batches",
        ),
        migrations.AlterField(
            model_name="assignment",
            name="course",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="assignments",
                to="courses.practicecourse",
            ),
        ),
        migrations.AlterField(
            model_name="assignment",
            name="batches",
            field=models.ManyToManyField(
                related_name="assignments", to="batches.batch"
            ),
        ),
    ]
