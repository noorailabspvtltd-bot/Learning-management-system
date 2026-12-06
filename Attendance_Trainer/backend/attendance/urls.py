from django.urls import path
from rest_framework.routers import DefaultRouter
from .views import (
    AttendanceDashboardView,
    AttendanceReportView,
    AttendanceBulkView,
    AttendanceExportView,
    SessionViewSet,
)

router = DefaultRouter()
router.register("sessions", SessionViewSet)

urlpatterns = [
    path("attendance/dashboard", AttendanceDashboardView.as_view()),
    path("attendance/report", AttendanceReportView.as_view()),
    path("attendance/bulk", AttendanceBulkView.as_view()),
    path("attendance/export", AttendanceExportView.as_view()),
] + router.urls
