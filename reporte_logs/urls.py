from django.urls import path, include
from rest_framework import routers
from reporte_logs import views

# Registro de viewsets en el router
router = routers.SimpleRouter()
router.register(r'logs', views.RegistroRepLogsViewSet)


# Incluyendo las rutas del router
urlpatterns = [
    path('', include(router.urls)),
]