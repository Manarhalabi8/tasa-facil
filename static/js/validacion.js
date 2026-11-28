(function () {
  'use strict';

  const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
  const CONTRASENAS_COMUNES = [
    'password', '12345678', '123456789', 'qwerty', 'admin1234',
    'prueba1234', 'contraseña', 'clave1234', 'abc123456',
  ];

  function mostrar(contenedor, mensajes) {
    if (!contenedor) return;
    contenedor.textContent = '';
    if (!mensajes.length) return;

    const lista = document.createElement('ul');
    lista.className = 'errorlist';
    mensajes.forEach(function (texto) {
      const item = document.createElement('li');
      item.textContent = texto;
      lista.appendChild(item);
    });
    contenedor.appendChild(lista);
  }

  function contenedorDe(form, campo) {
    return form.querySelector('[data-validacion="' + campo.id + '"]');
  }

  function aplicar(form, errores) {
    Object.keys(errores).forEach(function (nombre) {
      const campo = form.elements[nombre];
      if (campo && campo.dataset.tocado === '1') {
        mostrar(contenedorDe(form, campo), errores[nombre]);
      }
    });
    return Object.keys(errores).every(function (nombre) {
      return errores[nombre].length === 0;
    });
  }

  function validarRegistro(form) {
    const usuario = form.elements['username'];
    const correo = form.elements['email'];
    const clave = form.elements['password1'];
    const confirmacion = form.elements['password2'];

    const nombre = usuario ? usuario.value.trim() : '';
    const pass = clave ? clave.value : '';
    const passMin = pass.toLowerCase();

    const erroresClave = [];
    if (!pass) {
      erroresClave.push('Escribe una contraseña.');
    } else {
      if (pass.length < 8) {
        erroresClave.push('La contraseña debe tener al menos 8 caracteres.');
      }
      if (/^\d+$/.test(pass)) {
        erroresClave.push('La contraseña no puede ser solo números.');
      }
      if (CONTRASENAS_COMUNES.indexOf(passMin) !== -1) {
        erroresClave.push('Esta contraseña es demasiado común.');
      }
      if (nombre && (passMin.indexOf(nombre.toLowerCase()) !== -1 ||
          nombre.toLowerCase().indexOf(passMin) !== -1)) {
        erroresClave.push('La contraseña es muy parecida al nombre de usuario.');
      }
    }

    let erroresConfirmacion = [];
    if (!confirmacion || !confirmacion.value) {
      erroresConfirmacion = ['Confirma tu contraseña.'];
    } else if (confirmacion.value !== pass) {
      erroresConfirmacion = ['Las contraseñas no coinciden.'];
    }

    return aplicar(form, {
      username: nombre ? [] : ['Escribe un nombre de usuario.'],
      email: EMAIL_RE.test(correo ? correo.value.trim() : '')
        ? [] : ['Ingresa un correo electrónico válido.'],
      password1: erroresClave,
      password2: erroresConfirmacion,
    });
  }

  function validarLogin(form) {
    const correo = form.elements['username'];
    const clave = form.elements['password'];

    return aplicar(form, {
      username: EMAIL_RE.test(correo ? correo.value.trim() : '')
        ? [] : ['Ingresa un correo electrónico válido.'],
      password: clave && clave.value ? [] : ['Escribe tu contraseña.'],
    });
  }

  document.querySelectorAll('form[data-validacion]').forEach(function (form) {
    const esRegistro = form.dataset.validacion === 'registro';
    const validar = esRegistro ? validarRegistro : validarLogin;

    form.addEventListener('input', function (evento) {
      if (evento.target && evento.target.name) evento.target.dataset.tocado = '1';
      validar(form);
    });
    form.addEventListener('blur', function (evento) {
      if (evento.target && evento.target.name) evento.target.dataset.tocado = '1';
      validar(form);
    }, true);
    form.addEventListener('submit', function (evento) {
      Array.from(form.elements).forEach(function (campo) {
        if (campo.name) campo.dataset.tocado = '1';
      });
      if (!validar(form)) evento.preventDefault();
    });
  });
})();
