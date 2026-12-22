from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response

from students.models import Student
from .models import Assignment, AssignmentAttachment, AssignmentSubmission
from .serializers import AssignmentSerializer, AssignmentSubmissionSerializer


class AssignmentViewSet(viewsets.ModelViewSet):
    queryset = (
        Assignment.objects.select_related("course")
        .prefetch_related("attachments", "submissions", "batches")
    )
    serializer_class = AssignmentSerializer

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
            return Response([
                AssignmentSubmissionSerializer(item, context={"request": request}).data
                for item in assignment.submissions.select_related("student")
            ])

        student_id = request.data.get("student")
        upload = request.FILES.get("file")
        if not student_id or not upload:
            return Response(
                {"detail": "Student and file are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if assignment.status != Assignment.Status.PUBLISHED:
            return Response(
                {"detail": "This assignment is not open for submissions."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            student = Student.objects.get(pk=student_id)
        except Student.DoesNotExist:
            return Response(
                {"detail": "Student not found."}, status=status.HTTP_404_NOT_FOUND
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
