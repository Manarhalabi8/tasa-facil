from django.test import TestCase


class HealthTests(TestCase):
    """Prueba el endpoint de salud de la API."""

    def test_health(self):
        response = self.client.get('/api/v1/health/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['status'], 'ok')
