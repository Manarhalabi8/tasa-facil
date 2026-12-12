from decimal import Decimal

from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from .models import Presupuesto
from .services import calcular_presupuesto

User = get_user_model()

REFERENCIAS = {
    'BCV': Decimal('40'),
    'Euro': Decimal('45'),
    'Binance': Decimal('42'),
}


class CalculoPresupuestoServiceTests(TestCase):
    """Pruebas de la lógica pura de cálculo."""

    def test_modo_porcentaje_calcula_totales(self):
        resultado = calcular_presupuesto(
            items=[
                {
                    'nombre_snapshot': 'Harina',
                    'costo_usd_unitario': Decimal('1.00'),
                    'cantidad': Decimal('2'),
                    'tasa_compra_fuente': 'BCV',
                    'tasa_compra_valor': Decimal('30'),
                }
            ],
            tasa_venta_valor=Decimal('40'),
            modo=Presupuesto.PORCENTAJE,
            porcentaje_objetivo=Decimal('50'),
            tasas_referencia=REFERENCIAS,
        )

        self.assertEqual(resultado['total_costo_bs'], Decimal('60.00'))
        self.assertEqual(resultado['total_venta_bs'], Decimal('90.00'))
        self.assertEqual(resultado['ganancia_bs'], Decimal('30.00'))
        self.assertEqual(resultado['porcentaje_ganancia_real'], Decimal('50.00'))
        self.assertFalse(resultado['venta_a_perdida'])
        self.assertEqual(resultado['ganancia_usd']['BCV'], '0.75')

    def test_modo_precio_detecta_venta_a_perdida(self):
        resultado = calcular_presupuesto(
            items=[
                {
                    'nombre_snapshot': 'Producto',
                    'costo_usd_unitario': Decimal('10'),
                    'cantidad': Decimal('1'),
                    'tasa_compra_fuente': 'BCV',
                    'tasa_compra_valor': Decimal('30'),
                }
            ],
            tasa_venta_valor=Decimal('40'),
            modo=Presupuesto.PRECIO,
            precio_venta_usd_total=Decimal('5'),
            tasas_referencia=REFERENCIAS,
        )

        self.assertEqual(resultado['total_costo_bs'], Decimal('300.00'))
        self.assertEqual(resultado['total_venta_bs'], Decimal('200.00'))
        self.assertEqual(resultado['ganancia_bs'], Decimal('-100.00'))
        self.assertTrue(resultado['venta_a_perdida'])

    def test_modo_item_suma_precios_por_item(self):
        resultado = calcular_presupuesto(
            items=[
                {
                    'nombre_snapshot': 'Harina',
                    'costo_usd_unitario': Decimal('1.00'),
                    'cantidad': Decimal('2'),
                    'tasa_compra_fuente': 'BCV',
                    'tasa_compra_valor': Decimal('30'),
                    'precio_venta_usd_unitario': Decimal('2.00'),
                },
                {
                    'nombre_snapshot': 'Cafe',
                    'costo_usd_unitario': Decimal('5.00'),
                    'cantidad': Decimal('1'),
                    'tasa_compra_fuente': 'BCV',
                    'tasa_compra_valor': Decimal('30'),
                    'porcentaje_ganancia': Decimal('20'),
                },
            ],
            tasa_venta_valor=Decimal('40'),
            modo=Presupuesto.ITEM,
            tasas_referencia=REFERENCIAS,
        )

        # Costo: 1*2*30 + 5*30 = 210 Bs.
        # Venta: harina 2*2*40 = 160; cafe 6*40 = 240; total 400 Bs.
        self.assertEqual(resultado['total_costo_bs'], Decimal('210.00'))
        self.assertEqual(resultado['total_venta_bs'], Decimal('400.00'))
        self.assertEqual(resultado['ganancia_bs'], Decimal('190.00'))
        self.assertEqual(
            resultado['items'][0]['precio_venta_usd_unitario'], '2.00'
        )
        self.assertEqual(
            resultado['items'][1]['precio_venta_usd_unitario'], '6.00'
        )


