
from rest_framework import viewsets, filters
from rest_framework.permissions import IsAuthenticated

from accounts.utils import get_role, get_linked_student
from .models import Student
from .serializers import StudentSerializer


class StudentViewSet(viewsets.ModelViewSet):
    queryset = Student.objects.all().order_by("-created_at")
    serializer_class = StudentSerializer
    permission_classes = [IsAuthenticated]
    filter_backends = [filters.SearchFilter]
    search_fields = ["first_name", "last_name", "email"]

    def get_queryset(self):
        user = self.request.user

        if get_role(user) == "STUDENT":
            student = get_linked_student(user)

            if student is None:
                return Student.objects.none()

            return Student.objects.filter(pk=student.pk)

        return super().get_queryset()
