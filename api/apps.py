from django.apps import AppConfig


class ApiConfig(AppConfig):
    """Configuración de la app transversal de la API REST."""

    default_auto_field = 'django.db.models.BigAutoField'
    name = 'api'
    verbose_name = 'API REST'
