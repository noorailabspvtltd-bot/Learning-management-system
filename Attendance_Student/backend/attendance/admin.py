from django.contrib import admin

from .models import AttendanceRecord, ClassSession, Course, Enrollment, StudentProfile


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ["student_number", "user"]
    search_fields = ["student_number", "user__username", "user__email"]


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ["code", "name", "is_active"]
    search_fields = ["code", "name"]
    list_filter = ["is_active"]


@admin.register(Enrollment)
class EnrollmentAdmin(admin.ModelAdmin):
    list_display = ["student", "course", "is_active", "enrolled_at"]
    list_filter = ["is_active", "course"]
    search_fields = ["student__student_number", "course__code", "course__name"]


@admin.register(ClassSession)
class ClassSessionAdmin(admin.ModelAdmin):
    list_display = ["name", "course", "date", "starts_at", "ends_at"]
    list_filter = ["course", "date"]
    search_fields = ["name", "course__name", "course__code"]


@admin.register(AttendanceRecord)
class AttendanceRecordAdmin(admin.ModelAdmin):
    list_display = ["student", "session", "date", "status", "marked_by"]
    list_filter = ["status", "date", "session__course"]
    search_fields = [
        "student__student_number", "student__user__username",
        "session__name", "session__course__name",
    ]
    readonly_fields = ["created_at", "updated_at"]

    def save_model(self, request, obj, form, change):
        if not obj.marked_by_id:
            obj.marked_by = request.user
        super().save_model(request, obj, form, change)
