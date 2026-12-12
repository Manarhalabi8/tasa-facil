# TasaFácil: Calculadora de Tasas de Cambio y Presupuestos para Emprendedores

Aplicación web para emprendedores y pequeños negocios venezolanos que permite
consultar las tasas del día (BCV, Euro, Binance), convertir montos USD↔Bs y
calcular presupuestos de compra-venta considerando el diferencial cambiario real.

---

## Metodología de Desarrollo en V — Rama Descendente

### 1. Análisis de Requisitos (Requirement Gathering)

**Necesidad del usuario:** En Venezuela, los proveedores venden en dólares a
distintas tasas (BCV, Euro, Binance), pero el vendedor final suele estar obligado
a vender a tasa BCV. Esto genera un diferencial cambiario que el emprendedor debe
considerar para no vender a pérdida. No existe una herramienta accesible que
combine tasas del día + cálculo de presupuestos con tasas de compra y venta
diferenciadas.

**Requisitos funcionales clave:**
- Consulta pública de las tres tasas del día con variación y spread.
- Conversor USD↔Bs en las tres tasas.
- Calculadora de presupuestos multi-ítem con tasa de compra por ítem y tasa de venta global.
- Dos modos de cálculo: precio→% ganancia y % ganancia→precio.
- Ganancia expresada en Bs y en las tres tasas USD.
- Alerta de venta a pérdida.
- Registro de usuarios para guardar presupuestos, productos e historial.
- Exportación a PDF (cotización) y Excel (listado).
- Administrador que gestiona usuarios y corrige tasas manualmente.

**Roles:** Visitante, Usuario y Administrador.

### 2. Análisis del Sistema (System Analysis)

**Comportamiento general:** La aplicación tiene dos grandes áreas:

- **Área pública (Visitante):** tasas del día, conversor y calculadora en modo
  efímero (sin guardar). No requiere autenticación.
- **Área privada (Usuario):** gestión de productos, creación/edición de
  presupuestos, historial, exportación y perfil de negocio.
- **Área administrativa (Administrador):** gestión de usuarios y tasas desde
  Django Admin.

**Arquitectura funcional:** El proyecto combina dos capas que comparten la misma
base de datos:

1. **Web tradicional:** Django con renderizado de plantillas (SSR). El flujo es
   request → vista Django → modelo → template → respuesta.
2. **API REST + SPA:** `Django REST Framework` expone `/api/v1/` con JWT, y una
   aplicación `React` construida con `Vite` la consume como cliente separado.

Ambas capas reutilizan los mismos modelos, servicios de cálculo y reglas de
negocio, de modo que los datos guardados desde la web clásica son visibles en la
SPA y viceversa.

En ejecución, Django sirve la SPA compilada en la raíz (`http://localhost:8000`),
por lo que la aplicación completa y la API comparten una sola dirección. La web
clásica se conserva en `/inicio/` y `/cuenta/`.

**Módulos funcionales:**
1. Tasas (consulta, historial, spread, actualización automática).
2. Conversión (USD↔Bs).
3. Autenticación (registro, login, perfil de negocio).
4. Productos (CRUD del catálogo del usuario).
5. Presupuestos (cálculo, guardado, historial, edición).
6. Exportación (PDF y Excel).
7. Administración (Django Admin).

**Justificación del login:** La autenticación no es un requisito artificial; es
la puerta de entrada al historial y la reutilización de presupuestos y catálogos.
El Visitante puede probar la calculadora sin registrarse, pero guardar requiere
cuenta, asociando los datos a un emprendedor concreto.

### 3. Diseño de Software / Arquitectura (Software Design)

**Stack tecnológico:**
- **Backend:** Python 3.12 + Django 5.x.
- **API:** Django REST Framework + JWT (SimpleJWT) + drf-spectacular.
- **Base de datos:** PostgreSQL 15 (vía Docker).
- **Frontend web:** Django Templates.
- **SPA:** React 18 + Vite 5 + React Router + Axios (carpeta `frontend/`).
- **Gráficos:** Chart.js.
- **Exportación:** ReportLab (PDF) + openpyxl (Excel).
- **Tasas automáticas:** librería `pyDolarVenezuela` / API pública de Binance.
- **Contenedores:** Docker + docker-compose (servicios `db`, `web`, `spa_build` y `frontend` opcional para desarrollo).

