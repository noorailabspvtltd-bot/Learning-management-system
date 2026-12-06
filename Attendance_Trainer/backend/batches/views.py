from rest_framework import viewsets
from rest_framework.permissions import IsAuthenticated
from .models import Batch
from .serializers import BatchSerializer


class BatchViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Batch.objects.all().order_by("id")
    serializer_class = BatchSerializer
    permission_classes = [IsAuthenticated]
