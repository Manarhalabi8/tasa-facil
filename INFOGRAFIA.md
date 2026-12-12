# TasaFácil — Contenido para la infografía

> **Título:** TasaFácil
> **Subtítulo:** Tasas de cambio y presupuestos reales para emprendedores venezolanos.
> **Línea técnica:** Django 5 · Django REST Framework · JWT · React · Vite · PostgreSQL · Docker

---

## 1. El problema

En Venezuela conviven varias tasas de cambio y cada una afecta de forma distinta al
negocio:

- El **proveedor** cobra en dólares usando la tasa del día (BCV, Euro o Binance).
- El **emprendedor** muchas veces está obligado a vender en bolívares a otra tasa.
- Esa diferencia es el **diferencial cambiario**: si no se calcula, se vende a pérdida.
- Hacerlo a mano en hojas de cálculo es lento, propenso a errores y difícil de repetir.

> **Idea fuerza:** “Ganar en dólares no es lo mismo que ganar en bolívares.”

---

## 2. La solución

**TasaFácil** centraliza las tasas del día y calcula el presupuesto completo
comparando la tasa de **compra** de cada producto con la tasa de **venta** del negocio.

Incluye:

- Consulta de las tres tasas del día: **BCV, Euro y Binance**.
- Conversor **USD ↔ Bs**.
- Presupuestos multi-ítem con tasa de compra por producto.
- Ganancia expresada en **bolívares** y en las **tres tasas USD**.
- **Alerta automática** cuando el presupuesto se vende a pérdida.
- Historial, edición y exportación a **PDF** y **Excel**.

---

## 3. Cifras clave (para los “big numbers”)

| Indicador | Valor |
|---|---|
| Fuentes de tasa integradas | **3** (BCV, Euro, Binance) |
| Modos de cálculo | **2** (% objetivo y precio conocido) |
| Módulos de negocio | **4** (cuentas, tasas, productos, presupuestos) |
| Modelos de datos | **6** |
| Rutas REST documentadas | **25** |
| Operaciones de API | **45** |
| Pruebas automatizadas | **15** |
| Autenticación | **JWT al 100%** |

---

## 4. Módulos del sistema

### Cuentas
Registro e inicio de sesión con email, JWT, perfil de negocio (nombre, RIF, teléfono,
logo) y administración de usuarios para el staff.

### Tasas
BCV, Euro y Binance con valor histórico, filtros por fuente y fecha, conversión
USD↔Bs y sincronización automática desde el proveedor externo.

### Productos
Catálogo personal: nombre, costo en USD, unidad de medida, proveedor y estado
activo/inactivo. Cada usuario administra solo sus productos.

### Presupuestos
Ítems con **snapshot de la tasa de compra**, tasa de venta global, cálculo de
totales, ganancia, porcentaje real, alerta de pérdida, historial y exportaciones.

---

## 5. Flujo de cálculo (el corazón de la app)

```
Costo del ítem   = costo USD × cantidad × tasa de compra
Costo total      = suma de todos los ítems

Modo % objetivo  → venta total = costo total × (1 + % / 100)
Modo precio      → venta total = precio USD × tasa de venta

Ganancia         = venta total − costo total
% ganancia real  = ganancia / costo total × 100

Ganancia en USD  = ganancia Bs / tasa BCV, Euro y Binance
Alerta           → si ganancia ≤ 0 se marca “venta a pérdida”
```

**Ejemplo real:** costo Bs 2.817,97 · venta Bs 3.663,36 · ganancia Bs 845,39 ·
30 % real · equivalente a $0,90 / $0,83 / $0,77 según la tasa.

---

## 6. Roles y permisos

| Rol | Puede hacer |
|---|---|
| **Visitante** | Ver tasas, convertir montos y usar la calculadora sin guardar |
| **Emprendedor** | Gestionar sus productos y presupuestos, exportar PDF/Excel |
| **Administrador** | Gestionar tasas, sincronizar el proveedor y administrar usuarios |

Regla clave: **cada usuario solo ve y modifica sus propios datos** (permisos por
objeto), salvo el staff.

---

## 7. Arquitectura

