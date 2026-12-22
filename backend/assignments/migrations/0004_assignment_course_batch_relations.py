import django.db.models.deletion
from django.db import migrations, models


def link_legacy_assignment_labels(apps, schema_editor):
    Assignment = apps.get_model("assignments", "Assignment")
    PracticeCourse = apps.get_model("courses", "PracticeCourse")
    Batch = apps.get_model("batches", "Batch")
    database = schema_editor.connection.alias
    unlinked_ids = []
    pending_ids = []

    courses_by_title = {}
    for course in PracticeCourse.objects.using(database).only("pk", "title").iterator():
        key = course.title.strip().casefold()
        courses_by_title.setdefault(key, []).append(course)

    batches_by_label = {}
    for batch in Batch.objects.using(database).only(
        "pk", "name", "batch_code"
    ).iterator():
        for label in (batch.name, batch.batch_code):
            key = label.strip().casefold()
            if key:
                batches_by_label.setdefault(key, {})[batch.pk] = batch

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

        assignment.legacy_course_label = assignment.course
        assignment.legacy_batch_labels = batch_labels
        assignment.legacy_links_pending = False
        if not course_label:
            assignment.course_link_id = None
            assignment.legacy_links_pending = True
            unlinked_ids.append(assignment.pk)
            pending_ids.append(assignment.pk)
            assignment.save(
                using=database,
                update_fields=[
                    "legacy_course_label",
                    "legacy_batch_labels",
                    "legacy_links_pending",
                ],
            )
            continue

        course_matches = courses_by_title.get(course_label.casefold(), [])
        course = course_matches[0] if len(course_matches) == 1 else None
        if course is None:
            assignment.legacy_links_pending = True
        else:
            assignment.course_link_id = course.pk

        linked_batches = []
        unresolved_labels = []
        for label in batch_labels:
            batch_matches = list(
                batches_by_label.get(label.strip().casefold(), {}).values()
            )
            if len(batch_matches) != 1:
                unresolved_labels.append(label)
            else:
                linked_batches.append(batch_matches[0])

        assignment.legacy_links_pending |= not batch_labels or bool(unresolved_labels)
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
        if assignment.legacy_links_pending:
            pending_ids.append(assignment.pk)

    if unlinked_ids:
        print(
            "WARNING: assignments with blank course labels were left unlinked "
            "(no course, no batches). Assignment IDs: "
            + ", ".join(str(assignment_id) for assignment_id in sorted(unlinked_ids))
        )
    if pending_ids:
        print(
            "WARNING: assignments with unmatched legacy links need trainer repair. "
            "Assignment IDs: "
            + ", ".join(str(assignment_id) for assignment_id in sorted(set(pending_ids)))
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
