from rest_framework import viewsets
from .models import PracticeCourse, Lesson, LessonProgress
from .serializers import (
    PracticeCourseSerializer,
    LessonSerializer,
    LessonProgressSerializer
)


class PracticeCourseViewSet(viewsets.ModelViewSet):
    queryset = PracticeCourse.objects.all().order_by("-created_at")
    serializer_class = PracticeCourseSerializer


class LessonViewSet(viewsets.ModelViewSet):
    queryset = Lesson.objects.all().order_by("-created_at")
    serializer_class = LessonSerializer


class LessonProgressViewSet(viewsets.ModelViewSet):
    queryset = LessonProgress.objects.all().order_by("-created_at")
    serializer_class = LessonProgressSerializer