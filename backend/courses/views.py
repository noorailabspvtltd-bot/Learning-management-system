
from rest_framework import viewsets
from rest_framework.permissions import SAFE_METHODS, BasePermission, IsAuthenticated

from accounts.permissions import IsAdmin, IsAdminOrTrainer, IsStudent
from accounts.utils import get_linked_student
from .models import PracticeCourse, Lesson, LessonProgress
from .serializers import (
    PracticeCourseSerializer,
    LessonSerializer,
    LessonProgressSerializer,
)


class CoursePermission(BasePermission):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return (
                IsAdmin().has_permission(request, view)
                or IsAdminOrTrainer().has_permission(request, view)
                or IsStudent().has_permission(request, view)
            )
        return IsAdmin().has_permission(request, view)


class LessonPermission(BasePermission):
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return (
                IsAdminOrTrainer().has_permission(request, view)
                or IsStudent().has_permission(request, view)
            )
        return IsAdminOrTrainer().has_permission(request, view)


class ProgressPermission(BasePermission):
    def has_permission(self, request, view):
        return (
            IsAdmin().has_permission(request, view)
            or IsStudent().has_permission(request, view)
        )


class PracticeCourseViewSet(viewsets.ModelViewSet):
    queryset = PracticeCourse.objects.all().order_by("-created_at")
    serializer_class = PracticeCourseSerializer
    permission_classes = [CoursePermission]

    def get_queryset(self):
        queryset = super().get_queryset()

        # Students only see published courses of their own batches
        # (anything else opens as 404).
        if IsStudent().has_permission(self.request, self):
            student = get_linked_student(self.request.user)
            return queryset.filter(
                is_published=True, batches__students=student
            ).distinct()

        return queryset


class LessonViewSet(viewsets.ModelViewSet):
    queryset = Lesson.objects.all().order_by("-created_at")
    serializer_class = LessonSerializer
    permission_classes = [LessonPermission]

    def get_queryset(self):
        queryset = super().get_queryset()

        if IsStudent().has_permission(self.request, self):
            student = get_linked_student(self.request.user)
            return queryset.filter(
                course__is_published=True, course__batches__students=student
            ).distinct()

        return queryset


class LessonProgressViewSet(viewsets.ModelViewSet):
    queryset = LessonProgress.objects.all().order_by("-created_at")
    serializer_class = LessonProgressSerializer
    permission_classes = [ProgressPermission]

    def get_queryset(self):
        queryset = super().get_queryset()

        if IsStudent().has_permission(self.request, self):
            student = get_linked_student(self.request.user)
            return queryset.filter(student=student)

        return queryset

    def perform_create(self, serializer):
        if IsStudent().has_permission(self.request, self):
            serializer.save(student=get_linked_student(self.request.user))
        else:
            serializer.save()
