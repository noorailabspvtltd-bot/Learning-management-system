from django.urls import path

from . import views

app_name = "attendance"

urlpatterns = [
    path("auth/csrf/", views.CsrfTokenView.as_view(), name="csrf"),
    path("auth/login/", views.SessionLoginView.as_view(), name="login"),
    path("auth/logout/", views.SessionLogoutView.as_view(), name="logout"),
    path("auth/me/", views.CurrentStudentView.as_view(), name="current-student"),
    path("summary/", views.AttendanceSummaryView.as_view(), name="summary"),
    path("calendar/", views.AttendanceCalendarView.as_view(), name="calendar"),
    path("coursewise/", views.CourseWiseAttendanceView.as_view(), name="coursewise"),
    path("session-wise/", views.SessionWiseAttendanceView.as_view(), name="session-wise"),
    path("monthly-report/", views.MonthlyReportView.as_view(), name="monthly-report"),
    path("recent/", views.RecentAttendanceView.as_view(), name="recent"),
    path("export/", views.AttendanceExportView.as_view(), name="export"),
]
