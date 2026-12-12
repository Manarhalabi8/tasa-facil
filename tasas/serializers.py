from decimal import Decimal

from rest_framework import serializers

from .models import Tasa


class TasaSerializer(serializers.ModelSerializer):
    """Serializer de tasas de cambio."""

    fuente_display = serializers.CharField(source='get_fuente_display', read_only=True)

    class Meta:
        model = Tasa
        fields = (
            'id',
            'fuente',
            'fuente_display',
            'valor_bs_por_usd',
            'fecha',
            'origen',
            'creada_en',
        )
        read_only_fields = ('id', 'creada_en')

    def validate_valor_bs_por_usd(self, value):
        if value <= 0:
            raise serializers.ValidationError('El valor debe ser mayor que cero.')
        return value


class ConversionSerializer(serializers.Serializer):
    """Datos de entrada para convertir USD <-> Bs."""

    monto = serializers.DecimalField(
        max_digits=18,
        decimal_places=4,
        min_value=Decimal('0.0001'),
    )
    fuente = serializers.ChoiceField(choices=Tasa.FUENTE_CHOICES)
    direccion = serializers.ChoiceField(
        choices=(
            ('usd_a_bs', 'USD a bolívares'),
            ('bs_a_usd', 'Bolívares a USD'),
        ),
        default='usd_a_bs',
    )
    fecha = serializers.DateField(required=False)
