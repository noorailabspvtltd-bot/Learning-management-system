from rest_framework import serializers

from .models import Attendance, Session


class SessionSerializer(serializers.ModelSerializer):
    batch_name = serializers.CharField(source="batch.name", read_only=True)
    batch_code = serializers.CharField(source="batch.batch_code", read_only=True)

    class Meta:
        model = Session
        fields = ("id", "batch", "batch_name", "batch_code", "title", "session_date", "created_at")
        read_only_fields = ("id", "created_at")


class AttendanceRecordSerializer(serializers.ModelSerializer):
    student_name = serializers.SerializerMethodField()

    class Meta:
        model = Attendance
        fields = ("id", "session", "student", "student_name", "status", "marked_at")
        read_only_fields = ("id", "marked_at")

    def get_student_name(self, attendance):
        return f"{attendance.student.first_name} {attendance.student.last_name}".strip()


class AttendanceMarkInputSerializer(serializers.Serializer):
    student = serializers.IntegerField(min_value=1)
    status = serializers.ChoiceField(choices=Attendance.Status.choices)


class BulkAttendanceSerializer(serializers.Serializer):
    session = serializers.PrimaryKeyRelatedField(queryset=Session.objects.all())
    records = AttendanceMarkInputSerializer(many=True)

    def validate_records(self, records):
        student_ids = [record["student"] for record in records]
        if len(student_ids) != len(set(student_ids)):
            raise serializers.ValidationError("Each student may appear only once.")
        return records

    def validate(self, attrs):
        session = attrs["session"]
        roster_ids = set(
            session.batch.students.filter(is_active=True).values_list("id", flat=True)
        )
        submitted_ids = {record["student"] for record in attrs["records"]}
        if submitted_ids != roster_ids:
            raise serializers.ValidationError(
                {
                    "records": (
                        "Submit exactly one status for every active student in the "
                        "session batch."
                    )
                }
            )
        return attrs
