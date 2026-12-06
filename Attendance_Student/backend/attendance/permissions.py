from rest_framework.exceptions import PermissionDenied
from rest_framework.permissions import BasePermission, IsAuthenticated

from .models import StudentProfile


class HasStudentProfile(IsAuthenticated):
    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        if not StudentProfile.objects.filter(user=request.user).exists():
            raise PermissionDenied("A student profile is required to view attendance.")
        return True
