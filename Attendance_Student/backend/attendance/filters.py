import django_filters

from .models import AttendanceRecord


class AttendanceRecordFilter(django_filters.FilterSet):
    date_after = django_filters.DateFilter(field_name="date", lookup_expr="gte")
    date_before = django_filters.DateFilter(field_name="date", lookup_expr="lte")
    course = django_filters.NumberFilter(field_name="session__course_id")

    class Meta:
        model = AttendanceRecord
        fields = ["status"]
