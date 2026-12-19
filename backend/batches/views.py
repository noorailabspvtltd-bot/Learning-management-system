from rest_framework import viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.response import Response
from rest_framework import status
from .models import Batch
from .serializers import BatchSerializer
from .permissions import IsStaffOrTrainerReadOnly, IsStaffOrSuperuser


class BatchViewSet(viewsets.ModelViewSet):
    queryset = Batch.objects.all().order_by("id")
    serializer_class = BatchSerializer
    authentication_classes = [SessionAuthentication, JWTAuthentication]

    def get_queryset(self):
        queryset = super().get_queryset()
        user = self.request.user
        if (
            user
            and user.is_authenticated
            and not (user.is_staff or user.is_superuser)
            and not user.groups.filter(name="ADMIN").exists()
            and not user.groups.filter(name="TRAINER").exists()
            and user.groups.filter(name="STUDENT").exists()
        ):
            queryset = queryset.filter(students__portal_profile__user=user)
        return queryset

    def get_permissions(self):
        if self.request.method in ("GET", "HEAD", "OPTIONS"):
            return [IsStaffOrTrainerReadOnly()]
        return [IsStaffOrSuperuser()]

    permission_classes = [IsStaffOrSuperuser]

    def destroy(self, request, *args, **kwargs):
        batch = self.get_object()
        if batch.status == Batch.Status.ONGOING:
            return Response(
                {"detail": "Ongoing batches cannot be deleted. Cancel or complete the batch first."},
                status=status.HTTP_409_CONFLICT,
            )
        return super().destroy(request, *args, **kwargs)