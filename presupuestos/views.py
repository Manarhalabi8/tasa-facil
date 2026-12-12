from drf_spectacular.utils import extend_schema
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.filters import OrderingFilter, SearchFilter
from rest_framework.response import Response

from api.permissions import EsPropietario

from .exports import generar_pdf, generar_xlsx
from .models import Presupuesto
from .serializers import (
    CalculoPresupuestoSerializer,
    PresupuestoSerializer,
)
from .services import calcular_presupuesto


class PresupuestoViewSet(viewsets.ModelViewSet):
    """CRUD de presupuestos del usuario autenticado."""

    queryset = Presupuesto.objects.all()
    serializer_class = PresupuestoSerializer
    permission_classes = [permissions.IsAuthenticated, EsPropietario]
    filter_backends = (SearchFilter, OrderingFilter)
    search_fields = ('nombre',)
    ordering_fields = ('creado_en', 'total_venta_bs', 'ganancia_bs')
    ordering = ('-creado_en',)

    def get_queryset(self):
        user = self.request.user
        if user.is_staff:
            return Presupuesto.objects.all()
        return Presupuesto.objects.filter(usuario=user)

    @extend_schema(tags=['Presupuestos'], request=CalculoPresupuestoSerializer)
    @action(detail=False, methods=['post'], permission_classes=[permissions.AllowAny])
    def calcular(self, request):
        """Calcula un presupuesto sin guardarlo (calculadora efímera)."""

        serializer = CalculoPresupuestoSerializer(
            data=request.data,
            context={'request': request},
        )
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        try:
            resultado = calcular_presupuesto(
                data['items'],
                data['tasa_venta_valor'],
                data.get('modo', Presupuesto.PORCENTAJE),
                data.get('porcentaje_ganancia_objetivo'),
                data.get('precio_venta_usd_total'),
            )
        except ValueError as exc:
            return Response(
                {'detail': str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        return Response(resultado)

    @extend_schema(tags=['Presupuestos'], request=None, responses=PresupuestoSerializer)
    @action(detail=True, methods=['post'])
    def recalcular(self, request, pk=None):
        """Recalcula un presupuesto guardado usando sus ítems actuales."""

        presupuesto = self.get_object()
        items = [
            {
                'producto': item.producto,
                'nombre_snapshot': item.nombre_snapshot,
                'costo_usd_unitario': item.costo_usd_unitario,
                'cantidad': item.cantidad,
                'tasa_compra_fuente': item.tasa_compra_fuente,
                'tasa_compra_valor': item.tasa_compra_valor,
                'precio_venta_usd_unitario': item.precio_venta_usd_unitario,
                'porcentaje_ganancia': item.porcentaje_ganancia,
            }
            for item in presupuesto.items.all()
        ]

        try:
            resultado = calcular_presupuesto(
                items,
                presupuesto.tasa_venta_valor,
                presupuesto.modo,
                presupuesto.porcentaje_ganancia_objetivo,
                presupuesto.precio_venta_usd_total,
            )
        except ValueError as exc:
            return Response(
                {'detail': str(exc)},
                status=status.HTTP_400_BAD_REQUEST,
            )

        presupuesto.total_costo_bs = resultado['total_costo_bs']
        presupuesto.total_venta_bs = resultado['total_venta_bs']
        presupuesto.ganancia_bs = resultado['ganancia_bs']
        presupuesto.porcentaje_ganancia_real = resultado['porcentaje_ganancia_real']
        presupuesto.venta_a_perdida = resultado['venta_a_perdida']
        presupuesto.save()

        return Response(self.get_serializer(presupuesto).data)

    @extend_schema(tags=['Presupuestos'])
    @action(detail=True, methods=['get'])
    def export_pdf(self, request, pk=None):
        """Exporta el presupuesto a PDF."""

        return generar_pdf(self.get_object())

    @extend_schema(tags=['Presupuestos'])
    @action(detail=False, methods=['get'])
    def export_xlsx(self, request):
        """Exporta el listado de presupuestos a Excel."""

        queryset = self.filter_queryset(self.get_queryset())
        return generar_xlsx(queryset)
