from control_tablas.models import *
from rest_framework import serializers

class TableCarSerializer(serializers.ModelSerializer):
    class Meta:
        model = TableCar
        fields = '__all__'