```
                 ┌──────────────────────────────┐
                 │          Navegador           │
                 └──────────────┬───────────────┘
                                │
                 ┌──────────────▼───────────────┐
                 │   SPA React + Vite (UI)      │
                 │   Login JWT · Panel · CRUD   │
                 └──────────────┬───────────────┘
                                │ HTTP + JSON (JWT)
                 ┌──────────────▼───────────────┐
                 │   API REST  /api/v1/         │
                 │   Django + DRF + Swagger     │
                 └──────────────┬───────────────┘
                                │
                 ┌──────────────▼───────────────┐
                 │      PostgreSQL 15           │
                 └──────────────────────────────┘
```

- La SPA y la API comparten **una sola URL** (`http://localhost:8000`).
- La web clásica con plantillas se conserva en `/inicio/`.
- La API está versionada y documentada automáticamente.

---

## 8. Stack tecnológico

| Capa | Tecnologías |
|---|---|
| Backend | Python 3.12 · Django 5.0 |
| API | Django REST Framework · SimpleJWT · drf-spectacular |
| Base de datos | PostgreSQL 15 |
| Frontend | React 18 · Vite 5 · React Router · Axios |
| Exportaciones | ReportLab (PDF) · openpyxl (Excel) |
| Infraestructura | Docker · Docker Compose |
| Documentación | Swagger UI · ReDoc · esquema OpenAPI |

---

## 9. Endpoints principales

| Recurso | Ruta | Acceso |
|---|---|---|
| Registro | `POST /api/v1/auth/register/` | Público |
| Login JWT | `POST /api/v1/auth/token/` | Público |
| Renovar token | `POST /api/v1/auth/token/refresh/` | Público |
| Cerrar sesión | `POST /api/v1/auth/logout/` | Autenticado |
| Tasas actuales | `GET /api/v1/tasas/actuales/` | Público |
| Conversión | `POST /api/v1/tasas/convertir/` | Público |
| Sincronizar tasas | `POST /api/v1/tasas/actualizar/` | Admin |
| Productos | `/api/v1/productos/` | Dueño |
| Presupuestos | `/api/v1/presupuestos/` | Dueño |
| Cálculo efímero | `POST /api/v1/presupuestos/calcular/` | Público |
| Exportar PDF | `GET /api/v1/presupuestos/{id}/export_pdf/` | Dueño |
| Exportar Excel | `GET /api/v1/presupuestos/export_xlsx/` | Autenticado |
| Salud | `GET /api/v1/health/` | Público |
| Swagger | `GET /api/v1/docs/` | Público |

---

## 10. Seguridad

- Contraseñas **hasheadas** por Django.
- **JWT**: access de 30 minutos, refresh de 7 días.
- **Rotación** de refresh y **blacklist** al cerrar sesión.
- Permisos por **rol** (`IsAdminUser`) y por **objeto** (`EsPropietario`).
- **CORS/CSRF** restringidos a los orígenes del frontend.
- **Throttling** para peticiones anónimas, autenticadas y login.
- Validación con serializers y operaciones **atómicas** en base de datos.

---

## 11. Calidad y documentación

- **15 pruebas automatizadas**: cálculo, API, autenticación, permisos y exportaciones.
- Verificación de configuración (`check`) y esquema OpenAPI **sin errores**.
- Build de producción del frontend verificado.
- Documentación interactiva en `/api/v1/docs/` y `/api/v1/redoc/`.

---

## 12. Cómo se usa (5 pasos)

1. **Entrar** con email y contraseña (JWT).
2. **Revisar** las tasas del día y convertir montos.
3. **Registrar** los productos con su costo en USD.
4. **Crear** el presupuesto con la tasa de compra de cada ítem y la tasa de venta.
5. **Analizar** la ganancia y **exportar** el presupuesto en PDF o Excel.

---

## 13. Mensaje de cierre

> **“Decide con la tasa real, no con la que te impone el mercado.”**
>
> TasaFácil · Calcula, compara y vende sin perder.

---

## 14. Sugerencias visuales (opcional)

- **Paleta:** azul profundo + turquesa para datos, verde para ganancia, rojo para pérdida.
- **Iconos:** billete (tasas), caja (productos), calculadora (presupuestos), escudo (seguridad).
- **Estructura recomendada:** problema → solución → cifras → módulos → flujo de cálculo → arquitectura → seguridad → cierre.
- **Tipografía:** una sans-serif para títulos (p. ej. Inter / Poppins) y otra para cifras grandes.
- **Jerarquía:** los números clave y las fórmulas deben ser lo más grande de la infografía.
