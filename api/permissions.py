from rest_framework.permissions import SAFE_METHODS, BasePermission


class EsPropietario(BasePermission):
    """Permite el acceso solo al usuario dueño del objeto.

    El modelo debe exponer el propietario en ``usuario`` o ``user``.
    Los miembros del staff pueden acceder a cualquier objeto.
    """

    message = 'No tienes permiso para acceder a este recurso.'

    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.user.is_staff:
            return True
        propietario = getattr(obj, 'usuario', None) or getattr(obj, 'user', None)
        return propietario == request.user


class EsAdminOReadOnly(BasePermission):
    """Lectura pública; escritura solo para administradores."""

    message = 'Solo un administrador puede modificar este recurso.'

    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_authenticated and request.user.is_staff)
