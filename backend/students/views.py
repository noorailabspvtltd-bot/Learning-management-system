from rest_framework import viewsets, filters
from rest_framework.permissions import SAFE_METHODS, BasePermission

from accounts.permissions import IsAdmin, IsAdminOrTrainer, IsStudent
from accounts.utils import get_role, get_linked_student, get_linked_trainer
from .models import Student
from .serializers import StudentSerializer


class StudentPermission(BasePermission):
    """Admins manage students; trainers and students can only read."""

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return (
                IsAdminOrTrainer().has_permission(request, view)
                or IsStudent().has_permission(request, view)
            )
        return IsAdmin().has_permission(request, view)


class StudentViewSet(viewsets.ModelViewSet):
    queryset = Student.objects.all().order_by("-created_at")
    serializer_class = StudentSerializer
    permission_classes = [StudentPermission]
    filter_backends = [filters.SearchFilter]
    search_fields = ["first_name", "last_name", "email"]

    def get_queryset(self):
        user = self.request.user
        queryset = super().get_queryset()
        role = get_role(user)

        if role == "ADMIN":
            return queryset

        if role == "TRAINER":
            trainer = get_linked_trainer(user)
            if trainer is None:
                return Student.objects.none()
            # Trainers only see students enrolled in their own batches.
            return queryset.filter(batches__trainer=trainer).distinct()

        if role == "STUDENT":
            student = get_linked_student(user)
            if student is None:
                return Student.objects.none()
            return queryset.filter(pk=student.pk)

        return Student.objects.none()
