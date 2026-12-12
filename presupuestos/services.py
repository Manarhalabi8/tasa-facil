"""Lógica de negocio para el cálculo de presupuestos."""

from decimal import Decimal, ROUND_HALF_UP

from tasas.models import Tasa

CIEN = Decimal('100')
DOS_DECIMALES = Decimal('0.01')
FUENTES_REFERENCIA = ('BCV', 'Euro', 'Binance')


def _dec(valor):
    """Convierte de forma segura a Decimal."""

    if isinstance(valor, Decimal):
        return valor
    return Decimal(str(valor))


def _q(valor, exponente=DOS_DECIMALES):
    return _dec(valor).quantize(exponente, rounding=ROUND_HALF_UP)


def obtener_tasas_referencia():
    """Última tasa disponible por cada fuente de referencia."""

    referencias = {}
    for fuente in FUENTES_REFERENCIA:
        tasa = Tasa.objects.filter(fuente=fuente).order_by('-fecha').first()
        referencias[fuente] = tasa.valor_bs_por_usd if tasa else None
    return referencias


def calcular_presupuesto(
    items,
    tasa_venta_valor,
    modo,
    porcentaje_objetivo=None,
    precio_venta_usd_total=None,
    tasas_referencia=None,
):
    """Calcula totales, ganancia y alerta de pérdida de un presupuesto.

    ``items`` es una lista de diccionarios con ``costo_usd_unitario``,
    ``cantidad`` y ``tasa_compra_valor``. En el modo ``ITEM`` cada ítem
    aporta su propio ``precio_venta_usd_unitario`` (o su
    ``porcentaje_ganancia``). Retorna un diccionario con los resultados
    listos para asignarse al modelo.
    """

    tasa_venta_valor = _dec(tasa_venta_valor)
    if tasa_venta_valor <= 0:
        raise ValueError('La tasa de venta debe ser mayor que cero.')

    es_por_item = modo == 'ITEM'
    total_costo_bs = Decimal('0')
    total_venta_bs = Decimal('0')
    total_venta_usd = Decimal('0')
    detalle_items = []

    for item in items:
        costo = _dec(item['costo_usd_unitario'])
        cantidad = _dec(item['cantidad'])
        tasa_compra = _dec(item['tasa_compra_valor'])

        if costo <= 0 or cantidad <= 0 or tasa_compra <= 0:
            raise ValueError(
                'El costo, la cantidad y la tasa de compra deben ser mayores que cero.'
            )

        subtotal_usd = costo * cantidad
        subtotal_bs = subtotal_usd * tasa_compra
        total_costo_bs += subtotal_bs

        detalle = {
            'nombre_snapshot': item.get('nombre_snapshot', ''),
            'producto': getattr(item.get('producto'), 'pk', item.get('producto')),
            'costo_usd_unitario': str(_q(costo)),
            'cantidad': str(_q(cantidad)),
            'tasa_compra_fuente': item.get('tasa_compra_fuente', ''),
            'tasa_compra_valor': str(_q(tasa_compra)),
            'subtotal_usd': str(_q(subtotal_usd)),
            'subtotal_bs': str(_q(subtotal_bs)),
        }

        if es_por_item:
            precio = item.get('precio_venta_usd_unitario')
            porcentaje = item.get('porcentaje_ganancia')

            if precio is None and porcentaje is None:
                raise ValueError(
                    'Cada ítem debe tener un precio de venta o un porcentaje de ganancia.'
                )

            if precio is None:
                precio = costo * (Decimal('1') + _dec(porcentaje) / CIEN)

            precio = _dec(precio)
            if precio <= 0:
                raise ValueError(
                    'El precio de venta de cada ítem debe ser mayor que cero.'
                )

            if porcentaje is None:
                porcentaje = ((precio - costo) / costo) * CIEN

            venta_usd = precio * cantidad
            venta_bs = venta_usd * tasa_venta_valor
            total_venta_usd += venta_usd
            total_venta_bs += venta_bs

            detalle.update(
                {
                    'precio_venta_usd_unitario': str(_q(precio)),
                    'porcentaje_ganancia': str(_q(porcentaje)),
                    'subtotal_venta_usd': str(_q(venta_usd)),
                    'subtotal_venta_bs': str(_q(venta_bs)),
                }
            )

        detalle_items.append(detalle)

    if es_por_item:
        pass
    elif modo == 'PRECIO':
        if precio_venta_usd_total is None:
            raise ValueError('Debes indicar el precio de venta total en USD.')
        total_venta_usd = _dec(precio_venta_usd_total)
        total_venta_bs = total_venta_usd * tasa_venta_valor
    else:
        if porcentaje_objetivo is None:
            raise ValueError('Debes indicar el porcentaje de ganancia objetivo.')
        total_venta_bs = total_costo_bs * (
            Decimal('1') + _dec(porcentaje_objetivo) / CIEN
        )
        total_venta_usd = (
            total_venta_bs / tasa_venta_valor if tasa_venta_valor else Decimal('0')
        )

    ganancia_bs = total_venta_bs - total_costo_bs
    porcentaje_real = (
        (ganancia_bs / total_costo_bs) * CIEN if total_costo_bs else Decimal('0')
    )

    referencias = (
        tasas_referencia
        if tasas_referencia is not None
        else obtener_tasas_referencia()
    )
    ganancia_usd = {}
    for fuente, valor in referencias.items():
        ganancia_usd[fuente] = (
            str(_q(ganancia_bs / valor)) if valor else None
        )

    return {
        'total_costo_bs': _q(total_costo_bs),
        'total_venta_bs': _q(total_venta_bs),
        'total_venta_usd': _q(total_venta_usd),
        'ganancia_bs': _q(ganancia_bs),
        'porcentaje_ganancia_real': _q(porcentaje_real),
        'venta_a_perdida': ganancia_bs <= 0,
        'ganancia_usd': ganancia_usd,
        'items': detalle_items,
    }
