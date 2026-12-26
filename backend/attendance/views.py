from io import BytesIO

from django.http import HttpResponse
from openpyxl import Workbook
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Session, Attendance
from .permissions import AttendancePermission
from .serializers import AttendanceSerializer, MarkAttendanceSerializer, SessionSerializer
from .services import (
    attendance_report,
    batches_for,
    check_batch_access,
    dashboard_data,
    mark_attendance,
    parse_batch_id,
    parse_month,
)


def mark_response(request):
    """Shared by the two bulk endpoints below."""
    serializer = MarkAttendanceSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    saved = mark_attendance(request.user, serializer.validated_data)
    return Response(AttendanceSerializer(saved, many=True).data)


class SessionViewSet(viewsets.ModelViewSet):
    queryset = Session.objects.select_related("batch", "created_by").all()
    serializer_class = SessionSerializer
    permission_classes = [AttendancePermission]

    def perform_create(self, serializer):
        check_batch_access(self.request.user, serializer.validated_data["batch"].pk)
        serializer.save(created_by=self.request.user)

    def perform_update(self, serializer):
        # A session must not be moved into another trainer's batch either.
        if "batch" in serializer.validated_data:
            check_batch_access(self.request.user, serializer.validated_data["batch"].pk)
        serializer.save()

    def get_queryset(self):
        queryset = super().get_queryset().filter(batch__in=batches_for(self.request.user))
        batch_id = parse_batch_id(self.request.query_params.get("batch"))
        month = self.request.query_params.get("month")
        if batch_id:
            queryset = queryset.filter(batch_id=batch_id)
        if month:
            month_date = parse_month(month)
            queryset = queryset.filter(date__year=month_date.year, date__month=month_date.month)
        return queryset


class AttendanceViewSet(viewsets.ModelViewSet):
    queryset = Attendance.objects.select_related("session", "student").all()
    serializer_class = AttendanceSerializer
    permission_classes = [AttendancePermission]

    def get_queryset(self):
        return super().get_queryset().filter(session__batch__in=batches_for(self.request.user))

    def perform_create(self, serializer):
        self._save(serializer)

    def perform_update(self, serializer):
        self._save(serializer)

    def _save(self, serializer):
        if "session" in serializer.validated_data:
            check_batch_access(self.request.user, serializer.validated_data["session"].batch_id)
        serializer.save()

    @action(detail=False, methods=["post"], url_path="bulk")
    def bulk(self, request):
        return mark_response(request)


def report_filters(request):
    """The month, the user's batches and the chosen batch. Another trainer's batch is a 403."""
    month = parse_month(request.query_params.get("month"))
    batch_id = parse_batch_id(request.query_params.get("batch"))
    if batch_id:
        check_batch_access(request.user, batch_id)
    return month, batches_for(request.user), batch_id


class AttendanceDashboardView(APIView):
    permission_classes = [AttendancePermission]

    def get(self, request):
        return Response(dashboard_data(*report_filters(request)))


class AttendanceReportView(APIView):
    permission_classes = [AttendancePermission]

    def get(self, request):
        return Response(attendance_report(*report_filters(request)))


class AttendanceBulkView(APIView):
    permission_classes = [AttendancePermission]

    def post(self, request):
        return mark_response(request)


class AttendanceExportView(APIView):
    permission_classes = [AttendancePermission]

    def get(self, request):
        month, batches, batch_id = report_filters(request)
        rows = attendance_report(month, batches, batch_id)

        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Attendance"
        sheet.append(["Student ID", "Student Name", "Classes", "Present", "Attendance %", "Trend %"])
        for row in rows:
            sheet.append([
                row["id"],
                row["name"],
                row["classes"],
                row["present"],
                row["percentage"],
                "" if row["trend"] is None else row["trend"],
            ])

        output = BytesIO()
        workbook.save(output)
        response = HttpResponse(
            output.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        filename = f"attendance-{month.strftime('%Y-%m')}.xlsx"
        response["Content-Disposition"] = f'attachment; filename="{filename}"'
        return response
