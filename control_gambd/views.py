from django.shortcuts import render, redirect
from rest_framework import viewsets, filters, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
import django_filters.rest_framework
from control_gambd.models import *
from control_gambd.serializers import *
from django.db.models import Q, Value, Func

class VehiculoViewSet(viewsets.ModelViewSet):
    queryset = Vehiculo.objects.all()
    serializer_class = VehiculoSerializer
    filter_backends = [django_filters.rest_framework.DjangoFilterBackend, filters.SearchFilter]

class ColaboradorViewSet(viewsets.ModelViewSet):
    queryset = Colaborador.objects.all()
    serializer_class = ColaboradorSerializer
    filter_backends = [django_filters.rest_framework.DjangoFilterBackend, filters.SearchFilter]

class ObraViewSet(viewsets.ModelViewSet):
    queryset = Obra.objects.all()
    serializer_class = ObraSerializer
    filter_backends = [django_filters.rest_framework.DjangoFilterBackend, filters.SearchFilter]

class TallerViewSet(viewsets.ModelViewSet):
    queryset = Taller.objects.all()
    serializer_class = TallerSerializer
    filter_backends = [django_filters.rest_framework.DjangoFilterBackend, filters.SearchFilter]

class TipoMantencionViewSet(viewsets.ModelViewSet):
    queryset = TipoMantencion.objects.all()
    serializer_class = TipoMantencionSerializer
    filter_backends = [django_filters.rest_framework.DjangoFilterBackend, filters.SearchFilter]

class ChoferViewSet(viewsets.ModelViewSet):
    queryset = Chofer.objects.all()
    serializer_class = ChoferSerializer
    filter_backends = [django_filters.rest_framework.DjangoFilterBackend, filters.SearchFilter]

    
class ObrasColaboradoresViewSet(viewsets.ModelViewSet):
    queryset = ObrasColaboradores.objects.all()
    serializer_class = ObrasColaboradoresSerializer
    filter_backends = [django_filters.rest_framework.DjangoFilterBackend, filters.SearchFilter]

class ObrasVehiculosViewSet(viewsets.ModelViewSet):
    queryset = ObrasVehiculos.objects.all()
    serializer_class = ObrasVehiculosSerializer
    filter_backends = [django_filters.rest_framework.DjangoFilterBackend, filters.SearchFilter]


class ReporteJornadaViewSet(viewsets.ModelViewSet):
    queryset = ReporteJornada.objects.all()
    serializer_class = ReporteJornadaSerializer
    filter_backends = [django_filters.rest_framework.DjangoFilterBackend, filters.SearchFilter]


class ReporteLugaresInteresViewSet(viewsets.ModelViewSet):
    queryset = ReporteLugaresInteres.objects.all()
    serializer_class = ReporteLugaresInteresSerializer
    filter_backends = [django_filters.rest_framework.DjangoFilterBackend, filters.SearchFilter]


class ReporteParadasViewSet(viewsets.ModelViewSet):
    queryset = ReporteParadas.objects.all()
    serializer_class = ReporteParadasSerializer
    filter_backends = [django_filters.rest_framework.DjangoFilterBackend, filters.SearchFilter]


class ReporteExcesoVelocidadViewSet(viewsets.ModelViewSet):
    queryset = ReporteExcesoVelocidad.objects.all()
    serializer_class = ReporteExcesoVelocidadSerializer
    filter_backends = [django_filters.rest_framework.DjangoFilterBackend, filters.SearchFilter]


