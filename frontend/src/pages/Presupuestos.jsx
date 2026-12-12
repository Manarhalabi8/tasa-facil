import { useEffect, useState } from 'react';

import { api, apiError, unwrap } from '../api/client.js';
import { fmt } from '../utils/format.js';

const FUENTES = [
  { value: 'BCV', label: 'BCV' },
  { value: 'EURO', label: 'Euro' },
  { value: 'BINANCE', label: 'Binance' },
  { value: 'MANUAL', label: 'Manual' },
];

const MAPA_TASA_A_PRESUPUESTO = {
  BCV: 'BCV',
  Euro: 'EURO',
  Binance: 'BINANCE',
};

const MAPA_PRESUPUESTO_A_TASA = {
  BCV: 'BCV',
  EURO: 'Euro',
  BINANCE: 'Binance',
};

function nuevoItem() {
  return {
    nombre_snapshot: '',
    costo_usd_unitario: '',
    cantidad: '1',
    tasa_compra_fuente: 'BCV',
    tasa_compra_valor: '',
  };
}

function formInicial() {
  return {
    nombre: '',
    tasa_venta_fuente: 'BCV',
    tasa_venta_valor: '',
    modo: 'PORCENTAJE',
    porcentaje_ganancia_objetivo: '30',
    precio_venta_usd_total: '',
    items: [nuevoItem()],
  };
}

