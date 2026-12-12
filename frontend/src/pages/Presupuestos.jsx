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

function etiquetaModo(modo) {
  if (modo === 'ITEM') return 'Por ítem';
  if (modo === 'PRECIO') return 'Precio';
  return '%';
}

function nuevoItem() {
  return {
    producto: '',
    nombre_snapshot: '',
    costo_usd_unitario: '',
    cantidad: '1',
    tasa_compra_fuente: 'BCV',
    tasa_compra_valor: '',
    porcentaje_ganancia: '30',
    precio_venta_usd_unitario: '',
    campo_precio: 'PORCENTAJE',
  };
}

function formInicial() {
  return {
    nombre: '',
    tasa_venta_fuente: 'BCV',
    tasa_venta_valor: '',
    items: [nuevoItem()],
  };
}

/** Carga todo el catálogo, siguiendo la paginación de la API. */
async function cargarProductos() {
  const acumulado = [];
  let url = '/productos/';

  for (let pagina = 0; pagina < 50 && url; pagina += 1) {
    const { data } = await api.get(url);
    if (Array.isArray(data)) return [...acumulado, ...data];

    acumulado.push(...(data.results || []));
    if (!data.next) return acumulado;

    const numero = new URL(data.next).searchParams.get('page');
    url = numero ? `/productos/?page=${numero}` : null;
  }

  return acumulado;
}

