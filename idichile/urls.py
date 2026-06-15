"""
URL configuration for idichile project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from control_tablas import views
from rest_framework import routers
from control_tablas.urls import router as router_controltablas
from control_gambd.urls import router as router_controlgambd
from reporte_logs.urls import router as router_router_logs
from django.contrib.staticfiles.urls import staticfiles_urlpatterns
from django.conf.urls.static import static
from idichile.settings import MEDIA_URL, MEDIA_ROOT

class DefaultRouter(routers.DefaultRouter):
    def extend(self, router):
        self.registry.extend(router.registry)
    
router = DefaultRouter()
router.extend(router_controltablas)
router.extend(router_controlgambd)
router.extend(router_router_logs)

urlpatterns = [    
    path('',include(router.urls)),
    path('admin/', admin.site.urls),
    path('',include('control_tablas.urls')),
    path('',include('control_gambd.urls')),
    path('',include('reporte_logs.urls')),

    #template + functions
    path(r'form/', views.showForm, name='show-form'),
]

urlpatterns += staticfiles_urlpatterns()
urlpatterns += static(MEDIA_URL, document_root=MEDIA_ROOT)
