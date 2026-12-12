from django.contrib.auth import get_user_model
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import filters, generics, permissions, serializers, status, viewsets
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView

from .models import PerfilNegocio
from .serializers import (
    AdminUserSerializer,
    PerfilNegocioSerializer,
    RegistroSerializer,
    UserSerializer,
)

User = get_user_model()


class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """Incluye los datos del usuario en la respuesta del login."""

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token['email'] = user.email
        token['username'] = user.username
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        data['user'] = UserSerializer(self.user).data
        return data


@extend_schema(tags=['Autenticación'])
class CustomTokenObtainPairView(TokenObtainPairView):
    """Login JWT. El campo de usuario es el correo electrónico."""

    serializer_class = CustomTokenObtainPairSerializer
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'login'


@extend_schema(tags=['Autenticación'])
class RegistroView(generics.CreateAPIView):
    """Registro público de nuevos usuarios."""

    serializer_class = RegistroSerializer
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'login'

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)


@extend_schema(tags=['Autenticación'])
class MeView(generics.RetrieveUpdateAPIView):
    """Datos del usuario autenticado."""

    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


@extend_schema(tags=['Autenticación'])
class PerfilView(generics.RetrieveUpdateAPIView):
    """Perfil de negocio del usuario autenticado."""

    serializer_class = PerfilNegocioSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        perfil, _ = PerfilNegocio.objects.get_or_create(user=self.request.user)
        return perfil


class LogoutView(APIView):
    """Invalida el refresh token (blacklist)."""

    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        tags=['Autenticación'],
        request=inline_serializer(
            name='LogoutRequest',
            fields={'refresh': serializers.CharField()},
        ),
        responses={204: None},
    )
    def post(self, request):
        refresh = request.data.get('refresh')
        if not refresh:
            return Response(
                {'detail': 'Se requiere el refresh token.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        try:
            RefreshToken(refresh).blacklist()
        except TokenError:
            return Response(
                {'detail': 'Token inválido o expirado.'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)


@extend_schema(tags=['Usuarios'])
class UserViewSet(viewsets.ModelViewSet):
    """CRUD de usuarios disponible solo para administradores."""

    queryset = User.objects.all().order_by('email')
    serializer_class = AdminUserSerializer
    permission_classes = [permissions.IsAdminUser]
    filter_backends = (filters.SearchFilter, filters.OrderingFilter)
    search_fields = ('email', 'username', 'first_name', 'last_name')
    ordering_fields = ('email', 'username', 'date_joined')