**Componentes principales:**
- `config/` — configuración del proyecto Django.
- `tasas/` — modelo Tasa, servicio de actualización, vistas públicas.
- `cuentas/` — autenticación + perfil de negocio.
- `productos/` — catálogo de productos del usuario.
- `presupuestos/` — cálculo, guardado, historial, exportación.
- `templates/` — plantillas base, públicas y privadas.

**Interfaces:**
- Web pública: `/` (home), `/tasas/`, `/conversor/`, `/presupuesto/probar/`.
- Web privada: `/cuenta/panel/`, `/productos/`, `/presupuestos/`.
- API REST: `/api/v1/` (documentada en `/api/v1/docs/`).
- SPA: `http://localhost:8000` (login, panel, tasas, productos, presupuestos).
  En desarrollo también puede usarse Vite en `http://localhost:5173`.
- Admin: `/admin/`.

**Seguridad:** Uso de `django.contrib.auth`, vistas protegidas con
`@login_required`, permisos por grupo, CSRF en formularios, contraseñas
hasheadas, y snapshots de tasas en presupuestos para integridad histórica.

### 4. Diseño de Módulos (Module Design)

**Módulo Tasas:**
- Modelo `Tasa` con `fuente` (BCV/Euro/Binance), `valor_bs_por_usd`, `fecha`,
  `origen` (auto/manual). Restricción única en `(fuente, fecha)`.
- Servicio `actualizar_tasas()` invocado por comando de gestión (cron diario).
- Fallback: si la API falla, se reutiliza la última tasa guardada con flag
  `desactualizada=True` en la vista.

**Módulo Conversión:**
- Función pura `convertir(monto, tasa_origen, tasa_destino)` reutilizada por
  el conversor y por el cálculo de presupuestos.

**Módulo Autenticación:**
- `User` de Django + `PerfilNegocio` (OneToOne) con nombre, RIF, teléfono, logo.
- Registro por email (`USERNAME_FIELD='email'`), sin verificación.

**Módulo Productos:**
- CRUD estándar. Cada producto pertenece a un usuario. Costo en USD.

**Módulo Presupuestos:**
- Modelos `Presupuesto` e `ItemPresupuesto`.
- Cada ítem guarda snapshot de `tasa_compra_fuente` y `tasa_compra_valor`.
- El presupuesto guarda snapshot de `tasa_venta_fuente` y `tasa_venta_valor`.
- Lógica de cálculo (pseudocódigo):

```
total_costo_bs = Σ (costo_usd_unitario × cantidad × tasa_compra_valor_ítem)
total_venta_bs = total_venta_usd × tasa_venta_valor

# Modo A (precio conocido)
porcentaje_ganancia = (total_venta_bs - total_costo_bs) / total_costo_bs × 100

# Modo B (ganancia objetivo)
total_venta_bs = total_costo_bs × (1 + porcentaje_objetivo / 100)
total_venta_usd = total_venta_bs / tasa_venta_valor

ganancia_bs = total_venta_bs - total_costo_bs
ganancia_usd_bcv    = ganancia_bs / tasa_bcv
ganancia_usd_euro   = ganancia_bs / tasa_euro
ganancia_usd_binance= ganancia_bs / tasa_binance
```

- Alerta `venta_a_perdida=True` si `ganancia_bs <= 0`.

**Módulo Exportación:**
- Vista `export_pdf(presupuesto_id)` → genera PDF con ReportLab, incluye datos
  del `PerfilNegocio`.
- Vista `export_xlsx()` → genera Excel con openpyxl, listado del historial.

**Módulo Administración:**
- `admin.site.register(Tasa, TasaAdmin)` con edición de valor y origen.
- Admin de usuarios estándar de Django.

### Punto de Inflexión: Codificación (Coding)

A partir de este punto inicia la construcción del código siguiendo la fase
ascendente de verificación (pruebas unitarias por módulo, pruebas de integración
de cálculo de presupuestos, y pruebas de aceptación con usuarios reales).

---

## Puesta en marcha con Docker

Requisitos: Docker Desktop en ejecución. No se necesita Python ni Node locales:
todo corre en contenedores.

```bash
# Levantar todo (base de datos + build de la SPA + Django)
docker compose up --build -d

# Aplicar migraciones
docker compose exec web python manage.py migrate

# Crear superusuario (pide email, username y contraseña)
docker compose exec web python manage.py createsuperuser

# Ver logs si algo falla
docker compose logs -f web
docker compose logs spa_build

# Detener
docker compose down
```

