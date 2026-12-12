from decimal import Decimal

from django.db import transaction
from rest_framework import serializers

from productos.models import Producto

from .models import ItemPresupuesto, Presupuesto
from .services import calcular_presupuesto


class ItemPresupuestoSerializer(serializers.ModelSerializer):
    """Ítem de un presupuesto (producto del catálogo o ítem manual)."""

    subtotal_usd = serializers.DecimalField(
        max_digits=16,
        decimal_places=2,
        read_only=True,
    )
    subtotal_bs = serializers.DecimalField(
        max_digits=18,
        decimal_places=2,
        read_only=True,
    )
    subtotal_venta_usd = serializers.DecimalField(
        max_digits=16,
        decimal_places=2,
        read_only=True,
        allow_null=True,
    )
    subtotal_venta_bs = serializers.DecimalField(
        max_digits=18,
        decimal_places=2,
        read_only=True,
        allow_null=True,
    )

    class Meta:
        model = ItemPresupuesto
        fields = (
            'id',
            'producto',
            'nombre_snapshot',
            'costo_usd_unitario',
            'cantidad',
            'tasa_compra_fuente',
            'tasa_compra_valor',
            'precio_venta_usd_unitario',
            'porcentaje_ganancia',
            'subtotal_usd',
            'subtotal_bs',
            'subtotal_venta_usd',
            'subtotal_venta_bs',
        )
        read_only_fields = ('id',)

    def validate_producto(self, value):
        request = self.context.get('request')
        user = getattr(request, 'user', None)
        if value is not None and user and user.is_authenticated and not user.is_staff:
            if value.usuario_id != user.id:
                raise serializers.ValidationError(
                    'El producto no pertenece a tu catálogo.'
                )
        return value

    def validate_costo_usd_unitario(self, value):
        if value <= 0:
            raise serializers.ValidationError('El costo debe ser mayor que cero.')
        return value

    def validate_cantidad(self, value):
        if value <= 0:
            raise serializers.ValidationError('La cantidad debe ser mayor que cero.')
        return value

    def validate_tasa_compra_valor(self, value):
        if value <= 0:
            raise serializers.ValidationError('La tasa de compra debe ser mayor que cero.')
        return value

    def validate_precio_venta_usd_unitario(self, value):
        if value is not None and value <= 0:
            raise serializers.ValidationError(
                'El precio de venta debe ser mayor que cero.'
            )
        return value


class PresupuestoSerializer(serializers.ModelSerializer):
    """Presupuesto con ítems anidados y resultados calculados."""

    items = ItemPresupuestoSerializer(many=True)
    usuario = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = Presupuesto
        fields = (
            'id',
            'nombre',
            'usuario',
            'tasa_venta_fuente',
            'tasa_venta_valor',
            'modo',
            'porcentaje_ganancia_objetivo',
            'precio_venta_usd_total',
            'total_costo_bs',
            'total_venta_bs',
            'ganancia_bs',
            'porcentaje_ganancia_real',
            'venta_a_perdida',
            'items',
            'creado_en',
            'actualizado_en',
        )
        read_only_fields = (
            'id',
            'usuario',
            'total_costo_bs',
            'total_venta_bs',
            'ganancia_bs',
            'porcentaje_ganancia_real',
            'venta_a_perdida',
            'creado_en',
            'actualizado_en',
        )

    def validate(self, attrs):
        modo = attrs.get('modo', getattr(self.instance, 'modo', Presupuesto.PORCENTAJE))
        porcentaje = attrs.get(
            'porcentaje_ganancia_objetivo',
            getattr(self.instance, 'porcentaje_ganancia_objetivo', None),
        )
        precio = attrs.get(
            'precio_venta_usd_total',
            getattr(self.instance, 'precio_venta_usd_total', None),
        )

        if modo == Presupuesto.ITEM:
            items = attrs.get('items')
            if items is not None:
                for indice, item in enumerate(items, start=1):
                    if (
                        item.get('precio_venta_usd_unitario') is None
                        and item.get('porcentaje_ganancia') is None
                    ):
                        raise serializers.ValidationError(
                            {
                                'items': (
                                    f'El ítem {indice} necesita un precio de venta '
                                    'o un porcentaje de ganancia.'
                                )
                            }
                        )
        elif modo == Presupuesto.PRECIO and precio is None:
            raise serializers.ValidationError(
                {'precio_venta_usd_total': 'Debes indicar el precio de venta total en USD.'}
            )
        elif modo == Presupuesto.PORCENTAJE and porcentaje is None:
            raise serializers.ValidationError(
                {'porcentaje_ganancia_objetivo': 'Debes indicar el porcentaje objetivo.'}
            )

        if 'items' in attrs and not attrs['items']:
            raise serializers.ValidationError(
                {'items': 'El presupuesto debe tener al menos un ítem.'}
            )

        return attrs

    @staticmethod
    def _normalizar_items(items_data, resultados):
        """Guarda precio y porcentaje calculados en cada ítem del modo ITEM."""

        for item_data, detalle in zip(items_data, resultados['items']):
            item_data['precio_venta_usd_unitario'] = Decimal(
                detalle['precio_venta_usd_unitario']
            )
            item_data['porcentaje_ganancia'] = Decimal(
                detalle['porcentaje_ganancia']
            )

    def create(self, validated_data):
        items_data = validated_data.pop('items')
        request = self.context['request']
        modo = validated_data.get('modo', Presupuesto.PORCENTAJE)

        resultados = calcular_presupuesto(
            items_data,
            validated_data['tasa_venta_valor'],
            modo,
            validated_data.get('porcentaje_ganancia_objetivo'),
            validated_data.get('precio_venta_usd_total'),
        )

        if modo == Presupuesto.ITEM:
            self._normalizar_items(items_data, resultados)
            validated_data['precio_venta_usd_total'] = resultados['total_venta_usd']

        with transaction.atomic():
            presupuesto = Presupuesto.objects.create(
                usuario=request.user,
                **validated_data,
            )
            for item_data in items_data:
                ItemPresupuesto.objects.create(presupuesto=presupuesto, **item_data)
            self._aplicar_resultados(presupuesto, resultados)
            presupuesto.save()

        return presupuesto

    def update(self, instance, validated_data):
        items_proporcionados = 'items' in self.initial_data
        items_data = validated_data.pop('items', None)

        if items_data is None:
            items_data = [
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
                for item in instance.items.all()
            ]

        tasa_venta_valor = validated_data.get(
            'tasa_venta_valor', instance.tasa_venta_valor
        )
        modo = validated_data.get('modo', instance.modo)
        porcentaje = validated_data.get(
            'porcentaje_ganancia_objetivo',
            instance.porcentaje_ganancia_objetivo,
        )
        precio = validated_data.get(
            'precio_venta_usd_total',
            instance.precio_venta_usd_total,
        )

        resultados = calcular_presupuesto(
            items_data,
            tasa_venta_valor,
            modo,
            porcentaje,
            precio,
        )

        if modo == Presupuesto.ITEM:
            self._normalizar_items(items_data, resultados)
            validated_data['precio_venta_usd_total'] = resultados['total_venta_usd']

        with transaction.atomic():
            for attr, value in validated_data.items():
                setattr(instance, attr, value)
            if items_proporcionados:
                instance.items.all().delete()
                for item_data in items_data:
                    ItemPresupuesto.objects.create(
                        presupuesto=instance,
                        **item_data,
                    )
            self._aplicar_resultados(instance, resultados)
            instance.save()

        return instance

    @staticmethod
    def _aplicar_resultados(presupuesto, resultados):
        presupuesto.total_costo_bs = resultados['total_costo_bs']
        presupuesto.total_venta_bs = resultados['total_venta_bs']
        presupuesto.ganancia_bs = resultados['ganancia_bs']
        presupuesto.porcentaje_ganancia_real = resultados['porcentaje_ganancia_real']
        presupuesto.venta_a_perdida = resultados['venta_a_perdida']


