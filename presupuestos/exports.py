"""Generación de exportaciones PDF y Excel de presupuestos."""

from io import BytesIO

from django.http import FileResponse

MODO_ETIQUETAS = {
    'ITEM': 'Por ítem',
    'PRECIO': 'Precio',
    'PORCENTAJE': 'Porcentaje',
}


def generar_pdf(presupuesto):
    """Genera un PDF con el detalle del presupuesto."""

    from reportlab.lib.pagesizes import letter
    from reportlab.lib.units import cm
    from reportlab.pdfgen import canvas

    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    ancho, alto = letter
    x = 2 * cm
    y = alto - 2 * cm

    pdf.setFont('Helvetica-Bold', 16)
    pdf.drawString(x, y, 'TasaFácil - Presupuesto')

    y -= 0.8 * cm
    pdf.setFont('Helvetica', 10)

    perfil = getattr(presupuesto.usuario, 'perfil', None)
    if perfil is not None and perfil.nombre_negocio:
        pdf.drawString(x, y, perfil.nombre_negocio)
        y -= 0.5 * cm
        datos_negocio = ' | '.join(
            dato
            for dato in (
                f'RIF: {perfil.rif}' if perfil.rif else '',
                f'Tel: {perfil.telefono}' if perfil.telefono else '',
            )
            if dato
        )
        if datos_negocio:
            pdf.drawString(x, y, datos_negocio)
            y -= 0.5 * cm

    pdf.drawString(x, y, f'Presupuesto: {presupuesto.nombre}')
    y -= 0.5 * cm
    pdf.drawString(x, y, f'Usuario: {presupuesto.usuario.email}')
    y -= 0.5 * cm
    pdf.drawString(
        x,
        y,
        f'Tasa de venta: {presupuesto.tasa_venta_valor} Bs/USD '
        f'({presupuesto.tasa_venta_fuente})',
    )

    y -= 0.8 * cm
    pdf.setFont('Helvetica-Bold', 11)
    pdf.drawString(x, y, 'Ítems')
    y -= 0.5 * cm
    pdf.setFont('Helvetica', 9)

    for item in presupuesto.items.all():
        if y < 3 * cm:
            pdf.showPage()
            y = alto - 2 * cm
            pdf.setFont('Helvetica', 9)
        detalle = (
            f'{item.nombre_snapshot} | {item.cantidad} x '
            f'${item.costo_usd_unitario} = '
            f'Bs {item.subtotal_bs:.2f}'
        )
        if item.precio_venta_usd_unitario is not None:
            venta_bs = item.subtotal_venta_bs
            detalle += (
                f' | venta ${item.precio_venta_usd_unitario}'
                f' = Bs {venta_bs:.2f}'
            )
        pdf.drawString(x, y, detalle)
        y -= 0.45 * cm

    y -= 0.5 * cm
    pdf.setFont('Helvetica-Bold', 11)
    pdf.drawString(x, y, f'Total costo: Bs {presupuesto.total_costo_bs}')
    y -= 0.5 * cm
    pdf.drawString(x, y, f'Total venta: Bs {presupuesto.total_venta_bs}')
    y -= 0.5 * cm
    pdf.drawString(x, y, f'Ganancia: Bs {presupuesto.ganancia_bs}')
    y -= 0.5 * cm
    pdf.drawString(
        x,
        y,
        f'Porcentaje de ganancia: {presupuesto.porcentaje_ganancia_real}%',
    )

    if presupuesto.venta_a_perdida:
        y -= 0.5 * cm
        pdf.setFillColorRGB(0.8, 0, 0)
        pdf.drawString(x, y, 'ALERTA: el presupuesto se vende a pérdida.')

    pdf.save()
    buffer.seek(0)

    return FileResponse(
        buffer,
        as_attachment=True,
        filename=f'presupuesto_{presupuesto.pk}.pdf',
        content_type='application/pdf',
    )


def generar_xlsx(presupuestos):
    """Genera un Excel con el listado de presupuestos."""

    from openpyxl import Workbook

    libro = Workbook()
    hoja = libro.active
    hoja.title = 'Presupuestos'

    hoja.append(
        [
            'ID',
            'Nombre',
            'Usuario',
            'Modo',
            'Total costo Bs',
            'Total venta Bs',
            'Ganancia Bs',
            '% Ganancia',
            'Venta a pérdida',
            'Creado',
        ]
    )

    for presupuesto in presupuestos:
        hoja.append(
            [
                presupuesto.pk,
                presupuesto.nombre,
                presupuesto.usuario.email,
                MODO_ETIQUETAS.get(presupuesto.modo, presupuesto.modo),
                float(presupuesto.total_costo_bs),
                float(presupuesto.total_venta_bs),
                float(presupuesto.ganancia_bs),
                float(presupuesto.porcentaje_ganancia_real),
                'Sí' if presupuesto.venta_a_perdida else 'No',
                presupuesto.creado_en.isoformat(),
            ]
        )

    buffer = BytesIO()
    libro.save(buffer)
    buffer.seek(0)

    return FileResponse(
        buffer,
        as_attachment=True,
        filename='presupuestos.xlsx',
        content_type=(
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        ),
    )
