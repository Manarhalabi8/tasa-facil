import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';

import { apiError } from '../api/client.js';
import { useAuth } from '../context/AuthContext.jsx';

export default function Register() {
  const { register } = useAuth();
  const navigate = useNavigate();

  const [form, setForm] = useState({
    username: '',
    email: '',
    password: '',
    password2: '',
  });
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  function onChange(event) {
    setForm({ ...form, [event.target.name]: event.target.value });
  }

  async function onSubmit(event) {
    event.preventDefault();
    setError('');
    setLoading(true);
    try {
      await register(form);
      navigate('/', { replace: true });
    } catch (err) {
      setError(apiError(err));
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="auth-page">
      <div className="auth-card">
        <div className="auth-brand">
          TasaFácil <span>API</span>
        </div>
        <p className="auth-subtitle">Crea tu cuenta de emprendedor.</p>

        {error && <div className="alert alert-error">{error}</div>}

        <form onSubmit={onSubmit} className="form">
          <label>
            Nombre de usuario
            <input
              name="username"
              value={form.username}
              onChange={onChange}
              placeholder="tu_usuario"
              autoComplete="username"
              required
            />
          </label>

          <label>
            Correo electrónico
            <input
              type="email"
              name="email"
              value={form.email}
              onChange={onChange}
              placeholder="tu@correo.com"
              autoComplete="email"
              required
            />
          </label>

          <label>
            Contraseña
            <input
              type="password"
              name="password"
              value={form.password}
              onChange={onChange}
              placeholder="Mínimo 8 caracteres"
              autoComplete="new-password"
              minLength={8}
              required
            />
          </label>

          <label>
            Repetir contraseña
            <input
              type="password"
              name="password2"
              value={form.password2}
              onChange={onChange}
              placeholder="Repite la contraseña"
              autoComplete="new-password"
              minLength={8}
              required
            />
          </label>

          <button className="btn btn-primary" type="submit" disabled={loading}>
            {loading ? 'Creando cuenta…' : 'Crear cuenta'}
          </button>
        </form>

        <p className="auth-footer">
          ¿Ya tienes cuenta? <Link to="/login">Inicia sesión</Link>
        </p>
      </div>
    </div>
  );
}
