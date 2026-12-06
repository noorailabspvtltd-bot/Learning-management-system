from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsStaffOrSuperuser(BasePermission):
    message = "Staff access is required to manage this resource."

    def has_permission(self, request, view):
        user = request.user
        return bool(
            user
            and user.is_authenticated
            and (
                user.is_staff
                or user.is_superuser
                or user.groups.filter(name="ADMIN").exists()
            )
        )


class IsStaffOrTrainerReadOnly(IsStaffOrSuperuser):
    message = "Staff, trainer, or student access is required to view batches."

    def has_permission(self, request, view):
        if super().has_permission(request, view):
            return True
        user = request.user
        return bool(
            request.method in SAFE_METHODS
            and user
            and user.is_authenticated
            and (
                user.groups.filter(name="TRAINER").exists()
                or user.groups.filter(name="STUDENT").exists()
            )
        )
