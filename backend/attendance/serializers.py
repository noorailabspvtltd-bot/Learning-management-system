from rest_framework import serializers
from batches.models import Batch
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


class MarkRecordSerializer(serializers.Serializer):
    student_id = serializers.IntegerField()
    status = serializers.ChoiceField(choices=Attendance.Status.choices)


class MarkAttendanceSerializer(serializers.Serializer):
    """Input of the bulk endpoint: a session, or a batch and date, plus one record per student."""

    session_id = serializers.IntegerField(required=False, allow_null=True)
    batch_id = serializers.IntegerField(required=False, allow_null=True)
    date = serializers.DateField(required=False, allow_null=True)
    topic = serializers.CharField(required=False, allow_null=True, allow_blank=True, max_length=200)
    records = MarkRecordSerializer(many=True, allow_empty=False)

    def validate(self, attrs):
        if not attrs.get("session_id") and not (attrs.get("batch_id") and attrs.get("date")):
            raise serializers.ValidationError({"detail": "session_id or batch_id and date are required."})
        return attrs


class StudentBatchAttendanceSerializer(serializers.ModelSerializer):
    code = serializers.CharField(source="batch_code", read_only=True)
    total_classes = serializers.IntegerField(read_only=True)
    present_count = serializers.IntegerField(read_only=True)
    late_count = serializers.IntegerField(read_only=True)
    absent_count = serializers.IntegerField(read_only=True)
    attendance_percentage = serializers.SerializerMethodField()

    def get_attendance_percentage(self, batch):
        if not batch.total_classes:
            return 0
        return round(batch.present_count * 100 / batch.total_classes, 1)

    class Meta:
        model = Batch
        fields = [
            "id", "name", "code", "total_classes", "present_count",
            "late_count", "absent_count", "attendance_percentage",
        ]


class StudentAttendanceRecordSerializer(serializers.ModelSerializer):
    date = serializers.DateField(source="session.date", read_only=True)
    status = serializers.SerializerMethodField()
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    remarks = serializers.SerializerMethodField()
    session_name = serializers.SerializerMethodField()
    course_name = serializers.CharField(source="session.batch.name", read_only=True)
    course_code = serializers.CharField(source="session.batch.batch_code", read_only=True)
    starts_at = serializers.SerializerMethodField()
    ends_at = serializers.SerializerMethodField()
    duration_minutes = serializers.SerializerMethodField()
    created_at = serializers.DateTimeField(source="recorded_at", read_only=True)

    class Meta:
        model = Attendance
        fields = [
            "id", "date", "status", "status_display", "remarks",
            "session", "session_name", "course_name", "course_code",
            "starts_at", "ends_at", "duration_minutes", "created_at",
        ]

    def get_status(self, attendance):
        return attendance.status.lower()

    def get_remarks(self, attendance):
        return ""

    def get_session_name(self, attendance):
        return attendance.session.topic or attendance.session.batch.name

    def get_starts_at(self, attendance):
        return None

    def get_ends_at(self, attendance):
        return None

    def get_duration_minutes(self, attendance):
        return 0
