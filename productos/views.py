from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.response import Response

from api.permissions import EsPropietario

from .models import Producto
from .serializers import ProductoSerializer


class ProductoViewSet(viewsets.ModelViewSet):
    """CRUD del catálogo de productos del usuario autenticado."""

    queryset = Producto.objects.all()
    serializer_class = ProductoSerializer
    permission_classes = [permissions.IsAuthenticated, EsPropietario]
    filter_backends = (DjangoFilterBackend, SearchFilter, OrderingFilter)
    filterset_fields = ('activo', 'unidad_medida')
    search_fields = ('nombre', 'proveedor')
    ordering_fields = ('nombre', 'costo_usd', 'creado_en')
    ordering = ('nombre',)

    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            return Producto.objects.all()
        return Producto.objects.filter(usuario=user)

    def perform_create(self, serializer):
        serializer.save(usuario=self.request.user)

    @extend_schema(tags=['Productos'])
    @action(detail=True, methods=['patch'])
    def toggle(self, request, pk=None):
        """Activa o desactiva un producto del catálogo."""

        producto = self.get_object()
        producto.activo = not producto.activo
        producto.save(update_fields=['activo'])
        return Response(self.get_serializer(producto).data)
