from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import PerfilNegocio

User = get_user_model()


class UserSerializer(serializers.ModelSerializer):
    """Serializer de usuario para lectura y actualización de perfil."""

    password = serializers.CharField(
        write_only=True,
        required=False,
        min_length=8,
        style={'input_type': 'password'},
    )

    class Meta:
        model = User
        fields = (
            'id',
            'username',
            'email',
            'first_name',
            'last_name',
            'is_staff',
            'is_active',
            'password',
        )
        read_only_fields = ('id', 'is_staff', 'is_active')

    def validate_email(self, value):
        value = value.strip().lower()
        queryset = User.objects.filter(email__iexact=value)
        if self.instance is not None:
            queryset = queryset.exclude(pk=self.instance.pk)
        if queryset.exists():
            raise serializers.ValidationError('Ya existe un usuario con este correo.')
        return value

    def validate_password(self, value):
        if value:
            validate_password(value)
        return value

    def create(self, validated_data):
        password = validated_data.pop('password', None)
        if not password:
            raise serializers.ValidationError({'password': 'La contraseña es obligatoria.'})
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        PerfilNegocio.objects.get_or_create(user=user)
        return user

    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        user = super().update(instance, validated_data)
        if password:
            user.set_password(password)
            user.save(update_fields=['password'])
        return user


class AdminUserSerializer(UserSerializer):
    """Serializer de usuarios para el CRUD administrativo.

    A diferencia de ``UserSerializer``, permite a un administrador cambiar
    ``is_staff`` e ``is_active``.
    """

    class Meta(UserSerializer.Meta):
        read_only_fields = ('id',)


class RegistroSerializer(serializers.ModelSerializer):
    """Registro público de usuarios con confirmación de contraseña."""

    password = serializers.CharField(write_only=True, min_length=8)
    password2 = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ('username', 'email', 'password', 'password2')

    def validate_email(self, value):
        value = value.strip().lower()
        if User.objects.filter(email__iexact=value).exists():
            raise serializers.ValidationError('Ya existe un usuario con este correo.')
        return value

    def validate_username(self, value):
        value = value.strip()
        if User.objects.filter(username__iexact=value).exists():
            raise serializers.ValidationError('Ese nombre de usuario ya está en uso.')
        return value

    def validate_password(self, value):
        validate_password(value)
        return value

    def validate(self, attrs):
        if attrs['password'] != attrs['password2']:
            raise serializers.ValidationError(
                {'password2': 'Las contraseñas no coinciden.'}
            )
        return attrs

    def create(self, validated_data):
        validated_data.pop('password2')
        password = validated_data.pop('password')
        user = User(**validated_data)
        user.set_password(password)
        user.save()
        PerfilNegocio.objects.get_or_create(user=user)
        return user


class PerfilNegocioSerializer(serializers.ModelSerializer):
    """Perfil comercial asociado al usuario autenticado."""

    user = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = PerfilNegocio
        fields = ('id', 'user', 'nombre_negocio', 'rif', 'telefono', 'logo')
        read_only_fields = ('id', 'user')
