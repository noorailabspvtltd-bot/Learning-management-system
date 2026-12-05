from django.urls import path

from .views import (
    AttendanceDashboardView,
    AttendanceExportView,
    AttendanceReportView,
    BulkAttendanceView,
    SessionListCreateView,
)

urlpatterns = [
    path("sessions", SessionListCreateView.as_view(), name="session-list-create-no-slash"),
    path("sessions/", SessionListCreateView.as_view(), name="session-list-create"),
    path(
        "attendance/dashboard",
        AttendanceDashboardView.as_view(),
        name="attendance-dashboard-no-slash",
    ),
    path("attendance/dashboard/", AttendanceDashboardView.as_view(), name="attendance-dashboard"),
    path(
        "attendance/report",
        AttendanceReportView.as_view(),
        name="attendance-report-no-slash",
    ),
    path("attendance/report/", AttendanceReportView.as_view(), name="attendance-report"),
    path(
        "attendance/bulk",
        BulkAttendanceView.as_view(),
        name="attendance-bulk-no-slash",
    ),
    path("attendance/bulk/", BulkAttendanceView.as_view(), name="attendance-bulk"),
    path(
        "attendance/export",
        AttendanceExportView.as_view(),
        name="attendance-export-no-slash",
    ),
    path("attendance/export/", AttendanceExportView.as_view(), name="attendance-export"),
]
