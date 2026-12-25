from django.utils import timezone
from rest_framework import serializers

from accounts.permissions import IsStudent
from students.models import Student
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
    student = serializers.PrimaryKeyRelatedField(
        queryset=Student.objects.filter(is_active=True),
        required=False,
    )

    class Meta:
        model = LessonProgress
        fields = [
            "id",
            "student",
            "lesson",
            "is_completed",
            "completed_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "completed_at",
            "created_at",
            "updated_at",
        ]

    def get_fields(self):
        fields = super().get_fields()
        request = self.context.get("request")

        if request and IsStudent().has_permission(request, None):
            fields["student"].read_only = True

        return fields

    def validate(self, attrs):
        request = self.context.get("request")

        if request and IsStudent().has_permission(request, None):
            lesson = attrs.get("lesson")
            if lesson is None and self.instance:
                lesson = self.instance.lesson

            if lesson and not lesson.course.is_published:
                raise serializers.ValidationError(
                    {"lesson": "Progress cannot be created for an unpublished course."}
                )

        return attrs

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
