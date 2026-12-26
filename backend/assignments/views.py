from django.db.models import Prefetch
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import SAFE_METHODS, BasePermission
from rest_framework.response import Response

from accounts.permissions import IsAdminOrTrainer, IsStudent
from accounts.utils import get_linked_student, get_linked_trainer, get_role
from .models import Assignment, AssignmentAttachment, AssignmentSubmission
from .serializers import AssignmentSerializer, AssignmentSubmissionSerializer


class AssignmentPermission(BasePermission):
    """
    Everyone with a role can read. Only students submit work.
    Only admins and trainers create, edit, close, delete and grade.
    Which assignments each person can reach is limited in get_queryset.
    """

    def has_permission(self, request, view):
        is_staff = IsAdminOrTrainer().has_permission(request, view)
        is_student = IsStudent().has_permission(request, view)
        if request.method in SAFE_METHODS:
            return is_staff or is_student
        if getattr(view, "action", None) == "submissions":
            return is_student
        return is_staff


class AssignmentViewSet(viewsets.ModelViewSet):
    queryset = (
        Assignment.objects.select_related("course")
        .prefetch_related("attachments", "submissions", "batches")
    )
    serializer_class = AssignmentSerializer
    permission_classes = [AssignmentPermission]

    def get_queryset(self):
        user = self.request.user
        queryset = super().get_queryset()
        role = get_role(user)

        if role == "ADMIN":
            return queryset

        if role == "TRAINER":
            trainer = get_linked_trainer(user)
            if trainer is None:
                return Assignment.objects.none()
            # Trainers only reach assignments given to their own batches.
            return queryset.filter(batches__trainer=trainer).distinct()

        if role == "STUDENT":
            student = get_linked_student(user)
            if student is None:
                return Assignment.objects.none()
            # Students see published or closed work for their batches,
            # and only their own submission (never classmates').
            return (
                queryset.filter(batches__students=student)
                .exclude(status=Assignment.Status.DRAFT)
                .distinct()
                .prefetch_related(None)
                .prefetch_related(
                    "attachments",
                    "batches",
                    Prefetch(
                        "submissions",
                        queryset=AssignmentSubmission.objects.filter(student=student),
                    )
                )
            )

        return Assignment.objects.none()

    def perform_create(self, serializer):
        assignment = serializer.save()
        self._save_attachments(assignment)

    def perform_update(self, serializer):
        assignment = serializer.save()
        self._save_attachments(assignment)

    def _save_attachments(self, assignment):
        for upload in self.request.FILES.getlist("attachments"):
            AssignmentAttachment.objects.create(
                assignment=assignment,
                file=upload,
                name=upload.name,
            )

    @action(detail=True, methods=["post"], url_path="close")
    def close(self, request, pk=None):
        assignment = self.get_object()
        if assignment.status != Assignment.Status.PUBLISHED:
            return Response(
                {"detail": "Only published assignments can be closed."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        assignment.status = Assignment.Status.CLOSED
        assignment.save(update_fields=["status"])
        return Response(AssignmentSerializer(assignment, context={"request": request}).data)

    @action(detail=True, methods=["get", "post"], url_path="submissions")
    def submissions(self, request, pk=None):
        assignment = self.get_object()
        if request.method == "GET":
            submissions = assignment.submissions.select_related("student")
            if get_role(request.user) == "STUDENT":
                submissions = submissions.filter(student=get_linked_student(request.user))
            return Response([
                AssignmentSubmissionSerializer(item, context={"request": request}).data
                for item in submissions
            ])

        # Work is always submitted as the logged-in student. Any "student"
        # value sent by the browser is ignored.
        student = get_linked_student(request.user)
        upload = request.FILES.get("file")
        if not upload:
            return Response(
                {"detail": "A file is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if assignment.status != Assignment.Status.PUBLISHED:
            return Response(
                {"detail": "This assignment is not open for submissions."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not assignment.batches.filter(students=student).exists():
            return Response(
                {"detail": "Student is not enrolled in an assigned batch."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        submission, _ = AssignmentSubmission.objects.update_or_create(
            assignment=assignment,
            student=student,
            defaults={"file": upload, "status": AssignmentSubmission.Status.SUBMITTED},
        )
        submission.marks = None
        submission.feedback = ""
        submission.save(update_fields=["marks", "feedback"])
        return Response(
            AssignmentSubmissionSerializer(submission, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )

    @action(
        detail=True,
        methods=["patch"],
        url_path=r"submissions/(?P<submission_id>[^/.]+)/grade",
    )
    def grade(self, request, pk=None, submission_id=None):
        assignment = self.get_object()
        try:
            submission = assignment.submissions.select_related("student").get(
                pk=submission_id
            )
        except AssignmentSubmission.DoesNotExist:
            return Response(
                {"detail": "Submission not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        marks = request.data.get("marks")
        feedback = request.data.get("feedback", "")
        try:
            marks = float(marks)
        except (TypeError, ValueError):
            return Response(
                {"marks": "Enter a valid mark."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if marks < 0 or marks > assignment.max_marks:
            return Response(
                {"marks": f"Marks must be between 0 and {assignment.max_marks}."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        submission.marks = marks
        submission.feedback = str(feedback).strip()
        submission.status = AssignmentSubmission.Status.GRADED
        submission.save(update_fields=["marks", "feedback", "status"])
        return Response(
            AssignmentSubmissionSerializer(submission, context={"request": request}).data
        )
