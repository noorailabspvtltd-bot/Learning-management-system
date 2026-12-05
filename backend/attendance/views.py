from io import BytesIO
from calendar import monthrange
from datetime import date

from django.db import transaction
from django.db.models import Count, Q
from django.http import HttpResponse
from openpyxl import Workbook
from rest_framework import filters, status, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.generics import ListAPIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.authentication import JWTAuthentication

from students.models import Student

from .models import AttendanceRecord
from .permissions import is_admin, is_student, require_staff, student_profile_for
from .serializers import AttendanceRecordSerializer, BulkAttendanceMarkSerializer


def month_year_range(month, year):
    if month and year:
        try:
            month_number = int(month)
            year_number = int(year)
        except (TypeError, ValueError):
            raise ValidationError({"month": "Month and year must be numbers."})
    elif month:
        if isinstance(month, str) and len(month) == 7 and "-" in month:
            try:
                year_number, month_number = map(int, month.split("-"))
            except ValueError:
                raise ValidationError({"month": "Use YYYY-MM format."})
        else:
            try:
                month_number = int(month)
            except (TypeError, ValueError):
                raise ValidationError({"month": "Use a month number or YYYY-MM."})
            year_number = date.today().year
    elif year:
        try:
            year_number = int(year)
        except (TypeError, ValueError):
            raise ValidationError({"year": "Year must be a number."})
        return date(year_number, 1, 1), date(year_number, 12, 31)
    else:
        today = date.today()
        month_number = today.month
        year_number = today.year

    if not 1 <= month_number <= 12:
        raise ValidationError({"month": "Month must be between 1 and 12."})
    if year_number < 1:
        raise ValidationError({"year": "Year must be valid."})
    start = date(year_number, month_number, 1)
    end = date(year_number, month_number, monthrange(year_number, month_number)[1])
    return start, end


