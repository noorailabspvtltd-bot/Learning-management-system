from django.urls import path
from rest_framework.routers import DefaultRouter
from .views import (
    AttendanceDashboardView,
    AttendanceReportView,
    AttendanceBulkView,
    AttendanceExportView,
    SessionViewSet,
)
from .student_views import (
    CurrentStudentView,
    StudentAttendanceCalendarView,
    StudentAttendanceExportView,
    StudentAttendanceRecordViewSet,
    StudentAttendanceSummaryView,
    StudentBatchWiseAttendanceView,
    StudentMonthlyReportView,
    StudentRecentAttendanceView,
    StudentSessionWiseAttendanceView,
)

router = DefaultRouter()
router.register("sessions", SessionViewSet)
router.register(
    "attendance/records",
    StudentAttendanceRecordViewSet,
    basename="student-attendance-record",
)

urlpatterns = [
    path("attendance/dashboard", AttendanceDashboardView.as_view()),
    path("attendance/report", AttendanceReportView.as_view()),
    path("attendance/bulk", AttendanceBulkView.as_view()),
    path("attendance/export", AttendanceExportView.as_view()),
    # Student ("my attendance") endpoints. Students log in with /api/auth/token/.
    path("attendance/profile/", CurrentStudentView.as_view(), name="current-student"),
    path("attendance/summary/", StudentAttendanceSummaryView.as_view(), name="student-summary"),
    path("attendance/calendar/", StudentAttendanceCalendarView.as_view(), name="student-calendar"),
    path("attendance/coursewise/", StudentBatchWiseAttendanceView.as_view(), name="student-coursewise"),
    path("attendance/session-wise/", StudentSessionWiseAttendanceView.as_view(), name="student-session-wise"),
    path("attendance/monthly-report/", StudentMonthlyReportView.as_view(), name="student-monthly-report"),
    path("attendance/recent/", StudentRecentAttendanceView.as_view(), name="student-recent"),
    # Kept apart from the trainer export (attendance/export) so the two URLs can't be confused.
    path("attendance/student-export/", StudentAttendanceExportView.as_view(), name="student-export"),
] + router.urls
