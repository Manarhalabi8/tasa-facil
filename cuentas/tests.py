from django.contrib.auth import get_user_model
from django.test import TestCase
from rest_framework.test import APIClient

from .models import PerfilNegocio

User = get_user_model()


class RegistroYLoginTests(TestCase):
    """Pruebas del registro público y del login con JWT."""

    def setUp(self):
        self.client = APIClient()

    def test_registro_crea_usuario_y_perfil(self):
        response = self.client.post(
            '/api/v1/auth/register/',
            {
                'username': 'nuevo',
                'email': 'Nuevo@Example.com',
                'password': 'ClaveSegura_2026!',
                'password2': 'ClaveSegura_2026!',
            },
            format='json',
        )

        self.assertEqual(response.status_code, 201, response.data)
        user = User.objects.get(email='nuevo@example.com')
        self.assertTrue(user.check_password('ClaveSegura_2026!'))
        self.assertTrue(PerfilNegocio.objects.filter(user=user).exists())

    def test_registro_rechaza_contrasenas_distintas(self):
        response = self.client.post(
            '/api/v1/auth/register/',
            {
                'username': 'nuevo',
                'email': 'nuevo@example.com',
                'password': 'ClaveSegura_2026!',
                'password2': 'OtraClave_2026!',
            },
            format='json',
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn('password2', response.data)
        self.assertFalse(User.objects.filter(email='nuevo@example.com').exists())

    def test_login_por_email_devuelve_tokens_y_usuario(self):
        User.objects.create_user(
            username='login',
            email='login@example.com',
            password='ClaveSegura_2026!',
        )

        response = self.client.post(
            '/api/v1/auth/token/',
            {'email': 'login@example.com', 'password': 'ClaveSegura_2026!'},
            format='json',
        )

        self.assertEqual(response.status_code, 200, response.data)
        self.assertIn('access', response.data)
        self.assertIn('refresh', response.data)
        self.assertEqual(response.data['user']['email'], 'login@example.com')


class PermisosUsuariosTests(TestCase):
    """Pruebas de permisos sobre el CRUD administrativo de usuarios."""

    def setUp(self):
        self.client = APIClient()
        self.user = User.objects.create_user(
            username='normal',
            email='normal@example.com',
            password='ClaveSegura_2026!',
        )
        self.admin = User.objects.create_superuser(
            username='admin',
            email='admin@example.com',
            password='ClaveSegura_2026!',
        )

    def test_usuario_normal_no_puede_listar_usuarios(self):
        self.client.force_authenticate(self.user)

        response = self.client.get('/api/v1/auth/users/')

        self.assertEqual(response.status_code, 403)

    def test_usuario_no_puede_autoascenderse_desde_me(self):
        self.client.force_authenticate(self.user)

        response = self.client.patch(
            '/api/v1/auth/me/',
            {'is_staff': True},
            format='json',
        )

        self.assertEqual(response.status_code, 200, response.data)
        self.user.refresh_from_db()
        self.assertFalse(self.user.is_staff)

    def test_admin_puede_cambiar_estado_de_usuario(self):
        self.client.force_authenticate(self.admin)

        response = self.client.patch(
            f'/api/v1/auth/users/{self.user.pk}/',
            {'is_staff': True, 'is_active': False},
            format='json',
        )

        self.assertEqual(response.status_code, 200, response.data)
        self.user.refresh_from_db()
        self.assertTrue(self.user.is_staff)
        self.assertFalse(self.user.is_active)
