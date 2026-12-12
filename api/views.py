from django.db import connection
from drf_spectacular.utils import extend_schema, inline_serializer
from rest_framework import serializers
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response


@extend_schema(
    tags=['Salud'],
    responses={
        200: inline_serializer(
            name='HealthResponse',
            fields={
                'status': serializers.CharField(),
                'database': serializers.BooleanField(),
                'service': serializers.CharField(),
                'version': serializers.CharField(),
            },
        )
    },
)
@api_view(['GET'])
@permission_classes([AllowAny])
def health(request):
    """Comprobación de salud del servicio y de la base de datos."""

    db_ok = True
    try:
        connection.ensure_connection()
    except Exception:  # pragma: no cover - depende del entorno
        db_ok = False

    return Response(
        {
            'status': 'ok' if db_ok else 'degraded',
            'database': db_ok,
            'service': 'tasafacil-api',
            'version': '1.0.0',
        }
    )
