from rest_framework import serializers
from .models import PracticeCourse, Lesson, LessonProgress


class PracticeCourseSerializer(serializers.ModelSerializer):
    class Meta:
        model = PracticeCourse
        fields = [
            "id",
            "title",
            "description",
            "is_published",
            "created_at"
        ]
        read_only_fields = ["id", "created_at"]


class LessonSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lesson
        fields = [
            "id",
            "course",
            "title",
            "description",
            "content",
            "created_at"
        ]
        read_only_fields = ["id", "created_at"]


class LessonProgressSerializer(serializers.ModelSerializer):
    class Meta:
        model = LessonProgress
        fields = [
            "id",
            "student",
            "lesson",
            "is_completed",
            "completed_at",
            "created_at",
            "updated_at"
        ]
        read_only_fields = ["id", "created_at", "updated_at"]