from django.contrib import admin

from .models import Attendance, Session


class AttendanceInline(admin.TabularInline):
    model = Attendance
    extra = 0


@admin.register(Session)
class SessionAdmin(admin.ModelAdmin):
    list_display = ("title", "batch", "session_date", "created_at")
    list_filter = ("batch", "session_date")
    search_fields = ("title", "batch__name", "batch__batch_code")
    inlines = (AttendanceInline,)


@admin.register(Attendance)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ("student", "session", "status", "marked_at")
    list_filter = ("status", "session__batch", "session__session_date")
    search_fields = (
        "student__first_name",
        "student__last_name",
        "student__email",
        "session__title",
    )
