"""
URL configuration for config project.

La raíz del sitio sirve la SPA de React (Vite). La web clásica con plantillas
queda en /inicio/ y /cuenta/, y la API REST en /api/v1/.
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path, re_path

from . import views

urlpatterns = [
    # Web clásica con templates (se conserva, ahora bajo /inicio/)
    path('inicio/', views.home, name='home'),
    path('admin/', admin.site.urls),
    path('cuenta/', include('cuentas.urls')),

    # API REST
    path('api/v1/', include('api.urls')),

    # SPA de React: assets y cualquier ruta del cliente (React Router).
    re_path(
        r'^(?!api/|admin/|cuenta/|static/|media/|inicio/)(?P<path>.*)$',
        views.spa,
        name='spa',
    ),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
