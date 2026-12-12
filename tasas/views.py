from datetime import date

from django_filters.rest_framework import DjangoFilterBackend
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter
from rest_framework.response import Response

from api.permissions import EsAdminOReadOnly

from .models import Tasa
from .serializers import ConversionSerializer, TasaSerializer
from .services import actualizar_tasas_desde_proveedor, convertir_monto, obtener_tasa


class TasaViewSet(viewsets.ModelViewSet):
    """CRUD de tasas. Lectura pública y escritura solo para administradores."""

    queryset = Tasa.objects.all()
    serializer_class = TasaSerializer
    permission_classes = [EsAdminOReadOnly]
    filter_backends = (DjangoFilterBackend, OrderingFilter)
    filterset_fields = ('fuente', 'origen', 'fecha')
    ordering_fields = ('fecha', 'fuente', 'valor_bs_por_usd')
    ordering = ('-fecha',)

    @extend_schema(tags=['Tasas'])
    @action(detail=False, methods=['get'], permission_classes=[permissions.AllowAny])
    def actuales(self, request):
        """Última tasa registrada por cada fuente."""

        data = []
        for fuente, _ in Tasa.FUENTE_CHOICES:
            tasa = obtener_tasa(fuente)
            if tasa is None:
                continue
            item = TasaSerializer(tasa).data
            item['desactualizada'] = tasa.fecha < date.today()
            data.append(item)
        return Response(data)

    @extend_schema(tags=['Tasas'])
    @action(detail=False, methods=['get'], permission_classes=[permissions.AllowAny])
    def historial(self, request):
        """Historial paginado de tasas con filtros por fuente y fecha."""

        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        if page is not None:
            return self.get_paginated_response(self.get_serializer(page, many=True).data)
        return Response(self.get_serializer(queryset, many=True).data)

    @extend_schema(tags=['Tasas'], request=ConversionSerializer)
    @action(detail=False, methods=['post'], permission_classes=[permissions.AllowAny])
    def convertir(self, request):
        """Convierte un monto entre USD y bolívares."""

        serializer = ConversionSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            tasa, resultado = convertir_monto(
                data['monto'],
                data['fuente'],
                data['direccion'],
                data.get('fecha'),
            )
        except ValueError as exc:
            return Response(
                {'detail': str(exc)},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(
            {
                'monto': str(data['monto']),
                'fuente': tasa.fuente,
                'direccion': data['direccion'],
                'tasa': str(tasa.valor_bs_por_usd),
                'fecha_tasa': tasa.fecha,
                'resultado': str(resultado),
            }
        )

    @extend_schema(tags=['Tasas'], request=None)
    @action(detail=False, methods=['post'], permission_classes=[permissions.IsAdminUser])
    def actualizar(self, request):
        """Sincroniza las tasas desde el proveedor externo (solo admin)."""

        actualizadas, errores = actualizar_tasas_desde_proveedor()
        if not actualizadas:
            return Response(
                {
                    'detail': 'No se pudieron actualizar las tasas.',
                    'errores': errores,
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )
        return Response({'actualizadas': actualizadas, 'errores': errores})
