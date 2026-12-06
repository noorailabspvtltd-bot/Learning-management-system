import calendar
from datetime import date

from django.contrib.auth import authenticate, login, logout
from django.db.models import Count, Q
from django.http import HttpResponse
from django.middleware.csrf import get_token
from django.utils.decorators import method_decorator
from django.utils.timezone import localdate, localtime
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import generics, status, viewsets
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .filters import AttendanceRecordFilter
from .models import AttendanceRecord, ClassSession, Course, StudentProfile
from .permissions import HasStudentProfile
from .serializers import (
    AttendanceRecordSerializer,
    CourseAttendanceSerializer,
    MonthQuerySerializer,
)


def student_for_request(request):
    try:
        return request.user.student_profile
    except StudentProfile.DoesNotExist as exc:
        raise ValidationError(
            {"detail": "A student profile is required to view attendance."}
        ) from exc


def student_records(student):
    return AttendanceRecord.objects.filter(student=student).select_related(
        "student__user", "session__course", "marked_by"
    )


def completed_sessions(student, start=None, end=None):
    today = localdate()
    current_time = localtime().time()
    sessions = ClassSession.objects.filter(
        course__enrollments__student=student,
        course__enrollments__is_active=True,
    ).filter(
        Q(date__lt=today) | Q(date=today, starts_at__lte=current_time)
    )
    if start is not None and end is not None:
        sessions = sessions.filter(date__range=(start, end))
    return sessions


def completed_records(student, start=None, end=None):
    today = localdate()
    current_time = localtime().time()
    records = student_records(student).filter(
        Q(date__lt=today)
        | Q(date=today, session__starts_at__lte=current_time)
    )
    if start is not None and end is not None:
        records = records.filter(date__range=(start, end))
    return records


def monthly_counts(records, total_classes=None):
    counts = records.aggregate(
        total=Count("id"),
        present=Count("id", filter=Q(status=AttendanceRecord.Status.PRESENT)),
        late=Count("id", filter=Q(status=AttendanceRecord.Status.LATE)),
        absent=Count("id", filter=Q(status=AttendanceRecord.Status.ABSENT)),
    )
    total = counts["total"] if total_classes is None else total_classes
    counts["total"] = total
    counts["percentage"] = round(counts["present"] * 100 / total, 1) if total else 0
    return counts


def month_range(request):
    today = localdate()
    data = {
        "year": request.query_params.get("year", today.year),
        "month": request.query_params.get("month", today.month),
    }
    serializer = MonthQuerySerializer(data=data)
    serializer.is_valid(raise_exception=True)
    year = serializer.validated_data["year"]
    month = serializer.validated_data["month"]
    start = date(year, month, 1)
    end = date(year, month, calendar.monthrange(year, month)[1])
    return year, month, start, end


class CsrfTokenView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    @method_decorator(ensure_csrf_cookie)
    def get(self, request):
        return Response({"csrfToken": get_token(request)})


class SessionLoginView(APIView):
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
        login(request, user)
        return Response({"detail": "Signed in."})


class SessionLogoutView(APIView):
    permission_classes = [HasStudentProfile]

    @method_decorator(csrf_protect)
    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class CurrentStudentView(APIView):
    permission_classes = [HasStudentProfile]

    def get(self, request):
        profile = student_for_request(request)
        return Response({
            "name": request.user.get_full_name() or request.user.get_username(),
            "student_number": profile.student_number,
        })


class AttendanceSummaryView(APIView):
    permission_classes = [HasStudentProfile]

    def get(self, request):
        student = student_for_request(request)
        total_classes = completed_sessions(student).count()
        counts = monthly_counts(completed_records(student), total_classes)
        return Response({
            "total_classes": counts["total"],
            "classes_attended": counts["present"],
            "present_count": counts["present"],
            "late_count": counts["late"],
            "absent_count": counts["absent"],
            "attendance_percentage": counts["percentage"],
        })


