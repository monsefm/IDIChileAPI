from reporte_logs.models import *
from rest_framework import serializers

class RegistroLogsSerializer(serializers.ModelSerializer):
    class Meta:
        model = RegistroLogs
        fields = '__all__'