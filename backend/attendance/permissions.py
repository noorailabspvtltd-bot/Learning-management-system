"""Attendance permissions, built on the shared roles in ``accounts.permissions``.

- Trainer side (sessions, marking, dashboard, report, export): admins and trainers.
- Student side (``/api/attendance/summary/`` and the other "my attendance" views):
  a logged-in student with a linked, active ``Student`` record (``IsStudent``).
"""

from accounts.permissions import IsAdminOrTrainer, IsStudent


class AttendancePermission(IsAdminOrTrainer):
    message = "Administrator or trainer access is required for attendance management."


class IsAttendanceStudent(IsStudent):
    message = "A linked active student account is required to view attendance."
