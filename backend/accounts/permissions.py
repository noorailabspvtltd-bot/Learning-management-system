"""Reusable role permissions for DRF views.

Import a permission class and assign it to a view, for example:

    from rest_framework.views import APIView
    from accounts.permissions import IsTrainer

    class TrainerView(APIView):
        permission_classes = [IsTrainer]
"""

from rest_framework.permissions import BasePermission

from .utils import get_linked_student, get_linked_trainer, get_role


class IsAdmin(BasePermission):
    message = "Administrator access required."

    def has_permission(self, request, view):
        return get_role(getattr(request, "user", None)) == "ADMIN"


class IsTrainer(BasePermission):
    message = "Trainer access required."

    def has_permission(self, request, view):
        user = getattr(request, "user", None)
        return get_role(user) == "TRAINER" and get_linked_trainer(user) is not None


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
        return get_linked_trainer(request.user) is not None
