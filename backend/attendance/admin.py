from django.contrib import admin

from .models import Attendance, Session, StudentPortalProfile


@admin.register(StudentPortalProfile)
class StudentPortalProfileAdmin(admin.ModelAdmin):
    list_display = ["student_number", "student", "user"]
    search_fields = [
        "student_number",
        "student__first_name",
        "student__last_name",
        "student__email",
        "user__username",
        "user__email",
    ]


@admin.register(Session)
class SessionAdmin(admin.ModelAdmin):
    list_display = ["batch", "date", "topic", "created_by"]
    list_filter = ["batch", "date"]
    search_fields = ["batch__name", "batch__batch_code", "topic"]


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ["student", "session", "status", "recorded_at"]
    list_filter = ["status", "session__batch", "session__date"]
    search_fields = ["student__first_name", "student__last_name", "student__email"]
