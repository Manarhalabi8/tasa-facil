import { useEffect, useState } from 'react';

import { api, apiError, unwrap } from '../api/client.js';
import { fmt, fmtFecha } from '../utils/format.js';

const FUENTES = [
  { value: 'BCV', label: 'BCV' },
  { value: 'Euro', label: 'Euro' },
  { value: 'Binance', label: 'Binance' },
];

export default function Tasas() {
  const [tasas, setTasas] = useState([]);
  const [error, setError] = useState('');
  const [form, setForm] = useState({
    monto: '100',
    fuente: 'BCV',
    direccion: 'usd_a_bs',
  });
  const [resultado, setResultado] = useState(null);
  const [calculando, setCalculando] = useState(false);

  useEffect(() => {
    cargarTasas();
  }, []);

  async function cargarTasas() {
    try {
      const { data } = await api.get('/tasas/actuales/');
      setTasas(unwrap(data) || []);
    } catch (err) {
      setError(apiError(err));
    }
  }

  function onChange(event) {
    setForm({ ...form, [event.target.name]: event.target.value });
  }

  async function convertir(event) {
    event.preventDefault();
    setError('');
    setResultado(null);
    setCalculando(true);
    try {
      const { data } = await api.post('/tasas/convertir/', {
        monto: form.monto,
        fuente: form.fuente,
        direccion: form.direccion,
      });
      setResultado(data);
    } catch (err) {
      setError(apiError(err));
    } finally {
      setCalculando(false);
    }
  }

  return (
    <section>
      <header className="page-header">
        <div>
          <h1>Tasas de cambio</h1>
          <p>Consulta las tasas del día y convierte montos entre USD y Bs.</p>
        </div>
        <button className="btn btn-ghost" onClick={cargarTasas}>
          Actualizar
        </button>
      </header>

      {error && <div className="alert alert-error">{error}</div>}

      <div className="grid grid-3">
        {tasas.length === 0 && (
          <p className="muted">
            No hay tasas registradas todavía. Crea una desde el admin de Django o
            sincroniza con la API como administrador.
          </p>
        )}
        {tasas.map((tasa) => (
          <article className="rate-card" key={tasa.id}>
            <div className="rate-head">
              <span className="rate-name">{tasa.fuente_display}</span>
              <span className={`badge ${tasa.origen === 'manual' ? 'badge-blue' : 'badge-ok'}`}>
                {tasa.origen}
              </span>
            </div>
            <strong className="rate-value">
              {fmt(tasa.valor_bs_por_usd, 4)} <small>Bs/USD</small>
            </strong>
            <div className="rate-meta">
              <span>Fecha: {fmtFecha(tasa.fecha)}</span>
              {tasa.desactualizada && (
                <span className="badge badge-warn">Desactualizada</span>
              )}
            </div>
          </article>
        ))}
      </div>

      <div className="panel">
        <h2 className="section-title">Conversor</h2>

        <form className="form form-inline" onSubmit={convertir}>
          <label>
            Monto
            <input
              type="number"
              min="0.0001"
              step="any"
              name="monto"
              value={form.monto}
              onChange={onChange}
              required
            />
          </label>

          <label>
            Fuente
            <select name="fuente" value={form.fuente} onChange={onChange}>
              {FUENTES.map((fuente) => (
                <option key={fuente.value} value={fuente.value}>
                  {fuente.label}
                </option>
              ))}
            </select>
          </label>

          <label>
            Dirección
            <select name="direccion" value={form.direccion} onChange={onChange}>
              <option value="usd_a_bs">USD → Bs</option>
              <option value="bs_a_usd">Bs → USD</option>
            </select>
          </label>

          <button className="btn btn-primary" type="submit" disabled={calculando}>
            {calculando ? 'Convirtiendo…' : 'Convertir'}
          </button>
        </form>

        {resultado && (
          <div className="result-box">
            <span>
              {resultado.monto} {resultado.direccion === 'usd_a_bs' ? 'USD' : 'Bs'} ={' '}
            </span>
            <strong>
              {fmt(resultado.resultado, 4)}{' '}
              {resultado.direccion === 'usd_a_bs' ? 'Bs' : 'USD'}
            </strong>
            <span className="muted">
              {' '}
              · Tasa {resultado.fuente} {fmt(resultado.tasa, 4)} Bs/USD
            </span>
          </div>
        )}
      </div>
    </section>
  );
}
