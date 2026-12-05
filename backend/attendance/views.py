from io import BytesIO

from django.http import HttpResponse
from django.utils import timezone
from openpyxl import Workbook
from rest_framework import status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Session, Attendance
from .permissions import AttendancePermission
from .serializers import AttendanceSerializer, SessionSerializer
from .services import attendance_report, dashboard_data, parse_month


class SessionViewSet(viewsets.ModelViewSet):
    queryset = Session.objects.select_related("batch", "created_by").all()
    serializer_class = SessionSerializer
    permission_classes = [AttendancePermission]

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    def get_queryset(self):
        queryset = super().get_queryset()
        batch_id = self.request.query_params.get("batch")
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

    @action(detail=False, methods=["post"], url_path="bulk")
    def bulk(self, request):
        session_id = request.data.get("session_id")
        records = request.data.get("records", [])
        if not session_id:
            batch_id = request.data.get("batch_id")
            session_date = request.data.get("date")
            if not batch_id or not session_date:
                return Response({"detail": "session_id or batch_id and date are required."}, status=status.HTTP_400_BAD_REQUEST)
            session, _ = Session.objects.get_or_create(
                batch_id=batch_id,
                date=session_date,
                defaults={"topic": request.data.get("topic", ""), "created_by": request.user},
            )
            session_id = session.id

        session = Session.objects.filter(id=session_id).first()
        if not session:
            return Response({"detail": "Attendance session not found."}, status=status.HTTP_404_NOT_FOUND)
        if not isinstance(records, list) or not records:
            return Response({"detail": "At least one attendance record is required."}, status=status.HTTP_400_BAD_REQUEST)

        valid_statuses = {choice for choice, _ in Attendance.Status.choices}
        saved = []
        for record in records:
            student_id = record.get("student_id")
            status_value = record.get("status")
            if not student_id or status_value not in valid_statuses:
                return Response({"detail": "Each record requires a valid student_id and status."}, status=status.HTTP_400_BAD_REQUEST)
            attendance, _ = Attendance.objects.update_or_create(
                session=session,
                student_id=student_id,
                defaults={"status": status_value},
            )
            saved.append(attendance)
        return Response(AttendanceSerializer(saved, many=True).data, status=status.HTTP_200_OK)


class AttendanceDashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        month = parse_month(request.query_params.get("month"))
        batch_id = request.query_params.get("batch")
        return Response(dashboard_data(month, batch_id))


class AttendanceReportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        month = parse_month(request.query_params.get("month"))
        batch_id = request.query_params.get("batch")
        return Response(attendance_report(month, batch_id))


class AttendanceBulkView(APIView):
    permission_classes = [AttendancePermission]

    def post(self, request):
        records = request.data.get("records", [])
        session_id = request.data.get("session_id")
        if not session_id:
            batch_id = request.data.get("batch_id")
            session_date = request.data.get("date")
            if not batch_id or not session_date:
                return Response({"detail": "session_id or batch_id and date are required."}, status=status.HTTP_400_BAD_REQUEST)
            session, _ = Session.objects.get_or_create(
                batch_id=batch_id,
                date=session_date,
                defaults={"topic": request.data.get("topic", ""), "created_by": request.user},
            )
            session_id = session.id

        session = Session.objects.filter(id=session_id).first()
        if not session:
            return Response({"detail": "Attendance session not found."}, status=status.HTTP_404_NOT_FOUND)
        if not isinstance(records, list) or not records:
            return Response({"detail": "At least one attendance record is required."}, status=status.HTTP_400_BAD_REQUEST)

        valid_statuses = {choice for choice, _ in Attendance.Status.choices}
        saved = []
        for record in records:
            student_id = record.get("student_id")
            status_value = record.get("status")
            if not student_id or status_value not in valid_statuses:
                return Response({"detail": "Each record requires a valid student_id and status."}, status=status.HTTP_400_BAD_REQUEST)
            attendance, _ = Attendance.objects.update_or_create(
                session=session,
                student_id=student_id,
                defaults={"status": status_value},
            )
            saved.append(attendance)
        return Response(AttendanceSerializer(saved, many=True).data)


class AttendanceExportView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        month = parse_month(request.query_params.get("month"))
        batch_id = request.query_params.get("batch")
        rows = attendance_report(month, batch_id)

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
