from django.db import migrations


ROLE_NAMES = ("ADMIN", "TRAINER", "STUDENT")


def create_role_groups(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    database_alias = schema_editor.connection.alias
    for role_name in ROLE_NAMES:
        Group.objects.using(database_alias).get_or_create(name=role_name)


def remove_role_groups(apps, schema_editor):
    """Reversing this migration deletes these groups and may discard memberships."""
    Group = apps.get_model("auth", "Group")
    database_alias = schema_editor.connection.alias
    Group.objects.using(database_alias).filter(name__in=ROLE_NAMES).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("accounts", "0001_initial"),
        ("auth", "0012_alter_user_first_name_max_length"),
    ]

    operations = [
        migrations.RunPython(create_role_groups, remove_role_groups),
    ]
