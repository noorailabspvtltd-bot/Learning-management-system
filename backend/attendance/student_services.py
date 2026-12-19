import calendar
from datetime import date

from django.db.models import Count, Q
from django.utils.timezone import localdate
from rest_framework.exceptions import ValidationError

from batches.models import Batch

from .models import Attendance, Session, StudentPortalProfile


def student_for_user(user):
    try:
        return user.student_portal_profile.student
    except StudentPortalProfile.DoesNotExist as exc:
        raise ValidationError(
            {"detail": "A linked student profile is required to view attendance."}
        ) from exc


def student_sessions(student):
    return Session.objects.filter(batch__students=student).distinct()


def student_records(student):
    return (
        Attendance.objects.filter(
            student=student,
            session__batch__students=student,
        )
        .select_related("student", "session__batch")
        .order_by("-session__date", "-recorded_at")
    )


def completed_sessions(student, start=None, end=None):
    sessions = student_sessions(student).filter(date__lte=localdate())
    if start is not None and end is not None:
        sessions = sessions.filter(date__range=(start, end))
    return sessions


def completed_records(student, start=None, end=None):
    records = student_records(student).filter(session__date__lte=localdate())
    if start is not None and end is not None:
        records = records.filter(session__date__range=(start, end))
    return records


def monthly_counts(records, total_classes=None):
    counts = records.aggregate(
        total=Count("id"),
        present=Count("id", filter=Q(status=Attendance.Status.PRESENT)),
        late=Count("id", filter=Q(status=Attendance.Status.LATE)),
        absent=Count("id", filter=Q(status=Attendance.Status.ABSENT)),
        excused=Count("id", filter=Q(status=Attendance.Status.EXCUSED)),
    )
    total = counts["total"] if total_classes is None else total_classes
    counts["total"] = total
    counts["percentage"] = round(counts["present"] * 100 / total, 1) if total else 0
    return counts


def month_range(query_params):
    today = localdate()
    data = {
        "year": query_params.get("year", today.year),
        "month": query_params.get("month", today.month),
    }
    try:
        year = int(data["year"])
        month = int(data["month"])
    except (TypeError, ValueError) as exc:
        raise ValidationError({"detail": "Year and month must be integers."}) from exc
    if not 2000 <= year <= 2100:
        raise ValidationError({"year": "Year must be between 2000 and 2100."})
    if not 1 <= month <= 12:
        raise ValidationError({"month": "Month must be between 1 and 12."})
    start = date(year, month, 1)
    end = date(year, month, calendar.monthrange(year, month)[1])
    return year, month, start, end


def batch_attendance(student):
    today = localdate()
    completed_session = Q(sessions__date__lte=today)
    completed_record = Q(
        sessions__date__lte=today,
        sessions__attendance__student=student,
    )
    return Batch.objects.filter(students=student).annotate(
        total_classes=Count("sessions", filter=completed_session, distinct=True),
        present_count=Count(
            "sessions__attendance",
            filter=completed_record
            & Q(sessions__attendance__status=Attendance.Status.PRESENT),
            distinct=True,
        ),
        late_count=Count(
            "sessions__attendance",
            filter=completed_record
            & Q(sessions__attendance__status=Attendance.Status.LATE),
            distinct=True,
        ),
        absent_count=Count(
            "sessions__attendance",
            filter=completed_record
            & Q(sessions__attendance__status=Attendance.Status.ABSENT),
            distinct=True,
        ),
    ).order_by("name")


def filter_student_records(queryset, query_params):
    status_value = query_params.get("status")
    if status_value:
        normalized_status = status_value.upper()
        valid_statuses = {value for value, _ in Attendance.Status.choices}
        if normalized_status not in valid_statuses:
            raise ValidationError({"status": "Use present, late, absent, or excused."})
        queryset = queryset.filter(status=normalized_status)

    for parameter, lookup in (
        ("date_after", "session__date__gte"),
        ("date_before", "session__date__lte"),
    ):
        value = query_params.get(parameter)
        if value:
            try:
                date.fromisoformat(value)
            except (TypeError, ValueError) as exc:
                raise ValidationError(
                    {parameter: "Use a valid ISO date (YYYY-MM-DD)."}
                ) from exc
            queryset = queryset.filter(**{lookup: value})

    batch_value = query_params.get("batch") or query_params.get("course")
    if batch_value:
        try:
            batch_id = int(batch_value)
        except (TypeError, ValueError) as exc:
            raise ValidationError({"batch": "Batch must be an integer."}) from exc
        if batch_id < 1:
            raise ValidationError({"batch": "Batch must be a positive integer."})
        queryset = queryset.filter(session__batch_id=batch_id)

    ordering = query_params.get("ordering")
    if ordering:
        descending = ordering.startswith("-")
        field = ordering[1:] if descending else ordering
        ordering_fields = {
            "date": "session__date",
            "status": "status",
            "session__course__name": "session__batch__name",
            "course_name": "session__batch__name",
        }
        if field not in ordering_fields:
            raise ValidationError({"ordering": "Unsupported ordering field."})
        order_field = ordering_fields[field]
        queryset = queryset.order_by(
            f"-{order_field}" if descending else order_field,
            "-recorded_at",
        )
    return queryset