export default function Presupuestos() {
  const [presupuestos, setPresupuestos] = useState([]);
  const [tasas, setTasas] = useState([]);
  const [form, setForm] = useState(formInicial);
  const [resultado, setResultado] = useState(null);
  const [error, setError] = useState('');
  const [guardando, setGuardando] = useState(false);

  useEffect(() => {
    let activo = true;

    Promise.all([api.get('/presupuestos/'), api.get('/tasas/actuales/')])
      .then(([presupuestosResponse, tasasResponse]) => {
        if (!activo) return;

        setPresupuestos(unwrap(presupuestosResponse.data) || []);
        const listaTasas = unwrap(tasasResponse.data) || [];
        setTasas(listaTasas);

        if (listaTasas.length) {
          const referencia =
            listaTasas.find((tasa) => tasa.fuente === 'BCV') || listaTasas[0];
          const fuente =
            MAPA_TASA_A_PRESUPUESTO[referencia.fuente] || 'BCV';

          setForm((previo) => {
            if (previo.tasa_venta_valor) return previo;
            return {
              ...previo,
              tasa_venta_fuente: fuente,
              tasa_venta_valor: referencia.valor_bs_por_usd,
              items: previo.items.map((item) => ({
                ...item,
                tasa_compra_fuente: fuente,
                tasa_compra_valor:
                  item.tasa_compra_valor || referencia.valor_bs_por_usd,
              })),
            };
          });
        }
      })
      .catch((err) => {
        if (activo) setError(apiError(err));
      });

    return () => {
      activo = false;
    };
  }, []);

  function buscarTasa(fuentePresupuesto) {
    const fuenteTasa = MAPA_PRESUPUESTO_A_TASA[fuentePresupuesto];
    return tasas.find((tasa) => tasa.fuente === fuenteTasa);
  }

  function formConTasas() {
    const base = formInicial();
    if (!tasas.length) return base;

    const referencia =
      tasas.find((tasa) => tasa.fuente === 'BCV') || tasas[0];
    const fuente = MAPA_TASA_A_PRESUPUESTO[referencia.fuente] || 'BCV';

    return {
      ...base,
      tasa_venta_fuente: fuente,
      tasa_venta_valor: referencia.valor_bs_por_usd,
      items: base.items.map((item) => ({
        ...item,
        tasa_compra_fuente: fuente,
        tasa_compra_valor: referencia.valor_bs_por_usd,
      })),
    };
  }

  function onChange(event) {
    setForm({ ...form, [event.target.name]: event.target.value });
  }

  function onTasaVentaFuente(event) {
    const fuente = event.target.value;
    const tasa = buscarTasa(fuente);
    setForm({
      ...form,
      tasa_venta_fuente: fuente,
      tasa_venta_valor: tasa ? tasa.valor_bs_por_usd : form.tasa_venta_valor,
    });
  }

  function onItemChange(index, field, value) {
    const items = form.items.map((item, posicion) =>
      posicion === index ? { ...item, [field]: value } : item
    );
    setForm({ ...form, items });
  }

  function onItemFuente(index, fuente) {
    const tasa = buscarTasa(fuente);
    const items = form.items.map((item, posicion) =>
      posicion === index
        ? {
            ...item,
            tasa_compra_fuente: fuente,
            ...(tasa ? { tasa_compra_valor: tasa.valor_bs_por_usd } : {}),
          }
        : item
    );
    setForm({ ...form, items });
  }

  function agregarItem() {
    setForm({ ...form, items: [...form.items, nuevoItem()] });
  }

  function quitarItem(index) {
    if (form.items.length === 1) return;
    setForm({
      ...form,
      items: form.items.filter((_, posicion) => posicion !== index),
    });
  }

  function construirPayload(conNombre) {
    return {
      ...(conNombre ? { nombre: form.nombre } : {}),
      tasa_venta_fuente: form.tasa_venta_fuente,
      tasa_venta_valor: form.tasa_venta_valor,
      modo: form.modo,
      porcentaje_ganancia_objetivo:
        form.modo === 'PORCENTAJE'
          ? form.porcentaje_ganancia_objetivo
          : null,
      precio_venta_usd_total:
        form.modo === 'PRECIO' ? form.precio_venta_usd_total : null,
      items: form.items.map((item, index) => ({
        nombre_snapshot: item.nombre_snapshot || `Ítem ${index + 1}`,
        costo_usd_unitario: item.costo_usd_unitario,
        cantidad: item.cantidad,
        tasa_compra_fuente: item.tasa_compra_fuente,
        tasa_compra_valor: item.tasa_compra_valor,
      })),
    };
  }

  async function calcular(event) {
    event.preventDefault();
    setError('');
    setResultado(null);
    setGuardando(true);
    try {
      const { data } = await api.post(
        '/presupuestos/calcular/',
        construirPayload(false)
      );
      setResultado(data);
    } catch (err) {
      setError(apiError(err));
    } finally {
      setGuardando(false);
    }
  }

  async function guardar(event) {
    event.preventDefault();
    setError('');

    if (!form.nombre.trim()) {
      setError('Escribe un nombre para el presupuesto antes de guardarlo.');
      return;
    }

    setGuardando(true);
    try {
      await api.post('/presupuestos/', construirPayload(true));
      setForm(formConTasas());
      setResultado(null);
      const { data } = await api.get('/presupuestos/');
      setPresupuestos(unwrap(data) || []);
    } catch (err) {
      setError(apiError(err));
    } finally {
      setGuardando(false);
    }
  }

  async function eliminar(presupuesto) {
    if (!window.confirm(`¿Eliminar "${presupuesto.nombre}"?`)) return;
    try {
      await api.delete(`/presupuestos/${presupuesto.id}/`);
      const { data } = await api.get('/presupuestos/');
      setPresupuestos(unwrap(data) || []);
    } catch (err) {
      setError(apiError(err));
    }
  }

  async function descargarBlob(url, nombre) {
    try {
      const { data } = await api.get(url, { responseType: 'blob' });
      const objectUrl = URL.createObjectURL(data);
      const enlace = document.createElement('a');
      enlace.href = objectUrl;
      enlace.download = nombre;
      document.body.appendChild(enlace);
      enlace.click();
      enlace.remove();
      window.setTimeout(() => URL.revokeObjectURL(objectUrl), 1500);
    } catch (err) {
      setError(apiError(err));
    }
  }

  function exportarPDF(presupuesto) {
    return descargarBlob(
      `/presupuestos/${presupuesto.id}/export_pdf/`,
      `presupuesto_${presupuesto.id}.pdf`
    );
  }

  function exportarXLSX() {
    return descargarBlob('/presupuestos/export_xlsx/', 'presupuestos.xlsx');
  }

  return (
    <section>
      <header className="page-header">
        <div>
          <h1>Presupuestos</h1>
          <p>Calcula tu ganancia real con tasas de compra y venta.</p>
        </div>
        <button className="btn btn-secondary" onClick={exportarXLSX}>
          Exportar Excel
        </button>
      </header>

      {error && <div className="alert alert-error">{error}</div>}

      <div className="panel">
        <h2 className="section-title">Nuevo presupuesto</h2>

        <form className="form" onSubmit={guardar}>
          <div className="form-grid">
            <label>
              Nombre del presupuesto
              <input
                name="nombre"
                value={form.nombre}
                onChange={onChange}
                placeholder="Ej: Compra de víveres"
              />
            </label>

            <label>
              Tasa de venta
              <select
                name="tasa_venta_fuente"
                value={form.tasa_venta_fuente}
                onChange={onTasaVentaFuente}
              >
                {FUENTES.map((fuente) => (
                  <option key={fuente.value} value={fuente.value}>
                    {fuente.label}
                  </option>
                ))}
              </select>
            </label>

            <label>
              Valor tasa venta (Bs/USD)
              <input
                type="number"
                min="0.0001"
                step="any"
                name="tasa_venta_valor"
                value={form.tasa_venta_valor}
                onChange={onChange}
                required
              />
            </label>

            <label>
              Modo de cálculo
              <select name="modo" value={form.modo} onChange={onChange}>
                <option value="PORCENTAJE">% de ganancia objetivo</option>
                <option value="PRECIO">Precio de venta conocido</option>
              </select>
            </label>

            {form.modo === 'PORCENTAJE' ? (
              <label>
                % ganancia objetivo
                <input
                  type="number"
                  min="0"
                  step="0.01"
                  name="porcentaje_ganancia_objetivo"
                  value={form.porcentaje_ganancia_objetivo}
                  onChange={onChange}
                  required
                />
              </label>
            ) : (
              <label>
                Precio venta total (USD)
                <input
                  type="number"
                  min="0.01"
                  step="0.01"
                  name="precio_venta_usd_total"
                  value={form.precio_venta_usd_total}
                  onChange={onChange}
                  required
                />
              </label>
            )}
          </div>

          <h3 className="subsection-title">Ítems</h3>

          {form.items.map((item, index) => (
            <div className="item-row" key={index}>
              <label>
                Nombre
                <input
                  value={item.nombre_snapshot}
                  onChange={(event) =>
                    onItemChange(index, 'nombre_snapshot', event.target.value)
                  }
                  placeholder={`Ítem ${index + 1}`}
                />
              </label>

              <label>
                Costo unitario USD
                <input
                  type="number"
                  min="0.01"
                  step="0.01"
                  value={item.costo_usd_unitario}
                  onChange={(event) =>
                    onItemChange(
                      index,
                      'costo_usd_unitario',
                      event.target.value
                    )
                  }
                  required
                />
              </label>

              <label>
                Cantidad
                <input
                  type="number"
                  min="0.01"
                  step="0.01"
                  value={item.cantidad}
                  onChange={(event) =>
                    onItemChange(index, 'cantidad', event.target.value)
                  }
                  required
                />
              </label>

              <label>
                Tasa compra
                <select
                  value={item.tasa_compra_fuente}
                  onChange={(event) => onItemFuente(index, event.target.value)}
                >
                  {FUENTES.map((fuente) => (
                    <option key={fuente.value} value={fuente.value}>
                      {fuente.label}
                    </option>
                  ))}
                </select>
              </label>

              <label>
                Valor (Bs/USD)
                <input
                  type="number"
                  min="0.0001"
                  step="any"
                  value={item.tasa_compra_valor}
                  onChange={(event) =>
                    onItemChange(
                      index,
                      'tasa_compra_valor',
                      event.target.value
                    )
                  }
                  required
                />
              </label>

              <button
                type="button"
                className="btn btn-small btn-danger"
                onClick={() => quitarItem(index)}
                disabled={form.items.length === 1}
              >
                Quitar
              </button>
            </div>
          ))}

          <div className="form-actions">
            <button type="button" className="btn btn-ghost" onClick={agregarItem}>
              + Agregar ítem
            </button>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={calcular}
              disabled={guardando}
            >
              {guardando ? 'Calculando…' : 'Calcular'}
            </button>
            <button className="btn btn-primary" type="submit" disabled={guardando}>
              {guardando ? 'Guardando…' : 'Guardar presupuesto'}
            </button>
          </div>
        </form>

        {resultado && (
          <div
            className={`result-box ${
              resultado.venta_a_perdida ? 'result-danger' : ''
            }`}
          >
            <div className="result-grid">
              <div>
                <span className="stat-label">Costo total</span>
                <strong>Bs {fmt(resultado.total_costo_bs)}</strong>
              </div>
              <div>
                <span className="stat-label">Venta total</span>
                <strong>Bs {fmt(resultado.total_venta_bs)}</strong>
              </div>
              <div>
                <span className="stat-label">Ganancia</span>
                <strong>Bs {fmt(resultado.ganancia_bs)}</strong>
              </div>
              <div>
                <span className="stat-label">% ganancia real</span>
                <strong>{fmt(resultado.porcentaje_ganancia_real)}%</strong>
              </div>
            </div>

            <p className="muted">
              Ganancia equivalente: BCV ${fmt(resultado.ganancia_usd?.BCV)} · Euro $
              {fmt(resultado.ganancia_usd?.Euro)} · Binance $
              {fmt(resultado.ganancia_usd?.Binance)}
            </p>

            {resultado.venta_a_perdida && (
              <div className="alert alert-error">
                Alerta: este presupuesto se vende a pérdida.
              </div>
            )}
          </div>
        )}
      </div>

      <div className="panel">
        <h2 className="section-title">Historial ({presupuestos.length})</h2>

        {presupuestos.length === 0 ? (
          <p className="muted">Todavía no has guardado presupuestos.</p>
        ) : (
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Nombre</th>
                  <th>Modo</th>
                  <th>Venta Bs</th>
                  <th>Ganancia Bs</th>
                  <th>%</th>
                  <th>Alerta</th>
                  <th>Acciones</th>
                </tr>
              </thead>
              <tbody>
                {presupuestos.map((presupuesto) => (
                  <tr key={presupuesto.id}>
                    <td>{presupuesto.nombre}</td>
                    <td>{presupuesto.modo}</td>
                    <td>Bs {fmt(presupuesto.total_venta_bs)}</td>
                    <td>Bs {fmt(presupuesto.ganancia_bs)}</td>
                    <td>{fmt(presupuesto.porcentaje_ganancia_real)}%</td>
                    <td>
                      {presupuesto.venta_a_perdida ? (
                        <span className="badge badge-warn">Pérdida</span>
                      ) : (
                        <span className="badge badge-ok">Ganancia</span>
                      )}
                    </td>
                    <td className="actions">
                      <button
                        className="btn btn-small"
                        onClick={() => exportarPDF(presupuesto)}
                      >
                        PDF
                      </button>
                      <button
                        className="btn btn-small btn-danger"
                        onClick={() => eliminar(presupuesto)}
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
