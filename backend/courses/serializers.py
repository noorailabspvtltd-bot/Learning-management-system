from django.utils import timezone
from rest_framework import serializers

from .models import PracticeCourse, Lesson, LessonProgress


class PracticeCourseSerializer(serializers.ModelSerializer):
    class Meta:
        model = PracticeCourse
        fields = "__all__"


class LessonSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lesson
        fields = "__all__"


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
        read_only_fields = [
            "id",
            "completed_at",
            "created_at",
            "updated_at"
        ]

    def create(self, validated_data):
        if validated_data.get("is_completed", False):
            validated_data["completed_at"] = timezone.now()
        return super().create(validated_data)

    def update(self, instance, validated_data):
        if "is_completed" in validated_data:
            if validated_data["is_completed"]:
                validated_data["completed_at"] = timezone.now()
            else:
                validated_data["completed_at"] = None

        return super().update(instance, validated_data)