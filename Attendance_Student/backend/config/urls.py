from django.contrib import admin
from django.urls import include, path
from rest_framework.routers import DefaultRouter

from attendance.views import AttendanceRecordViewSet

router = DefaultRouter()
router.register("attendance/records", AttendanceRecordViewSet, basename="attendance-record")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/attendance/", include("attendance.urls")),
    path("api/", include(router.urls)),
]