class PresupuestoAPITests(TestCase):
    """Pruebas de integración de los endpoints de presupuestos."""

    def setUp(self):
        self.user = User.objects.create_user(
            username='emprendedor',
            email='emprendedor@example.com',
            password='clave-segura-123',
        )
        self.client = APIClient()
        self.client.force_authenticate(self.user)

    def _payload(self):
        return {
            'nombre': 'Compra de prueba',
            'tasa_venta_fuente': 'BCV',
            'tasa_venta_valor': '40',
            'modo': 'PORCENTAJE',
            'porcentaje_ganancia_objetivo': '50',
            'items': [
                {
                    'nombre_snapshot': 'Harina',
                    'costo_usd_unitario': '1.00',
                    'cantidad': '2',
                    'tasa_compra_fuente': 'BCV',
                    'tasa_compra_valor': '30',
                }
            ],
        }

    def test_crear_presupuesto_calcula_resultados(self):
        response = self.client.post(
            '/api/v1/presupuestos/',
            self._payload(),
            format='json',
        )

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(Decimal(response.data['total_costo_bs']), Decimal('60.00'))
        self.assertEqual(Decimal(response.data['total_venta_bs']), Decimal('90.00'))
        self.assertEqual(Decimal(response.data['ganancia_bs']), Decimal('30.00'))
        self.assertTrue(
            Presupuesto.objects.filter(usuario=self.user, nombre='Compra de prueba').exists()
        )

    def test_crear_sin_modo_usa_porcentaje_por_defecto(self):
        payload = self._payload()
        payload.pop('modo')
        payload['porcentaje_ganancia_objetivo'] = '25'

        response = self.client.post(
            '/api/v1/presupuestos/',
            payload,
            format='json',
        )

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data['modo'], 'PORCENTAJE')
        self.assertEqual(Decimal(response.data['total_venta_bs']), Decimal('75.00'))

    def test_calcular_efimero_no_guarda(self):
        payload = self._payload()
        payload.pop('nombre')

        response = self.client.post(
            '/api/v1/presupuestos/calcular/',
            payload,
            format='json',
        )

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(Decimal(response.data['ganancia_bs']), Decimal('30.00'))
        self.assertEqual(Presupuesto.objects.count(), 0)

    def test_actualizar_reemplaza_items(self):
        creado = self.client.post(
            '/api/v1/presupuestos/',
            self._payload(),
            format='json',
        )
        presupuesto_id = creado.data['id']

        nuevos_items = [
            {
                'nombre_snapshot': 'Azucar',
                'costo_usd_unitario': '2.00',
                'cantidad': '1',
                'tasa_compra_fuente': 'BCV',
                'tasa_compra_valor': '30',
            },
            {
                'nombre_snapshot': 'Cafe',
                'costo_usd_unitario': '5.00',
                'cantidad': '2',
                'tasa_compra_fuente': 'BCV',
                'tasa_compra_valor': '30',
            },
        ]

        response = self.client.patch(
            f'/api/v1/presupuestos/{presupuesto_id}/',
            {'items': nuevos_items},
            format='json',
        )

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(len(response.data['items']), 2)
        self.assertEqual(
            {item['nombre_snapshot'] for item in response.data['items']},
            {'Azucar', 'Cafe'},
        )
        # Costo: 2*30 + 5*2*30 = 60 + 300 = 360 Bs; venta con 50% = 540 Bs.
        self.assertEqual(Decimal(response.data['total_costo_bs']), Decimal('360.00'))
        self.assertEqual(Decimal(response.data['total_venta_bs']), Decimal('540.00'))

    def test_exportar_pdf_y_excel(self):
        creado = self.client.post(
            '/api/v1/presupuestos/',
            self._payload(),
            format='json',
        )
        presupuesto_id = creado.data['id']

        pdf = self.client.get(
            f'/api/v1/presupuestos/{presupuesto_id}/export_pdf/'
        )
        self.assertEqual(pdf.status_code, 200)
        self.assertEqual(pdf['Content-Type'], 'application/pdf')
        contenido_pdf = b''.join(pdf.streaming_content)
        self.assertTrue(contenido_pdf.startswith(b'%PDF'))

        xlsx = self.client.get('/api/v1/presupuestos/export_xlsx/')
        self.assertEqual(xlsx.status_code, 200)
        contenido_xlsx = b''.join(xlsx.streaming_content)
        self.assertTrue(contenido_xlsx.startswith(b'PK'))

    def test_crear_presupuesto_por_item(self):
        payload = {
            'nombre': 'Presupuesto por item',
            'tasa_venta_fuente': 'BCV',
            'tasa_venta_valor': '40',
            'modo': 'ITEM',
            'items': [
                {
                    'nombre_snapshot': 'Harina',
                    'costo_usd_unitario': '1.00',
                    'cantidad': '2',
                    'tasa_compra_fuente': 'BCV',
                    'tasa_compra_valor': '30',
                    'precio_venta_usd_unitario': '2.00',
                    'porcentaje_ganancia': '100.00',
                }
            ],
        }

        response = self.client.post(
            '/api/v1/presupuestos/',
            payload,
            format='json',
        )

        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(response.data['modo'], 'ITEM')
        self.assertEqual(Decimal(response.data['total_costo_bs']), Decimal('60.00'))
        self.assertEqual(Decimal(response.data['total_venta_bs']), Decimal('160.00'))
        self.assertEqual(Decimal(response.data['ganancia_bs']), Decimal('100.00'))
        self.assertEqual(
            response.data['items'][0]['precio_venta_usd_unitario'], '2.00'
        )

    def test_item_por_item_exige_precio_o_porcentaje(self):
        payload = {
            'nombre': 'Sin precio',
            'tasa_venta_fuente': 'BCV',
            'tasa_venta_valor': '40',
            'modo': 'ITEM',
            'items': [
                {
                    'nombre_snapshot': 'Harina',
                    'costo_usd_unitario': '1.00',
                    'cantidad': '1',
                    'tasa_compra_fuente': 'BCV',
                    'tasa_compra_valor': '30',
                }
            ],
        }

        response = self.client.post(
            '/api/v1/presupuestos/',
            payload,
            format='json',
        )

        self.assertEqual(response.status_code, 400, response.data)
        self.assertIn('items', response.data)

    def test_calcular_por_item_devuelve_venta_de_cada_item(self):
        payload = {
            'tasa_venta_fuente': 'BCV',
            'tasa_venta_valor': '40',
            'modo': 'ITEM',
            'items': [
                {
                    'nombre_snapshot': 'Harina',
                    'costo_usd_unitario': '1.00',
                    'cantidad': '2',
                    'tasa_compra_fuente': 'BCV',
                    'tasa_compra_valor': '30',
                    'precio_venta_usd_unitario': '2.00',
                }
            ],
        }

        response = self.client.post(
            '/api/v1/presupuestos/calcular/',
            payload,
            format='json',
        )

        self.assertEqual(response.status_code, 200, response.data)
        self.assertEqual(Decimal(response.data['total_venta_bs']), Decimal('160.00'))
        self.assertEqual(
            response.data['items'][0]['subtotal_venta_bs'], '160.00'
        )

    def test_producto_de_otro_usuario_no_es_accesible(self):
        from productos.models import Producto

        otro = User.objects.create_user(
            username='otro',
            email='otro@example.com',
            password='clave-segura-123',
        )
        Producto.objects.create(
            usuario=otro,
            nombre='Producto ajeno',
            costo_usd=Decimal('5'),
        )

        response = self.client.get('/api/v1/productos/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data['count'], 0)