class AttendanceRecordViewSet(viewsets.ModelViewSet):
    authentication_classes = [JWTAuthentication, SessionAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = AttendanceRecordSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ("student__first_name", "student__last_name", "student__email")

    def get_queryset(self):
        queryset = AttendanceRecord.objects.select_related("student", "marked_by").all()
        if is_student(self.request.user) and not require_admin_or_staff(self.request.user):
            profile = student_profile_for(self.request.user)
            if profile is None:
                raise PermissionDenied("This account is not linked to a student profile.")
            queryset = queryset.filter(student=profile)

        month = self.request.query_params.get("month")
        year = self.request.query_params.get("year")
        if month or year:
            start, end = month_year_range(month, year)
            queryset = queryset.filter(date__range=(start, end))
        student_id = self.request.query_params.get("student")
        if student_id:
            try:
                queryset = queryset.filter(student_id=int(student_id))
            except (TypeError, ValueError):
                raise ValidationError({"student": "Use a valid student ID."})
        return queryset

    def perform_create(self, serializer):
        require_staff(self.request.user)
        serializer.save(marked_by=self.request.user)

    def create(self, request, *args, **kwargs):
        require_staff(request.user)
        return super().create(request, *args, **kwargs)

    def perform_update(self, serializer):
        require_staff(self.request.user)
        serializer.save(marked_by=self.request.user)

    def update(self, request, *args, **kwargs):
        require_staff(request.user)
        return super().update(request, *args, **kwargs)

    def partial_update(self, request, *args, **kwargs):
        require_staff(request.user)
        return super().partial_update(request, *args, **kwargs)

    def perform_destroy(self, instance):
        require_staff(self.request.user)
        instance.delete()

    def destroy(self, request, *args, **kwargs):
        require_staff(request.user)
        return super().destroy(request, *args, **kwargs)


def require_admin_or_staff(user):
    return bool(user.is_authenticated and (user.is_staff or user.is_superuser or is_admin(user)))


class AttendanceHistoryView(ListAPIView):
    authentication_classes = [JWTAuthentication, SessionAuthentication]
    permission_classes = [IsAuthenticated]
    serializer_class = AttendanceRecordSerializer
    filter_backends = [filters.SearchFilter]
    search_fields = ("student__first_name", "student__last_name", "student__email", "remarks")

    def get_queryset(self):
        queryset = AttendanceRecord.objects.select_related("student", "marked_by").all()
        if is_student(self.request.user) and not require_admin_or_staff(self.request.user):
            profile = student_profile_for(self.request.user)
            if profile is None:
                raise PermissionDenied("This account is not linked to a student profile.")
            queryset = queryset.filter(student=profile)

        month = self.request.query_params.get("month")
        year = self.request.query_params.get("year")
        if month or year:
            start, end = month_year_range(month, year)
            queryset = queryset.filter(date__range=(start, end))
        student_id = self.request.query_params.get("student")
        if student_id:
            try:
                queryset = queryset.filter(student_id=int(student_id))
            except (TypeError, ValueError):
                raise ValidationError({"student": "Use a valid student ID."})
        status_value = self.request.query_params.get("status")
        if status_value:
            if status_value not in AttendanceRecord.Status.values:
                raise ValidationError({"status": "Use PRESENT or ABSENT."})
            queryset = queryset.filter(status=status_value)
        return queryset


class BulkAttendanceView(APIView):
    authentication_classes = [JWTAuthentication, SessionAuthentication]
    permission_classes = [IsAuthenticated]

    def post(self, request):
        require_staff(request.user)
        serializer = BulkAttendanceMarkSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        attendance_date = serializer.validated_data["date"]
        with transaction.atomic():
            saved = []
            for record in serializer.validated_data["records"]:
                attendance, _ = AttendanceRecord.objects.update_or_create(
                    student_id=record["student"],
                    date=attendance_date,
                    defaults={
                        "status": record["status"],
                        "remarks": record["remarks"],
                        "marked_by": request.user,
                    },
                )
                saved.append(attendance)
        return Response(
            AttendanceRecordSerializer(saved, many=True).data,
            status=status.HTTP_200_OK,
        )


class AttendanceSummaryView(APIView):
    authentication_classes = [JWTAuthentication, SessionAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        start, end = month_year_range(
            request.query_params.get("month"),
            request.query_params.get("year"),
        )
        students = Student.objects.filter(is_active=True)
        if is_student(request.user) and not require_admin_or_staff(request.user):
            profile = student_profile_for(request.user)
            if profile is None:
                raise PermissionDenied("This account is not linked to a student profile.")
            students = students.filter(pk=profile.pk)

        period_filter = Q(attendance_records__date__range=(start, end))
        students = students.annotate(
            classes=Count("attendance_records__date", filter=period_filter, distinct=True),
            present=Count(
                "attendance_records",
                filter=period_filter & Q(attendance_records__status=AttendanceRecord.Status.PRESENT),
                distinct=True,
            ),
        ).order_by("first_name", "last_name", "id")

        rows = []
        for student in students:
            classes = student.classes
            present = student.present
            rows.append(
                {
                    "id": student.pk,
                    "name": f"{student.first_name} {student.last_name}".strip(),
                    "classes": classes,
                    "present": present,
                    "absent": classes - present,
                    "attendance_percentage": round(present * 100 / classes) if classes else 0,
                }
            )

        records = AttendanceRecord.objects.filter(date__range=(start, end))
        if is_student(request.user) and not require_admin_or_staff(request.user):
            profile = student_profile_for(request.user)
            records = records.filter(student=profile)
        total_records = records.count()
        present_records = records.filter(status=AttendanceRecord.Status.PRESENT).count()
        average = round(present_records * 100 / total_records) if total_records else 0

        latest_date = records.order_by("-date").values_list("date", flat=True).first()
        if latest_date:
            latest = records.filter(date=latest_date)
            present_students = latest.filter(status=AttendanceRecord.Status.PRESENT).count()
            absent_students = latest.filter(status=AttendanceRecord.Status.ABSENT).count()
        else:
            present_students = 0
            absent_students = 0

        return Response(
            {
                "average_attendance": average,
                "total_students": students.count(),
                "present_students": present_students,
                "absent_students": absent_students,
                "students": rows,
            }
        )


class AttendanceExportView(APIView):
    authentication_classes = [JWTAuthentication, SessionAuthentication]
    permission_classes = [IsAuthenticated]

    def get(self, request):
        require_staff(request.user)
        start, end = month_year_range(
            request.query_params.get("month"),
            request.query_params.get("year"),
        )
        records = AttendanceRecord.objects.filter(date__range=(start, end)).select_related("student")
        student_id = request.query_params.get("student")
        if student_id:
            records = records.filter(student_id=student_id)
        student_rows = Student.objects.filter(
            pk__in=records.values_list("student_id", flat=True).distinct()
        ).order_by("first_name", "last_name")

        workbook = Workbook()
        worksheet = workbook.active
        worksheet.title = "Attendance"
        worksheet.append(["Student", "Classes", "Present", "Absent", "Attendance %"])
        for student in student_rows:
            student_records = records.filter(student=student)
            classes = student_records.values("date").distinct().count()
            present = student_records.filter(status=AttendanceRecord.Status.PRESENT).count()
            absent = classes - present
            percentage = round(present * 100 / classes) if classes else 0
            worksheet.append([
                f"{student.first_name} {student.last_name}".strip(),
                classes,
                present,
                absent,
                percentage,
            ])
        worksheet.freeze_panes = "A2"
        worksheet.auto_filter.ref = worksheet.dimensions

        output = BytesIO()
        workbook.save(output)
        output.seek(0)
        filename_month = start.strftime("%Y-%m")
        response = HttpResponse(output.getvalue(), content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        response["Content-Disposition"] = f'attachment; filename="attendance-{filename_month}.xlsx"'
        return response
