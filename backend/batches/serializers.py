from rest_framework import serializers
from .models import Batch
from students.models import Student
from accounts.models import Trainer
from courses.models import PracticeCourse


MAX_BATCH_STUDENTS = 500


class BatchSerializer(serializers.ModelSerializer):
    course_name = serializers.CharField(source="course.title", read_only=True)
    trainer_name = serializers.CharField(source="trainer.name", read_only=True)
    course = serializers.PrimaryKeyRelatedField(
        queryset=PracticeCourse.objects.all(),
        required=False,
        allow_null=False,
    )
    trainer = serializers.PrimaryKeyRelatedField(
        queryset=Trainer.objects.all(),
        required=False,
        allow_null=False,
    )
    students = serializers.PrimaryKeyRelatedField(
        many=True,
        queryset=Student.objects.filter(is_active=True),
        required=False,
    )
    max_students = serializers.IntegerField(
        min_value=1,
        max_value=MAX_BATCH_STUDENTS,
        default=30,
        error_messages={
            "max_value": f"Capacity cannot exceed {MAX_BATCH_STUDENTS} students."
        },
    )

    class Meta:
        model = Batch
        fields = "__all__"

    def validate_status(self, value):
        creatable_statuses = {
            Batch.Status.PLANNED,
            Batch.Status.ONGOING,
        }
        if self.instance is None and value not in creatable_statuses:
            raise serializers.ValidationError(
                "New batches must have Planned or Ongoing status."
            )
        return value

    def validate_course(self, value):
        if value is None and self.instance is None:
            raise serializers.ValidationError("A course is required.")
        return value

    def validate_trainer(self, value):
        if value is None:
            if self.instance is None:
                raise serializers.ValidationError("A trainer is required.")
            return value
        if not value.is_active:
            raise serializers.ValidationError("The selected trainer profile is inactive.")
        if not value.user.is_active:
            raise serializers.ValidationError("The selected trainer account is inactive.")
        if not value.user.groups.filter(name="TRAINER").exists():
            raise serializers.ValidationError(
                "The selected user does not have the TRAINER role."
            )
        return value

    def validate(self, attrs):
        if self.instance is None:
            if "course" not in attrs or attrs["course"] is None:
                raise serializers.ValidationError(
                    {"course": "A course is required."}
                )
            if "trainer" not in attrs or attrs["trainer"] is None:
                raise serializers.ValidationError(
                    {"trainer": "A trainer is required."}
                )

        start_date = attrs.get("start_date")
        end_date = attrs.get("end_date")
        if self.instance is not None:
            start_date = start_date or self.instance.start_date
            end_date = end_date or self.instance.end_date

        if start_date is not None and end_date is not None and end_date < start_date:
            raise serializers.ValidationError(
                {"end_date": "End date must be on or after the start date."}
            )

        students = attrs.get("students")
        if students is None and self.instance is not None:
            student_count = self.instance.students.count()
        else:
            student_count = len(students or [])
        max_students = attrs.get(
            "max_students",
            self.instance.max_students if self.instance is not None else 30,
        )
        if student_count > max_students:
            raise serializers.ValidationError(
                {"students": "Batch roster cannot exceed its student capacity."}
            )

        if self.instance is not None and "status" in attrs:
            current_status = self.instance.status
            next_status = attrs["status"]
            allowed_transitions = {
                Batch.Status.PLANNED: {
                    Batch.Status.ONGOING,
                    Batch.Status.CANCELLED,
                },
                Batch.Status.ONGOING: {
                    Batch.Status.COMPLETED,
                    Batch.Status.CANCELLED,
                },
                Batch.Status.COMPLETED: set(),
                Batch.Status.CANCELLED: set(),
            }
            if next_status != current_status and next_status not in allowed_transitions.get(current_status, set()):
                raise serializers.ValidationError(
                    {
                        "status": (
                            f"A batch with status {current_status} cannot transition "
                            f"to {next_status}."
                        )
                    }
                )

        return attrs