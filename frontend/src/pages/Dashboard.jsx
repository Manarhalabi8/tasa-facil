import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';

import { api, apiError, unwrap } from '../api/client.js';
import { useAuth } from '../context/AuthContext.jsx';
import { fmt, fmtFecha } from '../utils/format.js';

export default function Dashboard() {
  const { user } = useAuth();
  const [tasas, setTasas] = useState([]);
  const [resumen, setResumen] = useState({ productos: 0, presupuestos: 0 });
  const [error, setError] = useState('');

  useEffect(() => {
    let activo = true;

    Promise.all([
      api.get('/tasas/actuales/'),
      api.get('/productos/'),
      api.get('/presupuestos/'),
    ])
      .then(([tasasResponse, productosResponse, presupuestosResponse]) => {
        if (!activo) return;
        setTasas(unwrap(tasasResponse.data) || []);
        setResumen({
          productos:
            productosResponse.data?.count ??
            (unwrap(productosResponse.data)?.length || 0),
          presupuestos:
            presupuestosResponse.data?.count ??
            (unwrap(presupuestosResponse.data)?.length || 0),
        });
      })
      .catch((err) => {
        if (activo) setError(apiError(err));
      });

    return () => {
      activo = false;
    };
  }, []);

  return (
    <section>
      <header className="page-header">
        <div>
          <h1>Hola, {user?.username || user?.email}</h1>
          <p>Resumen de tu actividad y tasas del día.</p>
        </div>
        <Link className="btn btn-primary" to="/presupuestos">
          Nuevo presupuesto
        </Link>
      </header>

      {error && <div className="alert alert-error">{error}</div>}

      <div className="grid grid-3">
        <article className="stat-card">
          <span className="stat-label">Productos</span>
          <strong className="stat-value">{resumen.productos}</strong>
          <Link to="/productos">Ver catálogo →</Link>
        </article>
        <article className="stat-card">
          <span className="stat-label">Presupuestos</span>
          <strong className="stat-value">{resumen.presupuestos}</strong>
          <Link to="/presupuestos">Ver historial →</Link>
        </article>
        <article className="stat-card">
          <span className="stat-label">Tasas registradas</span>
          <strong className="stat-value">{tasas.length}</strong>
          <Link to="/tasas">Ver tasas →</Link>
        </article>
      </div>

      <h2 className="section-title">Tasas actuales</h2>
      <div className="grid grid-3">
        {tasas.length === 0 && (
          <p className="muted">
            Aún no hay tasas cargadas. Un administrador puede crearlas desde el
            panel de Django o con la API.
          </p>
        )}
        {tasas.map((tasa) => (
          <article className="rate-card" key={tasa.id}>
            <div className="rate-head">
              <span className="rate-name">{tasa.fuente_display}</span>
              {tasa.desactualizada && (
                <span className="badge badge-warn">Desactualizada</span>
              )}
            </div>
            <strong className="rate-value">
              {fmt(tasa.valor_bs_por_usd, 4)} <small>Bs/USD</small>
            </strong>
            <span className="muted">Fecha: {fmtFecha(tasa.fecha)}</span>
          </article>
        ))}
      </div>
    </section>
  );
}
