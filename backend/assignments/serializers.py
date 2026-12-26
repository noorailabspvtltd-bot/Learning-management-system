from rest_framework import serializers
from django.utils import timezone

from accounts.utils import get_linked_trainer, get_role
from batches.models import Batch
from .models import Assignment, AssignmentAttachment, AssignmentSubmission


class AssignmentAttachmentSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()

    class Meta:
        model = AssignmentAttachment
        fields = ["id", "name", "url"]

    def get_url(self, obj):
        request = self.context.get("request")
        return request.build_absolute_uri(obj.file.url) if request else obj.file.url


class AssignmentSubmissionSerializer(serializers.ModelSerializer):
    studentId = serializers.IntegerField(source="student.id", read_only=True)
    studentName = serializers.SerializerMethodField()
    fileName = serializers.SerializerMethodField()
    fileUrl = serializers.SerializerMethodField()
    submittedAt = serializers.DateTimeField(source="submitted_at", read_only=True)

    class Meta:
        model = AssignmentSubmission
        fields = [
            "id",
            "studentId",
            "studentName",
            "fileName",
            "fileUrl",
            "submittedAt",
            "status",
            "marks",
            "feedback",
        ]

    def get_studentName(self, obj):
        return f"{obj.student.first_name} {obj.student.last_name}".strip()

    def get_fileName(self, obj):
        return obj.file.name.rsplit("/", 1)[-1]

    def get_fileUrl(self, obj):
        request = self.context.get("request")
        return request.build_absolute_uri(obj.file.url) if request else obj.file.url


class AssignmentSerializer(serializers.ModelSerializer):
    attachments = AssignmentAttachmentSerializer(many=True, read_only=True)
    submissions = AssignmentSubmissionSerializer(many=True, read_only=True)
    course_name = serializers.SerializerMethodField()
    batch_names = serializers.SerializerMethodField()
    total_students = serializers.IntegerField(read_only=True)
    legacy_links_pending = serializers.BooleanField(read_only=True)
    batches = serializers.PrimaryKeyRelatedField(
        many=True, queryset=Batch.objects.all()
    )
    posting_date = serializers.DateTimeField()
    due_date = serializers.DateTimeField()

    class Meta:
        model = Assignment
        fields = [
            "id",
            "title",
            "description",
            "instructions",
            "course",
            "course_name",
            "batches",
            "batch_names",
            "posting_date",
            "due_date",
            "max_marks",
            "status",
            "attachments",
            "total_students",
            "legacy_links_pending",
            "submissions",
        ]
        read_only_fields = ["id", "submissions", "created_at", "updated_at"]

    def validate(self, attrs):
        course = attrs.get("course", getattr(self.instance, "course", None))
        batches = attrs.get("batches")
        if batches is None and self.instance:
            batches = self.instance.batches.all()
        if self.instance is None and course is None:
            raise serializers.ValidationError(
                {"course": "Select a course for this assignment."}
            )
        if self.instance is None and not batches:
            raise serializers.ValidationError(
                {"batches": "Select at least one batch for this assignment."}
            )
        if batches and any(batch.status == Batch.Status.CANCELLED for batch in batches):
            raise serializers.ValidationError(
                {"batches": "Assignments cannot be linked to cancelled batches."}
            )
        if attrs.get("due_date") and attrs.get("posting_date"):
            if attrs["due_date"] <= attrs["posting_date"]:
                raise serializers.ValidationError(
                    {"due_date": "The due date must be after the posting date."}
                )
        return attrs

    def update(self, instance, validated_data):
        links_provided = "course" in validated_data and "batches" in validated_data
        assignment = super().update(instance, validated_data)
        if (
            links_provided
            and assignment.legacy_links_pending
            and assignment.course_id
            and assignment.batches.exists()
        ):
            assignment.legacy_links_pending = False
            assignment.save(update_fields=["legacy_links_pending"])
        return assignment

    def validate_batches(self, value):
        # Trainers can only give assignments to their own batches.
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if get_role(user) == "TRAINER":
            trainer = get_linked_trainer(user)
            if any(batch.trainer_id != getattr(trainer, "id", None) for batch in value):
                raise serializers.ValidationError(
                    "You can only choose your own batches."
                )
        return value

    def get_batch_names(self, obj):
        return list(obj.batches.values_list("name", flat=True))

    def get_course_name(self, obj):
        return obj.course.title if obj.course_id else None

    def validate_due_date(self, value):
        is_new = self.instance is None
        changed = not is_new and value != self.instance.due_date
        if (is_new or changed) and value < timezone.now():
            raise serializers.ValidationError("Due date cannot be in the past.")
        return value

    def validate_max_marks(self, value):
        if value <= 0:
            raise serializers.ValidationError(
                "Maximum marks must be greater than 0."
            )
        return value
