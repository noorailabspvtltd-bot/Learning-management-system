from calendar import monthrange
from datetime import date
from django.db import transaction
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError

from accounts.utils import get_linked_trainer, get_role
from batches.models import Batch
from .models import Session, Attendance


def batches_for(user):
    """The batches this user may manage attendance for."""
    role = get_role(user)
    if role == "ADMIN":
        return Batch.objects.all()
    trainer = get_linked_trainer(user) if role == "TRAINER" else None
    # Without this check, trainer=None would match batches that have no trainer.
    if trainer is None:
        return Batch.objects.none()
    return Batch.objects.filter(trainer=trainer)


def check_batch_access(user, batch_id):
    """Refuse (403) a batch the user may not manage. Admins may use any batch."""
    try:
        batch_id = int(batch_id)
    except (TypeError, ValueError):
        raise ValidationError({"detail": "Invalid batch id."})
    if get_role(user) != "ADMIN" and not batches_for(user).filter(pk=batch_id).exists():
        raise PermissionDenied("You can only manage attendance for your own batches.")


def parse_month(value):
    if not value:
        return date.today().replace(day=1)
    year, month = (int(part) for part in value.split("-", 1))
    return date(year, month, 1)


def month_bounds(month):
    return month, month.replace(day=monthrange(month.year, month.month)[1])


def previous_month(month):
    if month.month == 1:
        return date(month.year - 1, 12, 1)
    return date(month.year, month.month - 1, 1)


def filtered_sessions(month, batches, batch_id=None):
    start, end = month_bounds(month)
    sessions = Session.objects.filter(batch__in=batches, date__gte=start, date__lte=end)
    if batch_id:
        sessions = sessions.filter(batch_id=batch_id)
    return sessions


def attendance_report(month, batches, batch_id=None):
    sessions = filtered_sessions(month, batches, batch_id)
    student_ids = Attendance.objects.filter(session__in=sessions).values_list("student_id", flat=True)

    if batch_id:
        batch_student_ids = set(
            sessions.values_list("batch__students__id", flat=True).exclude(batch__students__id=None)
        )
        student_ids = set(student_ids) | batch_student_ids

    from students.models import Student
    students = Student.objects.filter(id__in=set(student_ids)).order_by("first_name", "last_name")
    previous_sessions = filtered_sessions(previous_month(month), batches, batch_id)
    rows = []

    for student in students:
        classes = sessions.count()
        present = Attendance.objects.filter(
            session__in=sessions,
            student=student,
            status__in=[Attendance.Status.PRESENT, Attendance.Status.LATE],
        ).count()
        percentage = round((present / classes) * 100) if classes else 0

        previous_classes = previous_sessions.count()
        previous_present = Attendance.objects.filter(
            session__in=previous_sessions,
            student=student,
            status__in=[Attendance.Status.PRESENT, Attendance.Status.LATE],
        ).count()
        previous_percentage = round((previous_present / previous_classes) * 100) if previous_classes else None
        trend = None if previous_percentage is None else percentage - previous_percentage

        rows.append({
            "id": student.id,
            "name": f"{student.first_name} {student.last_name}".strip(),
            "classes": classes,
            "present": present,
            "percentage": percentage,
            "previous_percentage": previous_percentage,
            "trend": trend,
        })
    return rows


def dashboard_data(month, batches, batch_id=None):
    report = attendance_report(month, batches, batch_id)
    average = round(sum(row["percentage"] for row in report) / len(report)) if report else 0
    sessions = filtered_sessions(month, batches, batch_id)

    present = Attendance.objects.filter(
        session__in=sessions,
        status__in=[Attendance.Status.PRESENT, Attendance.Status.LATE],
    ).values("student_id").distinct().count()
    absent = Attendance.objects.filter(
        session__in=sessions,
        status=Attendance.Status.ABSENT,
    ).values("student_id").distinct().count()

    previous_sessions = filtered_sessions(previous_month(month), batches, batch_id)
    previous_attendance = Attendance.objects.filter(session__in=previous_sessions)
    previous_classes = previous_sessions.count()
    if previous_classes:
        previous_present = previous_attendance.filter(
            status__in=[Attendance.Status.PRESENT, Attendance.Status.LATE]
        ).count()
        previous_possible = previous_attendance.count()
        previous_average = round((previous_present / previous_possible) * 100) if previous_possible else 0
    else:
        previous_average = None

    trend = None if previous_average is None else average - previous_average
    total = len(report)
    return {
        "month": month.strftime("%Y-%m"),
        "average_attendance": average,
        "previous_average": previous_average,
        "trend": trend,
        "total_students": total,
        "present_students": present,
        "absent_students": absent,
    }


@transaction.atomic
def mark_attendance(user, data):
    """Save the attendance of a whole class. Nothing is saved if any record is refused."""
    session = _session_to_mark(user, data)

    records = data.get("records", [])
    if not isinstance(records, list) or not records:
        raise ValidationError({"detail": "At least one attendance record is required."})

    valid_statuses = set(Attendance.Status.values)
    enrolled_ids = set(session.batch.students.values_list("id", flat=True))
    statuses = {}
    for record in records:
        student_id = record.get("student_id") if isinstance(record, dict) else None
        if not str(student_id).isdecimal() or record.get("status") not in valid_statuses:
            raise ValidationError({"detail": "Each record requires a valid student_id and status."})
        student_id = int(student_id)
        if student_id not in enrolled_ids:
            raise ValidationError({"detail": f"Student {student_id} is not enrolled in this batch."})
        statuses[student_id] = record["status"]

    return [
        Attendance.objects.update_or_create(
            session=session, student_id=student_id, defaults={"status": status_value}
        )[0]
        for student_id, status_value in statuses.items()
    ]


def _session_to_mark(user, data):
    """Find the session by id, or find/create it by batch and date. Checks access before creating."""
    session_id = data.get("session_id")
    if session_id:
        session = Session.objects.select_related("batch").filter(id=session_id).first()
        if not session:
            raise NotFound("Attendance session not found.")
        check_batch_access(user, session.batch_id)
        return session

    batch_id = data.get("batch_id")
    session_date = data.get("date")
    if not batch_id or not session_date:
        raise ValidationError({"detail": "session_id or batch_id and date are required."})
    check_batch_access(user, batch_id)
    if not Batch.objects.filter(pk=batch_id).exists():
        raise NotFound("Batch not found.")
    session, _ = Session.objects.get_or_create(
        batch_id=batch_id,
        date=session_date,
        defaults={"topic": data.get("topic", ""), "created_by": user},
    )
    return session
