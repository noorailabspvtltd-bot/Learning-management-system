from io import BytesIO

from django.db import transaction
from django.http import HttpResponse
from django.utils import timezone
from openpyxl import Workbook
from rest_framework import status
from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.authentication import JWTAuthentication

from batches.models import Batch

from .models import Attendance, Session
from .permissions import (
    is_admin,
    is_student,
    is_trainer,
    require_admin_or_trainer,
    require_batch_access,
    student_profile_for,
)
from .serializers import (
    AttendanceRecordSerializer,
    BulkAttendanceSerializer,
    SessionSerializer,
)
from .services import attendance_report, dashboard_summary, month_date_range


class AttendanceAPIView(APIView):
    authentication_classes = [JWTAuthentication, SessionAuthentication]
    permission_classes = [IsAuthenticated]

    def selected_batch(self, request):
        batch_id = request.query_params.get("batch")
        if not batch_id:
            raise ValidationError({"batch": "This query parameter is required."})
        try:
            batch = Batch.objects.get(pk=batch_id)
        except (Batch.DoesNotExist, ValueError) as error:
            raise ValidationError({"batch": "Select a valid batch."}) from error
        require_batch_access(request.user, batch)
        return batch


class SessionListCreateView(AttendanceAPIView):
    def get(self, request):
        sessions = Session.objects.select_related("batch").all()
        batch_id = request.query_params.get("batch")
        month = request.query_params.get("month")
        if batch_id:
            try:
                batch = Batch.objects.get(pk=batch_id)
            except (Batch.DoesNotExist, ValueError) as error:
                raise ValidationError({"batch": "Select a valid batch."}) from error
            require_batch_access(request.user, batch)
            sessions = sessions.filter(batch=batch)
        elif is_student(request.user):
            student = student_profile_for(request.user)
            sessions = sessions.filter(batch__students=student)
        elif not (is_admin(request.user) or is_trainer(request.user)):
            raise PermissionDenied("Admin, trainer, or student access is required.")

        if month:
            start_date, end_date, _ = month_date_range(month)
            sessions = sessions.filter(session_date__range=(start_date, end_date))
        return Response(SessionSerializer(sessions, many=True).data)

    def post(self, request):
        require_admin_or_trainer(request.user)
        serializer = SessionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        session = serializer.save()
        return Response(
            SessionSerializer(session).data,
            status=status.HTTP_201_CREATED,
        )


class AttendanceDashboardView(AttendanceAPIView):
    def get(self, request):
        batch = self.selected_batch(request)
        result = dashboard_summary(request.user, batch, request.query_params.get("month"))
        return Response(result)


class AttendanceReportView(AttendanceAPIView):
    def get(self, request):
        batch = self.selected_batch(request)
        result = attendance_report(request.user, batch, request.query_params.get("month"))
        return Response(result)


class BulkAttendanceView(AttendanceAPIView):
    def post(self, request):
        require_admin_or_trainer(request.user)
        serializer = BulkAttendanceSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        session = serializer.validated_data["session"]
        records = serializer.validated_data["records"]

        with transaction.atomic():
            marked_at = timezone.now()
            Attendance.objects.bulk_create(
                [
                    Attendance(
                        session=session,
                        student_id=record["student"],
                        status=record["status"],
                        marked_at=marked_at,
                    )
                    for record in records
                ],
                update_conflicts=True,
                unique_fields=("session", "student"),
                update_fields=("status", "marked_at"),
            )
            saved_records = Attendance.objects.filter(
                session=session,
                student_id__in=[record["student"] for record in records],
            ).select_related("student")

        return Response(
            AttendanceRecordSerializer(saved_records, many=True).data,
            status=status.HTTP_200_OK,
        )


def safe_excel_text(value):
    text = str(value)
    return f"'{text}" if text.startswith(("=", "+", "-", "@")) else text


class AttendanceExportView(AttendanceAPIView):
    def get(self, request):
        require_admin_or_trainer(request.user)
        batch = self.selected_batch(request)
        report = attendance_report(request.user, batch, request.query_params.get("month"))

        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = "Attendance"
        worksheet.append(["Student", "Classes", "Present", "Absent", "Attendance %"])
        for student in report["students"]:
            worksheet.append(
                [
                    safe_excel_text(student["name"]),
                    student["classes"],
                    student["present"],
                    student["absent"],
                    student["attendance_percentage"],
                ]
            )
        worksheet.freeze_panes = "A2"
        worksheet.auto_filter.ref = worksheet.dimensions

        output = BytesIO()
        workbook.save(output)
        output.seek(0)
        response = HttpResponse(
            output.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = (
            f'attachment; filename="attendance-{batch.pk}-{report["month"]}.xlsx"'
        )
        return response