class AttendanceCalendarView(APIView):
    permission_classes = [HasStudentProfile]

    def get(self, request):
        year, month, start, end = month_range(request)
        student = student_for_request(request)
        records = student_records(student).filter(
            date__range=(start, end)
        )
        by_date = {record.date: record.status for record in records}
        scheduled_sessions = ClassSession.objects.filter(
            course__enrollments__student=student,
            course__enrollments__is_active=True,
            date__range=(start, end),
        )
        scheduled_dates = set(scheduled_sessions.values_list("date", flat=True))
        today = localdate()
        current_time = localtime().time()
        future_dates = set(scheduled_sessions.filter(
            Q(date__gt=today) | Q(date=today, starts_at__gt=current_time)
        ).values_list("date", flat=True))
        days = [
            {"date": date(year, month, day).isoformat(),
             "status": by_date.get(
                 date(year, month, day),
                 "scheduled" if date(year, month, day) in future_dates else (
                     "unmarked" if date(year, month, day) in scheduled_dates else "no_class"
                 ),
             )}
            for day in range(1, end.day + 1)
        ]
        return Response({"year": year, "month": month, "days": days})


class CourseWiseAttendanceView(generics.ListAPIView):
    permission_classes = [HasStudentProfile]
    serializer_class = CourseAttendanceSerializer
    ordering_fields = ["name", "code"]
    ordering = ["name"]

    def get_queryset(self):
        student = student_for_request(self.request)
        today = localdate()
        current_time = localtime().time()
        completed_session = (
            Q(sessions__date__lt=today)
            | Q(sessions__date=today, sessions__starts_at__lte=current_time)
        )
        completed_record = (
            Q(sessions__attendance_records__date__lt=today)
            | Q(
                sessions__attendance_records__date=today,
                sessions__starts_at__lte=current_time,
            )
        )
        courses = Course.objects.filter(
            enrollments__student=student, enrollments__is_active=True
        ).annotate(
            total_classes=Count(
                "sessions",
                filter=completed_session,
                distinct=True,
            ),
            present_count=Count(
                "sessions__attendance_records",
                filter=Q(
                    sessions__attendance_records__student=student,
                    sessions__attendance_records__status=AttendanceRecord.Status.PRESENT,
                ) & completed_record,
                distinct=True,
            ),
            late_count=Count(
                "sessions__attendance_records",
                filter=Q(
                    sessions__attendance_records__student=student,
                    sessions__attendance_records__status=AttendanceRecord.Status.LATE,
                ) & completed_record,
                distinct=True,
            ),
            absent_count=Count(
                "sessions__attendance_records",
                filter=Q(
                    sessions__attendance_records__student=student,
                    sessions__attendance_records__status=AttendanceRecord.Status.ABSENT,
                ) & completed_record,
                distinct=True,
            ),
        )
        return courses

    def list(self, request, *args, **kwargs):
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        objects = page if page is not None else queryset
        data = self.get_serializer(objects, many=True).data
        if page is not None:
            return self.get_paginated_response(data)
        return Response(data)


class SessionWiseAttendanceView(generics.ListAPIView):
    permission_classes = [HasStudentProfile]
    serializer_class = AttendanceRecordSerializer
    filterset_class = AttendanceRecordFilter
    ordering_fields = ["date", "status", "session__course__name"]
    ordering = ["-date", "-created_at"]

    def get_queryset(self):
        return student_records(student_for_request(self.request))


class RecentAttendanceView(APIView):
    permission_classes = [HasStudentProfile]

    def get(self, request):
        limit = request.query_params.get("limit", "5")
        try:
            limit = int(limit)
        except (TypeError, ValueError) as exc:
            raise ValidationError({"limit": "Limit must be an integer."}) from exc
        if not 1 <= limit <= 20:
            raise ValidationError({"limit": "Limit must be between 1 and 20."})
        records = student_records(student_for_request(request))[:limit]
        return Response(AttendanceRecordSerializer(records, many=True).data)


