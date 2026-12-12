import { useEffect, useState } from 'react';

import { api, apiError, unwrap } from '../api/client.js';

const UNIDADES = [
  { value: 'UND', label: 'Unidad' },
  { value: 'KG', label: 'Kilogramo' },
  { value: 'LT', label: 'Litro' },
  { value: 'M', label: 'Metro' },
];

const FORM_INICIAL = {
  nombre: '',
  costo_usd: '',
  unidad_medida: 'UND',
  proveedor: '',
};

export default function Productos() {
  const [productos, setProductos] = useState([]);
  const [form, setForm] = useState(FORM_INICIAL);
  const [error, setError] = useState('');
  const [guardando, setGuardando] = useState(false);

  useEffect(() => {
    cargarProductos();
  }, []);

  async function cargarProductos() {
    try {
      const { data } = await api.get('/productos/');
      setProductos(unwrap(data) || []);
    } catch (err) {
      setError(apiError(err));
    }
  }

  function onChange(event) {
    setForm({ ...form, [event.target.name]: event.target.value });
  }

  async function crear(event) {
    event.preventDefault();
    setError('');
    setGuardando(true);
    try {
      await api.post('/productos/', {
        ...form,
        costo_usd: form.costo_usd,
        proveedor: form.proveedor || '',
      });
      setForm(FORM_INICIAL);
      await cargarProductos();
    } catch (err) {
      setError(apiError(err));
    } finally {
      setGuardando(false);
    }
  }

  async function alternar(producto) {
    try {
      await api.patch(`/productos/${producto.id}/toggle/`);
      await cargarProductos();
    } catch (err) {
      setError(apiError(err));
    }
  }

  async function eliminar(producto) {
    if (!window.confirm(`¿Eliminar "${producto.nombre}"?`)) return;
    try {
      await api.delete(`/productos/${producto.id}/`);
      await cargarProductos();
    } catch (err) {
      setError(apiError(err));
    }
  }

  return (
    <section>
      <header className="page-header">
        <div>
          <h1>Productos</h1>
          <p>Administra el catálogo que usarás en tus presupuestos.</p>
        </div>
      </header>

      {error && <div className="alert alert-error">{error}</div>}

      <div className="panel">
        <h2 className="section-title">Nuevo producto</h2>
        <form className="form form-grid" onSubmit={crear}>
          <label>
            Nombre
            <input
              name="nombre"
              value={form.nombre}
              onChange={onChange}
              placeholder="Ej: Harina de maíz"
              required
            />
          </label>

          <label>
            Costo (USD)
            <input
              type="number"
              min="0.01"
              step="0.01"
              name="costo_usd"
              value={form.costo_usd}
              onChange={onChange}
              placeholder="0.00"
              required
            />
          </label>

          <label>
            Unidad de medida
            <select
              name="unidad_medida"
              value={form.unidad_medida}
              onChange={onChange}
            >
              {UNIDADES.map((unidad) => (
                <option key={unidad.value} value={unidad.value}>
                  {unidad.label}
                </option>
              ))}
            </select>
          </label>

          <label>
            Proveedor (opcional)
            <input
              name="proveedor"
              value={form.proveedor}
              onChange={onChange}
              placeholder="Proveedor"
            />
          </label>

          <button className="btn btn-primary" type="submit" disabled={guardando}>
            {guardando ? 'Guardando…' : 'Guardar producto'}
          </button>
        </form>
      </div>

      <div className="panel">
        <h2 className="section-title">Catálogo ({productos.length})</h2>

        {productos.length === 0 ? (
          <p className="muted">Todavía no has agregado productos.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Nombre</th>
                  <th>Costo USD</th>
                  <th>Unidad</th>
                  <th>Proveedor</th>
                  <th>Estado</th>
                  <th>Acciones</th>
                </tr>
              </thead>
              <tbody>
                {productos.map((producto) => (
                  <tr key={producto.id}>
                    <td>{producto.nombre}</td>
                    <td>$ {Number(producto.costo_usd).toFixed(2)}</td>
                    <td>{producto.unidad_medida_display}</td>
                    <td>{producto.proveedor || '—'}</td>
                    <td>
                      <span
                        className={`badge ${
                          producto.activo ? 'badge-ok' : 'badge-warn'
                        }`}
                      >
                        {producto.activo ? 'Activo' : 'Inactivo'}
                      </span>
                    </td>
                    <td className="actions">
                      <button
                        className="btn btn-small"
                        onClick={() => alternar(producto)}
                      >
                        {producto.activo ? 'Desactivar' : 'Activar'}
                      </button>
                      <button
                        className="btn btn-small btn-danger"
                        onClick={() => eliminar(producto)}
                      >
                        Eliminar
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </section>
  );
}
