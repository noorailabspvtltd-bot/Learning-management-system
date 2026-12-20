from rest_framework.permissions import BasePermission

from .utils import get_linked_student, get_role


class IsAdmin(BasePermission):
    message = "Administrator access required."

    def has_permission(self, request, view):
        return get_role(getattr(request, "user", None)) == "ADMIN"


class IsTrainer(BasePermission):
    message = "Trainer access required."

    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        if get_role(user) != "TRAINER":
            return False
        try:
            return bool(user.trainer_profile and user.trainer_profile.is_active)
        except AttributeError:
            return False


class IsStudent(BasePermission):
    message = "A linked active student account is required."

    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        return get_role(user) == "STUDENT" and get_linked_student(user) is not None


class IsAdminOrTrainer(BasePermission):
    message = "Administrator or trainer access required."

    def has_permission(self, request, view):
        role = get_role(getattr(request, "user", None))
        if role == "ADMIN":
            return True
        if role != "TRAINER":
            return False
        user = request.user
        try:
            return bool(user.trainer_profile and user.trainer_profile.is_active)
        except AttributeError:
            return False
