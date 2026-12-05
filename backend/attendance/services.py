from calendar import monthrange
from datetime import date, datetime, timedelta
import re

from django.db.models import Count, Q
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from students.models import Student

from .models import Attendance, Session
from .permissions import is_admin, is_trainer, student_profile_for


def month_date_range(value):
    if not value:
        value = timezone.localdate().strftime("%Y-%m")
    if not isinstance(value, str) or re.fullmatch(r"\d{4}-\d{2}", value) is None:
        raise ValidationError({"month": "Use YYYY-MM format."})
    try:
        month = datetime.strptime(value, "%Y-%m").date()
    except (TypeError, ValueError) as error:
        raise ValidationError({"month": "Use YYYY-MM format."}) from error
    final_day = monthrange(month.year, month.month)[1]
    return date(month.year, month.month, 1), date(month.year, month.month, final_day), month.strftime("%Y-%m")


def attendance_report(user, batch, month_value):
    start_date, end_date, month = month_date_range(month_value)
    accessible_student = None if is_admin(user) or is_trainer(user) else student_profile_for(user)

    students = Student.objects.filter(batches=batch)
    if accessible_student is not None:
        students = students.filter(pk=accessible_student.pk)
    else:
        students = students.filter(is_active=True)

    period_filter = Q(
        attendance_records__session__batch=batch,
        attendance_records__session__session_date__range=(start_date, end_date),
    )
    students = students.annotate(
        classes=Count("attendance_records__session", filter=period_filter, distinct=True),
        present=Count(
            "attendance_records",
            filter=period_filter & Q(attendance_records__status=Attendance.Status.PRESENT),
            distinct=True,
        ),
    ).order_by("first_name", "last_name", "id")

    student_rows = []
    for student in students:
        classes = student.classes
        present = student.present
        student_rows.append(
            {
                "id": student.pk,
                "name": f"{student.first_name} {student.last_name}".strip(),
                "classes": classes,
                "present": present,
                "absent": classes - present,
                "attendance_percentage": round(present * 100 / classes) if classes else 0,
            }
        )

    total_sessions = Session.objects.filter(
        batch=batch,
        session_date__range=(start_date, end_date),
    ).count()
    return {
        "batch": {
            "id": batch.pk,
            "name": batch.name,
            "batch_code": batch.batch_code,
        },
        "month": month,
        "total_sessions": total_sessions,
        "students": student_rows,
    }


def dashboard_summary(user, batch, month_value):
    start_date, end_date, _ = month_date_range(month_value)
    accessible_student = None if is_admin(user) or is_trainer(user) else student_profile_for(user)
    roster = batch.students.all()
    if accessible_student is not None:
        roster = roster.filter(pk=accessible_student.pk)
    else:
        roster = roster.filter(is_active=True)
    roster_count = roster.count()
    records = Attendance.objects.filter(
        session__batch=batch,
        session__session_date__range=(start_date, end_date),
    )
    if accessible_student is not None:
        records = records.filter(student=accessible_student)
    counts = records.aggregate(
        total=Count("id"),
        present=Count("id", filter=Q(status=Attendance.Status.PRESENT)),
    )
    total_records = counts["total"]
    average = round(counts["present"] * 100 / total_records) if total_records else 0

    previous_month_start = (start_date.replace(day=1) - timedelta(days=1)).replace(day=1)
    previous_month_end = previous_month_start.replace(
        day=monthrange(previous_month_start.year, previous_month_start.month)[1]
    )
    previous_records = Attendance.objects.filter(
        session__batch=batch,
        session__session_date__range=(previous_month_start, previous_month_end),
    )
    if accessible_student is not None:
        previous_records = previous_records.filter(student=accessible_student)
    previous_counts = previous_records.aggregate(
        total=Count("id"),
        present=Count("id", filter=Q(status=Attendance.Status.PRESENT)),
    )
    previous_total = previous_counts["total"]
    previous_average = (
        round(previous_counts["present"] * 100 / previous_total)
        if previous_total
        else 0
    )
    trend = average - previous_average

    latest_sessions = Session.objects.filter(
        batch=batch,
        session_date__range=(start_date, end_date),
        attendance_records__isnull=False,
    )
    if accessible_student is not None:
        latest_sessions = latest_sessions.filter(attendance_records__student=accessible_student)
    latest_session = (
        latest_sessions
        .distinct()
        .order_by("-session_date", "-id")
        .first()
    )
    if latest_session is None:
        present_students = absent_students = 0
    else:
        latest_records = latest_session.attendance_records.all()
        if accessible_student is not None:
            latest_records = latest_records.filter(student=accessible_student)
        latest_counts = latest_records.aggregate(
            present=Count("id", filter=Q(status=Attendance.Status.PRESENT)),
            absent=Count("id", filter=Q(status=Attendance.Status.ABSENT)),
        )
        present_students = latest_counts["present"]
        absent_students = latest_counts["absent"]

    return {
        "average_attendance": average,
        "previous_average_attendance": previous_average,
        "attendance_trend": trend,
        "total_students": roster_count,
        "present_students": present_students,
        "absent_students": absent_students,
    }
