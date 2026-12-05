from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (
    AttendanceExportView,
    AttendanceHistoryView,
    AttendanceRecordViewSet,
    AttendanceSummaryView,
    BulkAttendanceView,
)

router = DefaultRouter()
router.register("attendance", AttendanceRecordViewSet, basename="attendance")

urlpatterns = [
    path("attendance/bulk/", BulkAttendanceView.as_view(), name="attendance-bulk"),
    path("attendance/history/", AttendanceHistoryView.as_view(), name="attendance-history"),
    path("attendance/summary/", AttendanceSummaryView.as_view(), name="attendance-summary"),
    path("attendance/export/", AttendanceExportView.as_view(), name="attendance-export"),
]
urlpatterns += router.urls
