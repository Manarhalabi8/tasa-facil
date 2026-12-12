"""Rutas de la API REST versionada en /api/v1/."""

from django.urls import include, path
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularRedocView,
    SpectacularSwaggerView,
)
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenRefreshView, TokenVerifyView

from cuentas.api_views import (
    CustomTokenObtainPairView,
    LogoutView,
    MeView,
    PerfilView,
    RegistroView,
    UserViewSet,
)
from productos.views import ProductoViewSet
from presupuestos.views import PresupuestoViewSet
from tasas.views import TasaViewSet

from .views import health

router = DefaultRouter()
router.register(r'tasas', TasaViewSet, basename='tasa')
router.register(r'productos', ProductoViewSet, basename='producto')
router.register(r'presupuestos', PresupuestoViewSet, basename='presupuesto')
router.register(r'auth/users', UserViewSet, basename='user')

urlpatterns = [
    # Documentación OpenAPI
    path('schema/', SpectacularAPIView.as_view(), name='schema'),
    path('docs/', SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('redoc/', SpectacularRedocView.as_view(url_name='schema'), name='redoc'),

    # Salud
    path('health/', health, name='health'),

    # Autenticación JWT
    path('auth/register/', RegistroView.as_view(), name='api-register'),
    path('auth/token/', CustomTokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('auth/token/verify/', TokenVerifyView.as_view(), name='token_verify'),
    path('auth/logout/', LogoutView.as_view(), name='api-logout'),
    path('auth/me/', MeView.as_view(), name='api-me'),
    path('auth/perfil/', PerfilView.as_view(), name='api-perfil'),

    # Routers de recursos
    path('', include(router.urls)),
]
