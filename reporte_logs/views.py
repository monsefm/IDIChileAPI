from django.shortcuts import render
from django.shortcuts import render, redirect
from rest_framework import viewsets, filters, status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
import django_filters.rest_framework
from reporte_logs.models import *
from reporte_logs.serializers import *
from django.db.models import Q, Value, Func


class obtenerPaginacion(PageNumberPagination):
    page_size = 200
    page_size_query_param = 'page_size'  # Permitir al cliente modificar el tamaño
    max_page_size = 1000  # Tamaño máximo permitido por página

class RegistroRepLogsViewSet(viewsets.ModelViewSet):
    queryset = RegistroLogs.objects.all().order_by('-nID')
    serializer_class = RegistroLogsSerializer
    filter_backends = [django_filters.rest_framework.DjangoFilterBackend, filters.SearchFilter]
    pagination_class = obtenerPaginacion