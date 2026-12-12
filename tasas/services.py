"""Servicios de tasas de cambio: consulta, conversión y actualización."""

from datetime import date
from decimal import Decimal, ROUND_HALF_UP

import requests

from .models import Tasa

DOS_DECIMALES = Decimal('0.01')

DOLAR_API_URL = 'https://ve.dolarapi.com/v1/dolares'
EURO_API_URL = 'https://ve.dolarapi.com/v1/euros'

# Mapeo de la fuente del proveedor a las fuentes internas
_FUENTES_DOLAR = {
    'oficial': Tasa.BCV,
    'paralelo': Tasa.BINANCE,
}


def obtener_tasa(fuente, fecha=None):
    """Devuelve la última tasa conocida de una fuente (opcionalmente hasta una fecha)."""

    queryset = Tasa.objects.filter(fuente=fuente)
    if fecha is not None:
        queryset = queryset.filter(fecha__lte=fecha)
    return queryset.order_by('-fecha').first()


def convertir_monto(monto, fuente, direccion='usd_a_bs', fecha=None):
    """Convierte un monto usando la última tasa de la fuente indicada.

    Retorna ``(tasa, resultado)`` o lanza ``ValueError`` si no hay tasa.
    """

    tasa = obtener_tasa(fuente, fecha)
    if tasa is None:
        raise ValueError(f'No hay tasas registradas para la fuente {fuente}.')

    monto = Decimal(monto)
    if direccion == 'usd_a_bs':
        resultado = monto * tasa.valor_bs_por_usd
    else:
        resultado = monto / tasa.valor_bs_por_usd

    return tasa, resultado


def _fetch_json(url):
    response = requests.get(
        url,
        timeout=10,
        headers={'Accept': 'application/json'},
    )
    response.raise_for_status()
    data = response.json()
    if isinstance(data, dict):
        data = data.get('results', [data])
    return data


def _valor(item):
    """Obtiene el valor representativo de un registro del proveedor."""

    for clave in ('promedio', 'venta', 'compra', 'valor'):
        valor = item.get(clave)
        if valor not in (None, ''):
            return Decimal(str(valor))
    return None


def _redondear(valor):
    """Normaliza una tasa a dos decimales (Bs por USD)."""

    return Decimal(valor).quantize(DOS_DECIMALES, rounding=ROUND_HALF_UP)


def actualizar_tasas_desde_proveedor(fecha=None):
    """Actualiza las tasas desde la API pública ``ve.dolarapi.com``.

    Retorna ``(actualizadas, errores)``. No lanza excepciones de red: las
    reporta en ``errores`` para que la vista pueda responder de forma controlada.
    """

    fecha = fecha or date.today()
    actualizadas = []
    errores = []

    try:
        for item in _fetch_json(DOLAR_API_URL):
            fuente = _FUENTES_DOLAR.get(str(item.get('fuente', '')).lower())
            valor = _valor(item)
            if not fuente or valor is None:
                continue
            tasa, creada = Tasa.objects.update_or_create(
                fuente=fuente,
                fecha=fecha,
                defaults={'valor_bs_por_usd': _redondear(valor), 'origen': Tasa.AUTO},
            )
            actualizadas.append(
                {
                    'fuente': tasa.fuente,
                    'valor_bs_por_usd': str(tasa.valor_bs_por_usd),
                    'fecha': tasa.fecha,
                    'creada': creada,
                }
            )
    except Exception as exc:  # pragma: no cover - depende de la red
        errores.append(f'Dólares: {exc}')

    try:
        for item in _fetch_json(EURO_API_URL):
            valor = _valor(item)
            if valor is None:
                continue
            tasa, creada = Tasa.objects.update_or_create(
                fuente=Tasa.EURO,
                fecha=fecha,
                defaults={'valor_bs_por_usd': _redondear(valor), 'origen': Tasa.AUTO},
            )
            actualizadas.append(
                {
                    'fuente': tasa.fuente,
                    'valor_bs_por_usd': str(tasa.valor_bs_por_usd),
                    'fecha': tasa.fecha,
                    'creada': creada,
                }
            )
            break
    except Exception as exc:  # pragma: no cover - depende de la red
        errores.append(f'Euros: {exc}')

    return actualizadas, errores
