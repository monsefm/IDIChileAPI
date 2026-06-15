from django.urls import path, include
from rest_framework import routers
from control_gambd import views

# Registro de viewsets en el router
router = routers.SimpleRouter()
router.register(r'vehiculo', views.VehiculoViewSet)
router.register(r'colaborador', views.ColaboradorViewSet)
router.register(r'obra', views.ObraViewSet)
router.register(r'taller', views.TallerViewSet)
router.register(r'tipo_mantencion', views.TipoMantencionViewSet)
router.register(r'choferes', views.ChoferViewSet)
router.register(r'obras_colaboradores', views.ObrasColaboradoresViewSet)
router.register(r'obras_vehiculos', views.ObrasVehiculosViewSet)
router.register(r'reporte_jornada', views.ReporteJornadaViewSet)
router.register(r'reporte_visita', views.ReporteLugaresInteresViewSet)
router.register(r'reporte_parada', views.ReporteParadasViewSet)
router.register(r'reporte_exceso', views.ReporteExcesoVelocidadViewSet)

# Incluyendo las rutas del router
urlpatterns = [
    path('', include(router.urls)),
]