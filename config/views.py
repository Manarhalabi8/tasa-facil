import mimetypes
from pathlib import Path

from django.conf import settings
from django.http import FileResponse, Http404
from django.shortcuts import render


def home(request):
    """Vista de la página principal pública clásica.

    Se conserva en /inicio/ como versión con plantillas. La raíz del sitio
    sirve la SPA de React (ver ``spa``).
    """
    return render(request, 'home.html')


def spa(request, path=''):
    """Sirve la SPA compilada por Vite (``frontend/dist``).

    - Si el archivo solicitado existe en el build, lo devuelve (assets, etc.).
    - Si no existe, devuelve ``index.html`` para que React Router resuelva la
      ruta en el cliente (deep links como /tasas o /presupuestos).
    """

    dist = Path(settings.SPA_DIST_DIR).resolve()
    index = dist / 'index.html'

    if path:
        archivo = (dist / path).resolve()
        if archivo.is_file() and dist in archivo.parents:
            content_type, _ = mimetypes.guess_type(str(archivo))
            response = FileResponse(
                archivo.open('rb'),
                content_type=content_type or 'application/octet-stream',
            )
            if path.startswith('assets/'):
                # Los archivos de Vite llevan hash en el nombre: cacheables.
                response['Cache-Control'] = 'public, max-age=31536000, immutable'
            return response

        if path.startswith('assets/'):
            raise Http404('Asset no encontrado en el build de la SPA.')

    if not index.is_file():
        raise Http404(
            'La SPA no está compilada. Ejecuta el build del frontend '
            '(servicio spa_build o `npm run build`).'
        )

    response = FileResponse(index.open('rb'), content_type='text/html')
    response['Cache-Control'] = 'no-cache'
    return response
