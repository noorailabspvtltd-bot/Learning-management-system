from calendar import monthrange
from datetime import date
from django.db.models import Count, Q
from .models import Session, Attendance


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


def filtered_sessions(month, batch_id=None):
    start, end = month_bounds(month)
    sessions = Session.objects.filter(date__gte=start, date__lte=end)
    if batch_id:
        sessions = sessions.filter(batch_id=batch_id)
    return sessions


def attendance_report(month, batch_id=None):
    sessions = filtered_sessions(month, batch_id)
    student_ids = Attendance.objects.filter(session__in=sessions).values_list("student_id", flat=True)

    if batch_id:
        batch_student_ids = set(
            sessions.values_list("batch__students__id", flat=True).exclude(batch__students__id=None)
        )
        student_ids = set(student_ids) | batch_student_ids

    from students.models import Student
    students = Student.objects.filter(id__in=set(student_ids)).order_by("first_name", "last_name")
    previous_sessions = filtered_sessions(previous_month(month), batch_id)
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


def dashboard_data(month, batch_id=None):
    report = attendance_report(month, batch_id)
    average = round(sum(row["percentage"] for row in report) / len(report)) if report else 0
    sessions = filtered_sessions(month, batch_id)

    present = Attendance.objects.filter(
        session__in=sessions,
        status__in=[Attendance.Status.PRESENT, Attendance.Status.LATE],
    ).values("student_id").distinct().count()
    absent = Attendance.objects.filter(
        session__in=sessions,
        status=Attendance.Status.ABSENT,
    ).values("student_id").distinct().count()

    previous_sessions = filtered_sessions(previous_month(month), batch_id)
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
