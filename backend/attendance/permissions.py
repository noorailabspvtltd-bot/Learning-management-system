from rest_framework.permissions import BasePermission, SAFE_METHODS

from .models import StudentPortalProfile


class AttendancePermission(BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            return True
        return request.user.is_staff or request.user.is_superuser


class HasStudentPortalProfile(BasePermission):
    message = "A linked student profile is required to view attendance."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and StudentPortalProfile.objects.filter(
                user=request.user,
                student__is_active=True,
            ).exists()
        )