class CalculoItemSerializer(serializers.Serializer):
    """Ítem de entrada para el cálculo efímero (sin guardar)."""

    nombre_snapshot = serializers.CharField(max_length=120)
    producto = serializers.PrimaryKeyRelatedField(
        queryset=Producto.objects.all(),
        required=False,
        allow_null=True,
    )
    costo_usd_unitario = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal('0.01'),
    )
    cantidad = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal('0.01'),
        default=Decimal('1'),
    )
    tasa_compra_fuente = serializers.ChoiceField(
        choices=ItemPresupuesto.TASA_COMPRA_FUENTE_CHOICES,
    )
    tasa_compra_valor = serializers.DecimalField(
        max_digits=14,
        decimal_places=2,
        min_value=Decimal('0.01'),
    )
    precio_venta_usd_unitario = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        min_value=Decimal('0.01'),
        required=False,
        allow_null=True,
    )
    porcentaje_ganancia = serializers.DecimalField(
        max_digits=6,
        decimal_places=2,
        required=False,
        allow_null=True,
    )

    def validate_producto(self, value):
        request = self.context.get('request')
        user = getattr(request, 'user', None)
        if value is not None and user and user.is_authenticated and not user.is_staff:
            if value.usuario_id != user.id:
                raise serializers.ValidationError(
                    'El producto no pertenece a tu catálogo.'
                )
        return value


class CalculoPresupuestoSerializer(serializers.Serializer):
    """Datos de entrada para calcular un presupuesto sin guardarlo."""

    items = CalculoItemSerializer(many=True, allow_empty=False)
    tasa_venta_fuente = serializers.ChoiceField(
        choices=Presupuesto.TASA_VENTA_FUENTE_CHOICES,
    )
    tasa_venta_valor = serializers.DecimalField(
        max_digits=14,
        decimal_places=2,
        min_value=Decimal('0.01'),
    )
    modo = serializers.ChoiceField(
        choices=Presupuesto.MODO_CHOICES,
        default=Presupuesto.PORCENTAJE,
    )
    porcentaje_ganancia_objetivo = serializers.DecimalField(
        max_digits=6,
        decimal_places=2,
        required=False,
        allow_null=True,
    )
    precio_venta_usd_total = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        required=False,
        allow_null=True,
    )

    def validate(self, attrs):
        modo = attrs.get('modo', Presupuesto.PORCENTAJE)

        if modo == Presupuesto.ITEM:
            for indice, item in enumerate(attrs.get('items') or [], start=1):
                if (
                    item.get('precio_venta_usd_unitario') is None
                    and item.get('porcentaje_ganancia') is None
                ):
                    raise serializers.ValidationError(
                        {
                            'items': (
                                f'El ítem {indice} necesita un precio de venta '
                                'o un porcentaje de ganancia.'
                            )
                        }
                    )
        elif modo == Presupuesto.PRECIO:
            if attrs.get('precio_venta_usd_total') is None:
                raise serializers.ValidationError(
                    {
                        'precio_venta_usd_total': (
                            'Debes indicar el precio de venta total en USD.'
                        )
                    }
                )
        elif attrs.get('porcentaje_ganancia_objetivo') is None:
            raise serializers.ValidationError(
                {
                    'porcentaje_ganancia_objetivo': (
                        'Debes indicar el porcentaje de ganancia objetivo.'
                    )
                }
            )
        return attrs
