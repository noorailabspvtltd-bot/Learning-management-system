from rest_framework import serializers
from .models import Session, Attendance


class SessionSerializer(serializers.ModelSerializer):
    created_by_name = serializers.SerializerMethodField()

    class Meta:
        model = Session
        fields = ["id", "batch", "date", "topic", "created_by", "created_by_name", "created_at"]
        read_only_fields = ["created_by", "created_at", "created_by_name"]

    def get_created_by_name(self, obj):
        if not obj.created_by:
            return None
        return obj.created_by.get_full_name() or obj.created_by.username


class AttendanceSerializer(serializers.ModelSerializer):
    student_name = serializers.SerializerMethodField()

    class Meta:
        model = Attendance
        fields = ["id", "session", "student", "student_name", "status", "recorded_at"]
        read_only_fields = ["recorded_at", "student_name"]

    def get_student_name(self, obj):
        return f"{obj.student.first_name} {obj.student.last_name}".strip()
