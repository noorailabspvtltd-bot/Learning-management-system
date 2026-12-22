from rest_framework import serializers
from batches.models import Batch
from .models import Student


class StudentSerializer(serializers.ModelSerializer):
    batches = serializers.PrimaryKeyRelatedField(
        many=True, queryset=Batch.objects.all(), required=False
    )
    batch_names = serializers.SerializerMethodField()

    class Meta:
        model = Student
        fields = "__all__"

    def get_batch_names(self, obj):
        return list(obj.batches.values_list("name", flat=True))
        