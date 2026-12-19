import calendar
import csv
import io
from datetime import date

from django.contrib.auth import authenticate, login, logout
from django.http import HttpResponse
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.utils.timezone import localdate
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from openpyxl import Workbook
from rest_framework import generics, status, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Attendance, StudentPortalProfile
from .pagination import AttendancePagination
from .permissions import HasStudentPortalProfile
from .serializers import (
    StudentAttendanceRecordSerializer,
    StudentBatchAttendanceSerializer,
)
from .student_services import (
    batch_attendance,
    completed_records,
    completed_sessions,
    filter_student_records,
    month_range,
    monthly_counts,
    student_for_user,
    student_records,
    student_sessions,
)


class StudentCsrfTokenView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @method_decorator(ensure_csrf_cookie)
    def get(self, request):
        return Response({"csrfToken": get_token(request)})


class StudentSessionLoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @method_decorator(csrf_protect)
    def post(self, request):
        username = request.data.get("username", "")
        password = request.data.get("password", "")
        if not isinstance(username, str) or not isinstance(password, str):
            return Response(
                {"detail": "Username and password must be strings."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user = authenticate(request, username=username, password=password)
        if user is None:
            return Response(
                {"detail": "Invalid username or password."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not StudentPortalProfile.objects.filter(
            user=user,
            student__is_active=True,
        ).exists():
            return Response(
                {"detail": "This account is not linked to an active student."},
                status=status.HTTP_403_FORBIDDEN,
            )
        login(request, user)
        return Response({"detail": "Signed in."})


class StudentSessionLogoutView(APIView):
    permission_classes = [HasStudentPortalProfile]

    @method_decorator(csrf_protect)
    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class CurrentStudentView(APIView):
    permission_classes = [HasStudentPortalProfile]

    def get(self, request):
        student = student_for_user(request.user)
        return Response(
            {
                "name": f"{student.first_name} {student.last_name}".strip(),
                "student_number": student.portal_profile.student_number,
            }
        )


class StudentAttendanceSummaryView(APIView):
    permission_classes = [HasStudentPortalProfile]

    def get(self, request):
        student = student_for_user(request.user)
        total_classes = completed_sessions(student).count()
        counts = monthly_counts(completed_records(student), total_classes)
        return Response(
            {
                "total_classes": counts["total"],
                "classes_attended": counts["present"],
                "present_count": counts["present"],
                "late_count": counts["late"],
                "absent_count": counts["absent"],
                "excused_count": counts["excused"],
                "attendance_percentage": counts["percentage"],
            }
        )


class StudentAttendanceCalendarView(APIView):
    permission_classes = [HasStudentPortalProfile]

    def get(self, request):
        year, month, start, end = month_range(request.query_params)
        student = student_for_user(request.user)
        records = student_records(student).filter(session__date__range=(start, end))
        by_date = {}
        for record in records:
            by_date.setdefault(record.session.date, record.status.lower())
        scheduled_sessions = student_sessions(student).filter(date__range=(start, end))
        scheduled_dates = set(scheduled_sessions.values_list("date", flat=True))
        future_dates = set(
            scheduled_sessions.filter(date__gt=localdate()).values_list("date", flat=True)
        )
        days = []
        for day in range(1, end.day + 1):
            current_date = date(year, month, day)
            status_value = by_date.get(
                current_date,
                "scheduled"
                if current_date in future_dates
                else "unmarked"
                if current_date in scheduled_dates
                else "no_class",
            )
            days.append({"date": current_date.isoformat(), "status": status_value})
        return Response({"year": year, "month": month, "days": days})


class StudentBatchWiseAttendanceView(generics.ListAPIView):
    permission_classes = [HasStudentPortalProfile]
    serializer_class = StudentBatchAttendanceSerializer
    pagination_class = AttendancePagination

    def get_queryset(self):
        queryset = batch_attendance(student_for_user(self.request.user))
        ordering = self.request.query_params.get("ordering", "name")
        descending = ordering.startswith("-")
        field = ordering[1:] if descending else ordering
        ordering_fields = {"name": "name", "code": "batch_code"}
        if field not in ordering_fields:
            raise ValidationError({"ordering": "Use name or code."})
        order_field = ordering_fields[field]
        return queryset.order_by(
            f"-{order_field}" if descending else order_field,
        )


class StudentSessionWiseAttendanceView(generics.ListAPIView):
    permission_classes = [HasStudentPortalProfile]
    serializer_class = StudentAttendanceRecordSerializer
    pagination_class = AttendancePagination

    def get_queryset(self):
        records = student_records(student_for_user(self.request.user))
        return filter_student_records(records, self.request.query_params)


class StudentRecentAttendanceView(APIView):
    permission_classes = [HasStudentPortalProfile]

    def get(self, request):
        try:
            limit = int(request.query_params.get("limit", "5"))
        except (TypeError, ValueError) as exc:
            raise ValidationError({"limit": "Limit must be an integer."}) from exc
        if not 1 <= limit <= 20:
            raise ValidationError({"limit": "Limit must be between 1 and 20."})
        records = student_records(student_for_user(request.user))[:limit]
        return Response(StudentAttendanceRecordSerializer(records, many=True).data)


class StudentMonthlyReportView(APIView):
    permission_classes = [HasStudentPortalProfile]

    def get(self, request):
        year, month, start, end = month_range(request.query_params)
        student = student_for_user(request.user)
        current = completed_records(student, start, end)
        current_total = completed_sessions(student, start, end).count()
        previous_year, previous_month = (
            (year - 1, 12) if month == 1 else (year, month - 1)
        )
        previous_start = date(previous_year, previous_month, 1)
        previous_end = date(
            previous_year,
            previous_month,
            calendar.monthrange(previous_year, previous_month)[1],
        )
        previous = completed_records(student, previous_start, previous_end)
        previous_total = completed_sessions(student, previous_start, previous_end).count()
        current_counts = monthly_counts(current, current_total)
        previous_counts = monthly_counts(previous, previous_total)
        return Response(
            {
                "year": year,
                "month": month,
                "total_classes": current_counts["total"],
                "present_count": current_counts["present"],
                "late_count": current_counts["late"],
                "absent_count": current_counts["absent"],
                "attendance_percentage": current_counts["percentage"],
                "previous_month": {
                    "year": previous_year,
                    "month": previous_month,
                    "total_classes": previous_counts["total"],
                    "attendance_percentage": previous_counts["percentage"],
                },
            }
        )


class StudentAttendanceRecordViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [HasStudentPortalProfile]
    serializer_class = StudentAttendanceRecordSerializer
    pagination_class = AttendancePagination

    def get_queryset(self):
        records = student_records(student_for_user(self.request.user))
        return filter_student_records(records, self.request.query_params)


class StudentAttendanceExportView(APIView):
    permission_classes = [HasStudentPortalProfile]

    def get(self, request):
        export_format = request.query_params.get("format", "csv").lower()
        if export_format not in {"csv", "xlsx", "pdf"}:
            raise ValidationError({"format": "Use csv, xlsx, or pdf."})

        records = student_records(student_for_user(request.user))
        if "year" in request.query_params or "month" in request.query_params:
            _, _, start, end = month_range(request.query_params)
            records = records.filter(session__date__range=(start, end))
        rows = [
            [
                record.session.date.isoformat(),
                record.session.topic or record.session.batch.name,
                record.session.batch.name,
                record.session.batch.batch_code,
                record.get_status_display(),
                "",
            ]
            for record in records
        ]
        headers = ["Date", "Session", "Batch", "Batch code", "Status", "Remarks"]

        if export_format == "csv":
            buffer = io.StringIO()
            writer = csv.writer(buffer)
            writer.writerow(headers)
            writer.writerows(rows)
            content = buffer.getvalue()
            content_type = "text/csv; charset=utf-8"
        elif export_format == "xlsx":
            workbook = Workbook()
            sheet = workbook.active
            sheet.title = "Attendance"
            sheet.append(headers)
            for row in rows:
                sheet.append(row)
            sheet.freeze_panes = "A2"
            sheet.auto_filter.ref = sheet.dimensions
            output = io.BytesIO()
            workbook.save(output)
            content = output.getvalue()
            content_type = (
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )
        else:
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import landscape, letter
            from reportlab.platypus import SimpleDocTemplate, Table, TableStyle

            output = io.BytesIO()
            document = SimpleDocTemplate(output, pagesize=landscape(letter))
            table = Table([headers, *rows], repeatRows=1)
            table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#5422e8")),
                        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d9d4e8")),
                        (
                            "ROWBACKGROUNDS",
                            (0, 1),
                            (-1, -1),
                            [colors.white, colors.HexColor("#f7f5fc")],
                        ),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ]
                )
            )
            document.build([table])
            content = output.getvalue()
            content_type = "application/pdf"

        response = HttpResponse(content, content_type=content_type)
        response["Content-Disposition"] = (
            f'attachment; filename="attendance-report.{export_format}"'
        )
        return response
