from rest_framework import serializers

from students.models import Student

from .models import AttendanceRecord


class AttendanceRecordSerializer(serializers.ModelSerializer):
    student_name = serializers.SerializerMethodField()
    marked_by_name = serializers.SerializerMethodField()

    class Meta:
        model = AttendanceRecord
        fields = (
            "id",
            "student",
            "student_name",
            "date",
            "status",
            "remarks",
            "marked_by",
            "marked_by_name",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("id", "marked_by", "created_at", "updated_at")

    def get_student_name(self, record):
        return f"{record.student.first_name} {record.student.last_name}".strip()

    def get_marked_by_name(self, record):
        if record.marked_by is None:
            return None
        return record.marked_by.get_full_name() or record.marked_by.username

    def validate_student(self, student):
        if not student.is_active:
            raise serializers.ValidationError("Inactive students cannot receive attendance.")
        return student


class BulkAttendanceMarkSerializer(serializers.Serializer):
    date = serializers.DateField()
    records = serializers.ListField(
        child=serializers.DictField(),
        allow_empty=False,
    )

    def validate_records(self, records):
        normalized = []
        student_ids = set()
        for item in records:
            try:
                student_id = int(item["student"])
                status = item["status"]
            except (KeyError, TypeError, ValueError):
                raise serializers.ValidationError(
                    "Each record requires student and status."
                )
            if status not in AttendanceRecord.Status.values:
                raise serializers.ValidationError("Status must be PRESENT or ABSENT.")
            if student_id in student_ids:
                raise serializers.ValidationError("Each student may appear only once.")
            if not Student.objects.filter(pk=student_id, is_active=True).exists():
                raise serializers.ValidationError(
                    f"Student {student_id} is not a valid active student."
                )
            student_ids.add(student_id)
            normalized.append(
                {
                    "student": student_id,
                    "status": status,
                    "remarks": str(item.get("remarks", "")),
                }
            )
        return normalized
