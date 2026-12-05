from rest_framework.exceptions import PermissionDenied

from students.models import Student


ADMIN_GROUP = "ADMIN"
TRAINER_GROUP = "TRAINER"
STUDENT_GROUP = "STUDENT"


def is_admin(user):
    return bool(
        user.is_authenticated
        and (
            user.is_staff
            or user.is_superuser
            or user.groups.filter(name=ADMIN_GROUP).exists()
        )
    )


def is_trainer(user):
    return bool(
        user.is_authenticated
        and user.groups.filter(name=TRAINER_GROUP).exists()
    )


def is_student(user):
    return bool(
        user.is_authenticated
        and user.groups.filter(name=STUDENT_GROUP).exists()
    )


def require_admin_or_trainer(user):
    if not (is_admin(user) or is_trainer(user)):
        raise PermissionDenied("Staff or admin access is required.")


def require_staff(user):
    if not (user.is_authenticated and (user.is_staff or user.is_superuser or is_admin(user))):
        raise PermissionDenied("Staff access is required.")


def student_profile_for(user):
    if not is_student(user):
        return None
    student = Student.objects.filter(user=user).first()
    if student is None:
        raise PermissionDenied("This account is not linked to a student profile.")
    return student


def require_batch_access(user, batch):
    if is_admin(user) or is_trainer(user):
        return None
    student = student_profile_for(user)
    if student is None or not student.batches.filter(pk=batch.pk).exists():
        raise PermissionDenied("You do not have access to this batch.")
    return student