`docker compose up` compila primero la SPA con el servicio `spa_build` y luego
arranca Django, que sirve el build en la raíz. Todo queda en **una sola URL**:

- Aplicación completa (SPA React): `http://localhost:8000`
- Web clásica con plantillas: `http://localhost:8000/inicio/`
- Admin de Django: `http://localhost:8000/admin/`
- Swagger UI: `http://localhost:8000/api/v1/docs/`
- ReDoc: `http://localhost:8000/api/v1/redoc/`

Si estás programando el frontend y quieres recarga en caliente, levanta también
el servidor de Vite (perfil opcional `dev`) en `http://localhost:5173`:

```bash
docker compose --profile dev up -d
```

Para ejecutar las pruebas dentro del contenedor:

```bash
docker compose exec web python manage.py test
```

También se pueden ejecutar sin Docker con SQLite:

```bash
DB_ENGINE=django.db.backends.sqlite3 python manage.py migrate
DB_ENGINE=django.db.backends.sqlite3 python manage.py test
```

---

## API REST (Django REST Framework)

La API está versionada en `/api/v1/` y usa **JWT** (SimpleJWT).

### Documentación

- Swagger UI: `http://localhost:8000/api/v1/docs/`
- ReDoc: `http://localhost:8000/api/v1/redoc/`
- Esquema OpenAPI: `http://localhost:8000/api/v1/schema/`
- Salud: `http://localhost:8000/api/v1/health/`

### Autenticación

1. Registrar usuario: `POST /api/v1/auth/register/`
2. Obtener tokens: `POST /api/v1/auth/token/` con `{"email": "...", "password": "..."}`
3. Enviar el token en cada petición: `Authorization: Bearer <access>`
4. Renovar: `POST /api/v1/auth/token/refresh/`
5. Cerrar sesión (blacklist): `POST /api/v1/auth/logout/`

### Recursos principales

| Recurso | Ruta | Permisos |
|---|---|---|
| Tasas | `/api/v1/tasas/` | Lectura pública, escritura admin |
| Tasas actuales | `/api/v1/tasas/actuales/` | Público |
| Conversión | `/api/v1/tasas/convertir/` | Público |
| Actualizar tasas | `/api/v1/tasas/actualizar/` | Admin |
| Productos | `/api/v1/productos/` | Dueño autenticado |
| Presupuestos | `/api/v1/presupuestos/` | Dueño autenticado |
| Cálculo efímero | `/api/v1/presupuestos/calcular/` | Público |
| Exportar PDF | `/api/v1/presupuestos/{id}/export_pdf/` | Dueño |
| Exportar Excel | `/api/v1/presupuestos/export_xlsx/` | Autenticado |
| Usuarios | `/api/v1/auth/users/` | Admin |

### Seguridad implementada

- Contraseñas hasheadas con el sistema de Django.
- JWT con access de 30 minutos y refresh de 7 días.
- Rotación de refresh y blacklist al cerrar sesión.
- Permisos por rol (`IsAdminUser`) y por objeto (`EsPropietario`).
- CORS restringido a los orígenes de desarrollo de Vite (en `8000` todo es
  mismo origen).
- Throttling para peticiones anónimas y autenticadas.
- Validación de datos con serializers y transacciones atómicas.

---

## Frontend (Vite.js + React)

El frontend vive en `frontend/` y consume la API en `/api/v1/`.

Docker Compose lo compila (`spa_build`) y Django sirve el resultado en
`http://localhost:8000`. Así la aplicación completa y la API comparten origen,
sin CORS y con una sola dirección.

Para desarrollar el frontend con recarga en caliente, usa el perfil `dev`, que
levanta Vite en `http://localhost:5173` haciendo proxy de `/api` a Django:

```bash
docker compose --profile dev up -d
```

Para ejecutarlo fuera de Docker (requiere Node 20+):

```bash
cd frontend
npm install
npm run dev
npm run build   # genera frontend/dist, que Django sirve en /
```

Configuración opcional en `frontend/.env`:

```env
VITE_API_URL=/api/v1
VITE_PROXY_TARGET=http://localhost:8000
```

### Pantallas incluidas

- Login y registro con JWT.
- Panel con resumen y tasas actuales.
- Tasas: consulta y conversor USD↔Bs.
- Productos: CRUD del catálogo.
- Presupuestos: cálculo, guardado, historial y exportación PDF/Excel.
