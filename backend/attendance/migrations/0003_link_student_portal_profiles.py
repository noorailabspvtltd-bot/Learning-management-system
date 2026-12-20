from django.db import migrations


def copy_portal_links(apps, schema_editor):
    Student = apps.get_model("students", "Student")
    StudentPortalProfile = apps.get_model("attendance", "StudentPortalProfile")
    database_alias = schema_editor.connection.alias

    for profile in StudentPortalProfile.objects.using(database_alias).select_related("student", "user"):
        student = profile.student
        if student.user_id is not None:
            continue
        if Student.objects.using(database_alias).filter(user_id=profile.user_id).exists():
            continue
        student.user_id = profile.user_id
        student.save(using=database_alias, update_fields=["user"])


class Migration(migrations.Migration):
    dependencies = [
        ("attendance", "0002_student_portal_profile"),
        ("students", "0002_student_user"),
    ]

    operations = [
        migrations.RunPython(copy_portal_links, migrations.RunPython.noop),
    ]
