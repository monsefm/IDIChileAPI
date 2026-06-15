from control_gambd.models import *
from rest_framework import serializers

class VehiculoSerializer(serializers.ModelSerializer):
    class Meta:
        model = Vehiculo
        fields = '__all__'

class ColaboradorSerializer(serializers.ModelSerializer):
    class Meta:
        model = Colaborador
        fields = '__all__'

class ObraSerializer(serializers.ModelSerializer):
    class Meta:
        model = Obra
        fields = '__all__'

class TallerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Taller
        fields = '__all__'


class TipoMantencionSerializer(serializers.ModelSerializer):
    class Meta:
        model = TipoMantencion
        fields = '__all__'

class ChoferSerializer(serializers.ModelSerializer):
    class Meta:
        model = Chofer
        fields = '__all__'


class ObrasColaboradoresSerializer(serializers.ModelSerializer):
    class Meta:
        model = ObrasColaboradores
        fields = '__all__'

class ObrasVehiculosSerializer(serializers.ModelSerializer):
    class Meta:
        model = ObrasVehiculos
        fields = '__all__'


class ReporteJornadaSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReporteJornada
        fields = '__all__'

class ReporteLugaresInteresSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReporteLugaresInteres
        fields = '__all__'

class ReporteParadasSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReporteParadas
        fields = '__all__'

class ReporteExcesoVelocidadSerializer(serializers.ModelSerializer):
    class Meta:
        model = ReporteExcesoVelocidad
        fields = '__all__'
