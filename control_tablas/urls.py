from django.urls import path
from rest_framework import routers
from control_tablas import views
from control_tablas.views import *


router = routers.SimpleRouter()
router.register(r'table_car', views.TableCarViewSet)


urlpatterns = [
    path('obtener_tracks/<str:obra>/', obtenerTablasTrack.as_view(), name='obtener-tracks'),
    path('obtener_reportes/', obtenerReportesN.as_view(), name='obtener-reportes'),
    #path('test/', obtenerReportesN.as_view(), name='test'),
    path('fullData/', fullReports, name='obtener_full'),
    path('fullData2/', FullReportsView.as_view(), name='full_reports'),
]

urlpatterns += router.urls