export default function Presupuestos() {
  const [presupuestos, setPresupuestos] = useState([]);
  const [tasas, setTasas] = useState([]);
  const [productos, setProductos] = useState([]);
  const [form, setForm] = useState(formInicial);
  const [resultado, setResultado] = useState(null);
  const [error, setError] = useState('');
  const [guardando, setGuardando] = useState(false);

  useEffect(() => {
    let activo = true;

    Promise.all([
      api.get('/presupuestos/'),
      api.get('/tasas/actuales/'),
      cargarProductos(),
    ])
      .then(([presupuestosResponse, tasasResponse, listaProductos]) => {
        if (!activo) return;

        setPresupuestos(unwrap(presupuestosResponse.data) || []);
        setProductos(listaProductos);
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

  function costoTotalBs(items = form.items) {
    return items.reduce((total, item) => {
      const costo = Number(item.costo_usd_unitario);
      const cantidad = Number(item.cantidad);
      const tasa = Number(item.tasa_compra_valor);
      if (![costo, cantidad, tasa].every(Number.isFinite)) return total;
      return total + costo * cantidad * tasa;
    }, 0);
  }

  function precioDesdePorcentajeItem(costo, porcentaje) {
    const valorCosto = Number(costo);
    const valorPorcentaje = Number(porcentaje);
    if (
      !(valorCosto > 0) ||
      porcentaje === '' ||
      porcentaje === null ||
      !Number.isFinite(valorPorcentaje)
    ) {
      return '';
    }
    return (valorCosto * (1 + valorPorcentaje / 100)).toFixed(2);
  }

  function porcentajeDesdePrecioItem(costo, precio) {
    const valorCosto = Number(costo);
    const valorPrecio = Number(precio);
    if (
      !(valorCosto > 0) ||
      precio === '' ||
      precio === null ||
      !Number.isFinite(valorPrecio)
    ) {
      return '';
    }
    return (((valorPrecio - valorCosto) / valorCosto) * 100).toFixed(2);
  }

  /** Completa el campo que el usuario no está editando. */
  function sincronizarItem(item) {
    if (item.campo_precio === 'PRECIO') {
      return {
        ...item,
        porcentaje_ganancia: porcentajeDesdePrecioItem(
          item.costo_usd_unitario,
          item.precio_venta_usd_unitario
        ),
      };
    }

    return {
      ...item,
      precio_venta_usd_unitario: precioDesdePorcentajeItem(
        item.costo_usd_unitario,
        item.porcentaje_ganancia
      ),
    };
  }

  function subtotalVentaItem(item) {
    const precio = Number(item.precio_venta_usd_unitario);
    const cantidad = Number(item.cantidad);
    if (!Number.isFinite(precio) || !Number.isFinite(cantidad)) return 0;
    return precio * cantidad;
  }

  function ventaTotalUsd(items = form.items) {
    return items.reduce((total, item) => total + subtotalVentaItem(item), 0);
  }

  function ventaTotalBs(items = form.items, tasa = form.tasa_venta_valor) {
    const valorTasa = Number(tasa);
    if (!Number.isFinite(valorTasa)) return 0;
    return ventaTotalUsd(items) * valorTasa;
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
    const { name, value } = event.target;
    setForm((previo) => ({ ...previo, [name]: value }));
  }

  function onTasaVentaFuente(event) {
    const fuente = event.target.value;
    const tasa = buscarTasa(fuente);
    setForm((previo) => ({
      ...previo,
      tasa_venta_fuente: fuente,
      tasa_venta_valor: tasa ? tasa.valor_bs_por_usd : previo.tasa_venta_valor,
    }));
  }

  function onItemChange(index, field, value) {
    setForm((previo) => ({
      ...previo,
      items: previo.items.map((item, posicion) => {
        if (posicion !== index) return item;

        const siguiente = { ...item, [field]: value };
        if (field === 'porcentaje_ganancia') {
          siguiente.campo_precio = 'PORCENTAJE';
        }
        if (field === 'precio_venta_usd_unitario') {
          siguiente.campo_precio = 'PRECIO';
        }
        return sincronizarItem(siguiente);
      }),
    }));
  }

  function onItemFuente(index, fuente) {
    const tasa = buscarTasa(fuente);
    setForm((previo) => ({
      ...previo,
      items: previo.items.map((item, posicion) =>
        posicion === index
          ? {
              ...item,
              tasa_compra_fuente: fuente,
              ...(tasa ? { tasa_compra_valor: tasa.valor_bs_por_usd } : {}),
            }
          : item
      ),
    }));
  }

  function onProducto(index, productoId) {
    const producto = productos.find(
      (item) => String(item.id) === String(productoId)
    );
    setForm((previo) => ({
      ...previo,
      items: previo.items.map((item, posicion) => {
        if (posicion !== index) return item;
        if (!producto) return { ...item, producto: '' };
        return sincronizarItem({
          ...item,
          producto: producto.id,
          nombre_snapshot: producto.nombre,
          costo_usd_unitario: producto.costo_usd,
        });
      }),
    }));
  }

  function agregarItem() {
    setForm((previo) => ({
      ...previo,
      items: [
        ...previo.items,
        {
          ...nuevoItem(),
          tasa_compra_fuente: previo.tasa_venta_fuente,
          tasa_compra_valor: previo.tasa_venta_valor,
        },
      ],
    }));
  }

  function quitarItem(index) {
    if (form.items.length === 1) return;
    setForm((previo) => ({
      ...previo,
      items: previo.items.filter((_, posicion) => posicion !== index),
    }));
  }

  function construirPayload(conNombre) {
    return {
      ...(conNombre ? { nombre: form.nombre } : {}),
      tasa_venta_fuente: form.tasa_venta_fuente,
      tasa_venta_valor: form.tasa_venta_valor,
      modo: 'ITEM',
      items: form.items.map((item, index) => ({
        ...(item.producto ? { producto: item.producto } : {}),
        nombre_snapshot: item.nombre_snapshot || `Ítem ${index + 1}`,
        costo_usd_unitario: item.costo_usd_unitario,
        cantidad: item.cantidad,
        tasa_compra_fuente: item.tasa_compra_fuente,
        tasa_compra_valor: item.tasa_compra_valor,
        ...(item.precio_venta_usd_unitario !== ''
          ? { precio_venta_usd_unitario: item.precio_venta_usd_unitario }
          : {}),
        ...(item.porcentaje_ganancia !== ''
          ? { porcentaje_ganancia: item.porcentaje_ganancia }
          : {}),
      })),
    };
  }

  function validarPrecio() {
    for (const [indice, item] of form.items.entries()) {
      const costo = Number(item.costo_usd_unitario);
      if (!(costo > 0)) {
        setError(`El ítem ${indice + 1} necesita un costo mayor que cero.`);
        return false;
      }

      const precio = Number(item.precio_venta_usd_unitario);
      const porcentaje = Number(item.porcentaje_ganancia);
      const tienePrecio =
        item.precio_venta_usd_unitario !== '' && precio > 0;
      const tienePorcentaje =
        item.porcentaje_ganancia !== '' && Number.isFinite(porcentaje);

      if (!tienePrecio && !tienePorcentaje) {
        setError(
          `El ítem ${indice + 1} necesita un precio de venta o un porcentaje de ganancia.`
        );
        return false;
      }
    }
    return true;
  }

  async function calcular(event) {
    event.preventDefault();
    setError('');
    setResultado(null);
    if (!validarPrecio()) return;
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

    if (!validarPrecio()) return;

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

  const productosActivos = productos.filter((producto) => producto.activo);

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
                min="0.01"
                step="0.01"
                name="tasa_venta_valor"
                value={form.tasa_venta_valor}
                onChange={onChange}
                required
              />
            </label>
          </div>

          <h3 className="subsection-title">Ítems</h3>

          {form.items.map((item, index) => (
            <div className="item-block" key={index}>
              <label className="item-producto">
                Producto del catálogo
                <select
                  value={item.producto || ''}
                  onChange={(event) => onProducto(index, event.target.value)}
                >
                  <option value="">— Ítem manual —</option>
                  {productosActivos.map((producto) => (
                    <option key={producto.id} value={producto.id}>
                      {producto.nombre} · ${fmt(producto.costo_usd)}
                    </option>
                  ))}
                </select>
              </label>

              <div className="item-row">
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
                  min="0.01"
                  step="0.01"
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

              <div className="item-venta">
                <label>
                  % ganancia
                  <input
                    type="number"
                    step="0.01"
                    value={item.porcentaje_ganancia}
                    onChange={(event) =>
                      onItemChange(
                        index,
                        'porcentaje_ganancia',
                        event.target.value
                      )
                    }
                    placeholder="Ej: 30"
                  />
                </label>

                <label>
                  Precio venta unitario (USD)
                  <input
                    type="number"
                    min="0.01"
                    step="0.01"
                    value={item.precio_venta_usd_unitario}
                    onChange={(event) =>
                      onItemChange(
                        index,
                        'precio_venta_usd_unitario',
                        event.target.value
                      )
                    }
                    placeholder="Ej: 3.90"
                  />
                </label>

                <div className="item-subtotal">
                  <span className="stat-label">Subtotal venta</span>
                  <strong>${fmt(subtotalVentaItem(item))}</strong>
                  <span className="muted">
                    Bs{' '}
                    {fmt(
                      subtotalVentaItem(item) *
                        Number(form.tasa_venta_valor || 0)
                    )}
                  </span>
                </div>
              </div>
            </div>
          ))}

          <div className="items-footer">
            <button type="button" className="btn btn-ghost" onClick={agregarItem}>
              + Agregar ítem
            </button>
            <div className="totals-inline">
              <span>
                Costo total: <strong>Bs {fmt(costoTotalBs())}</strong>
              </span>
              <span>
                Venta total: <strong>Bs {fmt(ventaTotalBs())}</strong>
              </span>
              <span>
                Ganancia estimada:{' '}
                <strong>Bs {fmt(ventaTotalBs() - costoTotalBs())}</strong>
              </span>
            </div>
          </div>

          <div className="form-actions">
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
              <div>
                <span className="stat-label">Venta en USD</span>
                <strong>${fmt(resultado.total_venta_usd)}</strong>
              </div>
            </div>

            {resultado.items?.length > 0 && (
              <div className="table-wrap result-items">
                <table>
                  <thead>
                    <tr>
                      <th>Ítem</th>
                      <th>Costo Bs</th>
                      <th>Venta Bs</th>
                      <th>Ganancia Bs</th>
                    </tr>
                  </thead>
                  <tbody>
                    {resultado.items.map((item, index) => (
                      <tr key={index}>
                        <td>{item.nombre_snapshot}</td>
                        <td>Bs {fmt(item.subtotal_bs)}</td>
                        <td>Bs {fmt(item.subtotal_venta_bs)}</td>
                        <td>
                          Bs{' '}
                          {fmt(
                            Number(item.subtotal_venta_bs) -
                              Number(item.subtotal_bs)
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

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
                    <td>{etiquetaModo(presupuesto.modo)}</td>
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
