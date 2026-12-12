from rest_framework import serializers

from .models import Producto


class ProductoSerializer(serializers.ModelSerializer):
    """Serializer del catálogo personal de productos."""

    usuario = serializers.StringRelatedField(read_only=True)
    unidad_medida_display = serializers.CharField(
        source='get_unidad_medida_display',
        read_only=True,
    )

    class Meta:
        model = Producto
        fields = (
            'id',
            'nombre',
            'costo_usd',
            'unidad_medida',
            'unidad_medida_display',
            'proveedor',
            'activo',
            'creado_en',
            'usuario',
        )
        read_only_fields = ('id', 'creado_en', 'usuario')

    def validate_nombre(self, value):
        value = value.strip()
        if not value:
            raise serializers.ValidationError('El nombre es obligatorio.')
        return value

    def validate_costo_usd(self, value):
        if value <= 0:
            raise serializers.ValidationError('El costo debe ser mayor que cero.')
        return value

    def validate(self, attrs):
        request = self.context.get('request')
        user = getattr(request, 'user', None)
        if not user or not user.is_authenticated:
            return attrs

        nombre = attrs.get('nombre', getattr(self.instance, 'nombre', None))
        if not nombre:
            return attrs

        queryset = Producto.objects.filter(usuario=user, nombre__iexact=nombre)
        if self.instance is not None:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise serializers.ValidationError(
                {'nombre': 'Ya tienes un producto con ese nombre.'}
            )
        return attrs
