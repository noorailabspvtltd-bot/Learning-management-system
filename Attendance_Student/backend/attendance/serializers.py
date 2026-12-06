from rest_framework import serializers

from .models import AttendanceRecord, ClassSession, Course


class MonthQuerySerializer(serializers.Serializer):
    year = serializers.IntegerField(min_value=2000, max_value=2100)
    month = serializers.IntegerField(min_value=1, max_value=12)


class AttendanceRecordSerializer(serializers.ModelSerializer):
    session_name = serializers.CharField(source="session.name", read_only=True)
    course_name = serializers.CharField(source="session.course.name", read_only=True)
    course_code = serializers.CharField(source="session.course.code", read_only=True)
    starts_at = serializers.TimeField(source="session.starts_at", read_only=True)
    ends_at = serializers.TimeField(source="session.ends_at", read_only=True)
    duration_minutes = serializers.IntegerField(
        source="session.duration_minutes", read_only=True
    )
    status_display = serializers.CharField(source="get_status_display", read_only=True)

    class Meta:
        model = AttendanceRecord
        fields = [
            "id", "date", "status", "status_display", "remarks",
            "session", "session_name", "course_name", "course_code",
            "starts_at", "ends_at", "duration_minutes", "created_at",
        ]


class CourseAttendanceSerializer(serializers.ModelSerializer):
    total_classes = serializers.IntegerField(read_only=True)
    present_count = serializers.IntegerField(read_only=True)
    late_count = serializers.IntegerField(read_only=True)
    absent_count = serializers.IntegerField(read_only=True)
    attendance_percentage = serializers.SerializerMethodField()

    def get_attendance_percentage(self, course):
        if not course.total_classes:
            return 0
        return round(course.present_count * 100 / course.total_classes, 1)

    class Meta:
        model = Course
        fields = [
            "id", "name", "code", "total_classes", "present_count",
            "late_count", "absent_count", "attendance_percentage",
        ]


class ClassSessionSerializer(serializers.ModelSerializer):
    course_name = serializers.CharField(source="course.name", read_only=True)
    course_code = serializers.CharField(source="course.code", read_only=True)
    duration_minutes = serializers.IntegerField(read_only=True)

    class Meta:
        model = ClassSession
        fields = [
            "id", "name", "course_name", "course_code", "date",
            "starts_at", "ends_at", "duration_minutes",
        ]
