from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from .models import User


class RegistroForm(UserCreationForm):
    """Formulario para el registro de nuevos usuarios.

    Utiliza el modelo de usuario personalizado y solicita
    los campos username y email.
    """

    class Meta:
        model = User
        fields = ('username', 'email')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            campo.widget.attrs.setdefault('class', 'form-control')
        self.fields['username'].widget.attrs.setdefault('placeholder', 'Nombre de usuario')
        self.fields['email'].widget.attrs.setdefault('placeholder', 'tu@correo.com')


class LoginConEmailForm(AuthenticationForm):
    """Formulario de acceso que usa el correo como identificador.

    El modelo de usuario tiene ``USERNAME_FIELD = 'email'``, por lo que el
    valor enviado en el campo ``username`` debe ser el correo electrónico.
    """

    username = forms.EmailField(
        label='Correo electrónico',
        widget=forms.EmailInput(attrs={
            'class': 'form-control',
            'placeholder': 'tu@correo.com',
            'autocomplete': 'username',
        }),
    )

    error_messages = {
        'invalid_login': 'Correo electrónico o contraseña incorrectos.',
        'inactive': 'Esta cuenta está inactiva.',
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['password'].widget.attrs.setdefault('class', 'form-control')
        self.fields['password'].widget.attrs.setdefault('placeholder', 'Contraseña')
