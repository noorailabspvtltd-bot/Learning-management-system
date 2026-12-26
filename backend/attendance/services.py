from calendar import monthrange
from collections import Counter, defaultdict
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


def parse_batch_id(value):
    """The ?batch= filter as a number, or None when it is not used."""
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        raise ValidationError({"detail": "Invalid batch id."})


def check_batch_access(user, batch_id):
    """Refuse (403) a batch the user may not manage. Admins may use any batch."""
    if get_role(user) != "ADMIN" and not batches_for(user).filter(pk=batch_id).exists():
        raise PermissionDenied("You can only manage attendance for your own batches.")


def parse_month(value):
    if not value:
        return date.today().replace(day=1)
    try:
        year, month = (int(part) for part in value.split("-", 1))
        if year < 1900:
            raise ValueError
        return date(year, month, 1)
    except ValueError:
        raise ValidationError({"detail": "Invalid month. Use YYYY-MM."})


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


def attendance_totals(sessions):
    """Classes and attended classes per student: ``(classes, present)``, both keyed by student id.

    Only the classes of a student's own batches count, so a class in another batch never lowers
    their percentage. A batch they have left still counts if they have a record in it.
    """
    classes_per_batch = Counter(sessions.values_list("batch_id", flat=True))
    student_batches = defaultdict(set)
    enrolments = Batch.students.through.objects.filter(batch_id__in=list(classes_per_batch))
    for student_id, batch_id in enrolments.values_list("student_id", "batch_id"):
        student_batches[student_id].add(batch_id)

    present = Counter()
    records = Attendance.objects.filter(session__in=sessions)
    for student_id, batch_id, status in records.values_list("student_id", "session__batch_id", "status"):
        student_batches[student_id].add(batch_id)
        if status in (Attendance.Status.PRESENT, Attendance.Status.LATE):
            present[student_id] += 1

    classes = Counter({
        student_id: sum(classes_per_batch[batch_id] for batch_id in batch_ids)
        for student_id, batch_ids in student_batches.items()
    })
    return classes, present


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
    all_classes, all_present = attendance_totals(sessions)
    previous_sessions = filtered_sessions(previous_month(month), batches, batch_id)
    all_previous_classes, all_previous_present = attendance_totals(previous_sessions)
    rows = []

    for student in students:
        classes = all_classes[student.id]
        present = all_present[student.id]
        percentage = round((present / classes) * 100) if classes else 0

        previous_classes = all_previous_classes[student.id]
        previous_present = all_previous_present[student.id]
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
    """Save the attendance of a whole class. Nothing is saved if any record is refused.

    ``data`` is the validated data of ``MarkAttendanceSerializer``.
    """
    session = _session_to_mark(user, data)
    enrolled_ids = set(session.batch.students.values_list("id", flat=True))
    statuses = {record["student_id"]: record["status"] for record in data["records"]}
    for student_id in statuses:
        if student_id not in enrolled_ids:
            raise ValidationError({"detail": f"Student {student_id} is not enrolled in this batch."})

    return [
        Attendance.objects.update_or_create(
            session=session, student_id=student_id, defaults={"status": status_value}
        )[0]
        for student_id, status_value in statuses.items()
    ]


def _session_to_mark(user, data):
    """Find the session by id, or find/create it by batch and date. Checks access before creating."""
    if data.get("session_id"):
        session = Session.objects.select_related("batch").filter(id=data["session_id"]).first()
        if not session:
            raise NotFound("Attendance session not found.")
        check_batch_access(user, session.batch_id)
        return session

    batch_id, session_date, topic = data["batch_id"], data["date"], data.get("topic") or ""
    check_batch_access(user, batch_id)
    if not Batch.objects.filter(pk=batch_id).exists():
        raise NotFound("Batch not found.")

    sessions = list(Session.objects.filter(batch_id=batch_id, date=session_date))
    if not sessions:
        return Session.objects.create(batch_id=batch_id, date=session_date, topic=topic, created_by=user)
    if len(sessions) == 1:
        return sessions[0]
    # Several sessions on that day: only the topic can tell them apart.
    for session in sessions:
        if session.topic == topic:
            return session
    raise ValidationError(
        {"detail": "This batch has more than one session on that date. Send session_id or the exact topic."}
    )