class MonthlyReportView(APIView):
    permission_classes = [HasStudentProfile]

    def get(self, request):
        year, month, start, end = month_range(request)
        student = student_for_request(request)
        current = completed_records(student, start, end)
        current_total = completed_sessions(student, start, end).count()
        previous_year, previous_month = (year - 1, 12) if month == 1 else (year, month - 1)
        previous_start = date(previous_year, previous_month, 1)
        previous_end = date(
            previous_year, previous_month,
            calendar.monthrange(previous_year, previous_month)[1],
        )
        previous = completed_records(student, previous_start, previous_end)
        previous_total = completed_sessions(student, previous_start, previous_end).count()
        current_counts = monthly_counts(current, current_total)
        previous_counts = monthly_counts(previous, previous_total)
        return Response({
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
        })


class AttendanceRecordViewSet(viewsets.ReadOnlyModelViewSet):
    permission_classes = [HasStudentProfile]
    serializer_class = AttendanceRecordSerializer
    filterset_class = AttendanceRecordFilter
    ordering_fields = ["date", "status", "session__course__name"]
    ordering = ["-date", "-created_at"]

    def get_queryset(self):
        return student_records(student_for_request(self.request))


class AttendanceExportView(APIView):
    permission_classes = [HasStudentProfile]

    def get(self, request):
        export_format = request.query_params.get("format", "csv").lower()
        if export_format not in {"csv", "xlsx", "pdf"}:
            raise ValidationError({"format": "Use csv, xlsx, or pdf."})

        records = student_records(student_for_request(request))
        year = request.query_params.get("year")
        month = request.query_params.get("month")
        if year is not None or month is not None:
            year, month, start, end = month_range(request)
            records = records.filter(date__range=(start, end))
        rows = [
            [
                record.date.isoformat(),
                record.session.name,
                record.session.course.name,
                record.session.duration_minutes,
                record.get_status_display(),
                record.remarks,
            ]
            for record in records
        ]
        headers = ["Date", "Session", "Course", "Duration (minutes)", "Status", "Remarks"]

        if export_format == "csv":
            import csv
            import io

            buffer = io.StringIO()
            writer = csv.writer(buffer)
            writer.writerow(headers)
            writer.writerows(rows)
            content = buffer.getvalue()
            content_type = "text/csv; charset=utf-8"
            extension = "csv"
        elif export_format == "xlsx":
            from io import BytesIO
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill

            workbook = Workbook()
            sheet = workbook.active
            sheet.title = "Attendance"
            sheet.append(headers)
            for cell in sheet[1]:
                cell.font = Font(bold=True, color="FFFFFF")
                cell.fill = PatternFill("solid", fgColor="5422E8")
            for row in rows:
                sheet.append(row)
            sheet.freeze_panes = "A2"
            sheet.auto_filter.ref = sheet.dimensions
            for column in sheet.columns:
                sheet.column_dimensions[column[0].column_letter].width = min(
                    max(max(len(str(cell.value or "")) for cell in column) + 2, 12), 40
                )
            buffer = BytesIO()
            workbook.save(buffer)
            content = buffer.getvalue()
            content_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            extension = "xlsx"
        else:
            from io import BytesIO
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import landscape, letter
            from reportlab.platypus import (
                SimpleDocTemplate, Table, TableStyle,
            )

            buffer = BytesIO()
            document = SimpleDocTemplate(buffer, pagesize=landscape(letter))
            table = Table([headers, *rows], repeatRows=1)
            table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#5422e8")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d9d4e8")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7f5fc")]),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]))
            document.build([table])
            content = buffer.getvalue()
            content_type = "application/pdf"
            extension = "pdf"

        response = HttpResponse(content, content_type=content_type)
        response["Content-Disposition"] = (
            f'attachment; filename="attendance-report.{extension}"'
        )
        return response
