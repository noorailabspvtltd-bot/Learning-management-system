from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.authentication import SessionAuthentication
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.response import Response
from rest_framework import status
from django.db import transaction
from .models import Batch
from .serializers import BatchSerializer
from .permissions import IsStaffOrTrainerReadOnly, IsStaffOrSuperuser
from students.models import Student
from accounts.utils import get_linked_trainer, get_role


class BatchViewSet(viewsets.ModelViewSet):
    queryset = Batch.objects.all().order_by("id")
    serializer_class = BatchSerializer
    authentication_classes = [SessionAuthentication, JWTAuthentication]

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if (
            user
            and user.is_authenticated
            and not (user.is_staff or user.is_superuser)
            and not user.groups.filter(name="ADMIN").exists()
            and not user.groups.filter(name="TRAINER").exists()
            and user.groups.filter(name="STUDENT").exists()
        ):
            queryset = queryset.filter(students__user=user)
        elif not user.is_staff and get_role(user) == "TRAINER":
            # Trainers see only their own batches (none without an active trainer record).
            trainer = get_linked_trainer(user)
            queryset = queryset.filter(trainer=trainer) if trainer else queryset.none()
        return queryset

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [IsStaffOrTrainerReadOnly()]
        return [IsStaffOrSuperuser()]

    permission_classes = [IsStaffOrSuperuser]

    def destroy(self, request, *args, **kwargs):
        batch = self.get_object()
        if batch.status == Batch.Status.ONGOING:
            return Response(
                {"detail": "Ongoing batches cannot be deleted. Cancel or complete the batch first."},
                status=status.HTTP_409_CONFLICT,
            )
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=["post"], url_path="enrol")
    def enrol(self, request, pk=None):
        student_id = request.data.get("student_id")
        if student_id is None:
            return Response(
                {"student_id": "This field is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            student = Student.objects.select_related("user").get(pk=student_id)
        except (Student.DoesNotExist, TypeError, ValueError):
            return Response(
                {"detail": "Student not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if not student.is_active:
            return Response(
                {"student": "Inactive students cannot be enrolled."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        with transaction.atomic():
            batch = Batch.objects.select_for_update().filter(pk=pk).first()
            if batch is None:
                return Response(
                    {"detail": "Batch not found."},
                    status=status.HTTP_404_NOT_FOUND,
                )
            if batch.status in (
                Batch.Status.COMPLETED,
                Batch.Status.CANCELLED,
            ):
                return Response(
                    {"detail": "Students cannot be enrolled in a completed or cancelled batch."},
                    status=status.HTTP_409_CONFLICT,
                )
            if batch.students.filter(pk=student.pk).exists():
                return Response(
                    {"detail": "Student is already enrolled in this batch."},
                    status=status.HTTP_409_CONFLICT,
                )
            if batch.students.count() >= batch.max_students:
                return Response(
                    {"detail": "Batch capacity has been reached."},
                    status=status.HTTP_409_CONFLICT,
                )
            batch.students.add(student)

        return Response(
            {
                "detail": "Student enrolled successfully.",
                "batch": batch.pk,
                "student": student.pk,
            },
            status=status.HTTP_200_OK,
        )

    @action(
        detail=True,
        methods=["delete"],
        url_path=r"students/(?P<student_id>[^/.]+)/remove",
    )
    def remove_student(self, request, pk=None, student_id=None):
        try:
            student = Student.objects.get(pk=student_id)
        except (Student.DoesNotExist, TypeError, ValueError):
            return Response(
                {"detail": "Student not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        with transaction.atomic():
            batch = Batch.objects.select_for_update().filter(pk=pk).first()
            if batch is None:
                return Response(
                    {"detail": "Batch not found."},
                    status=status.HTTP_404_NOT_FOUND,
                )
            if not batch.students.filter(pk=student.pk).exists():
                return Response(
                    {"detail": "Student is not enrolled in this batch."},
                    status=status.HTTP_404_NOT_FOUND,
                )
            batch.students.remove(student)

        return Response(
            {
                "detail": "Student removed from batch successfully.",
                "batch": batch.pk,
                "student": student.pk,
            },
            status=status.HTTP_200_OK,
        )