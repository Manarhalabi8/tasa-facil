from django.contrib import messages
from django.contrib.auth.views import LoginView
from django.contrib.auth.decorators import login_required
from django.urls import reverse_lazy
from django.views.generic import CreateView
from django.shortcuts import render

from .forms import LoginConEmailForm, RegistroForm


class RegistroView(CreateView):
    """Vista para registrar un nuevo usuario.

    Utiliza RegistroForm, renderiza el template
    cuentas/registro.html y redirige al login tras el éxito.
    """
    form_class = RegistroForm
    template_name = 'cuentas/registro.html'
    success_url = reverse_lazy('login')

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(
            self.request,
            'Cuenta creada correctamente. Ya puedes iniciar sesión con tu correo.',
        )
        return response

    def form_invalid(self, form):
        messages.error(self.request, 'No se pudo crear la cuenta. Revisa los errores indicados.')
        return super().form_invalid(form)


class LoginPersonalizadoView(LoginView):
    """Vista de inicio de sesión personalizada.

    Renderiza el template cuentas/login.html y pide el correo electrónico
    como identificador, tal como espera el modelo de usuario.
    """
    template_name = 'cuentas/login.html'
    authentication_form = LoginConEmailForm

    def form_invalid(self, form):
        messages.error(self.request, 'No se pudo iniciar sesión. Revisa tu correo y contraseña.')
        return super().form_invalid(form)


@login_required
def panel_usuario(request):
    """Vista del panel de usuario.

    Requiere autenticación previa. Renderiza cuentas/panel.html.
    """
    return render(request, 'cuentas/panel.html')
