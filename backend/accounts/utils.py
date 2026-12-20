from django.contrib.auth.models import AnonymousUser

from accounts.models import Trainer
from students.models import Student


def get_role(user):
    if not user or isinstance(user, AnonymousUser) or not getattr(user, "is_authenticated", False):
        return None
    if not getattr(user, "is_active", False):
        return None
    if getattr(user, "is_superuser", False):
        return "ADMIN"

    group_names = set(user.groups.values_list("name", flat=True))
    if "ADMIN" in group_names:
        return "ADMIN"
    if "TRAINER" in group_names:
        return "TRAINER"
    if "STUDENT" in group_names:
        return "STUDENT"
    return None


def get_linked_student(user):
    if not user or not getattr(user, "is_authenticated", False) or not getattr(user, "is_active", False):
        return None
    try:
        student = user.student_profile
    except (Student.DoesNotExist, AttributeError):
        return None
    return student if student.is_active else None


def get_linked_trainer(user):
    if not user or isinstance(user, AnonymousUser):
        return None
    if not getattr(user, "is_authenticated", False) or not getattr(user, "is_active", False):
        return None
    try:
        trainer = user.trainer_profile
    except (Trainer.DoesNotExist, AttributeError):
        return None
    return trainer if trainer.is_active else None
