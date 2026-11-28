# StockBarrio MVP

Sistema web de gestión operativa para almacenes de barrio y minimarkets en Chile. Centraliza punto de venta (POS), control de inventario con trazabilidad de vencimientos (FEFO), libreta digital de fiados, reposición de compras, apertura/cierre de caja (Arqueo Z) y reportes comerciales con exportación a Excel.

Proyecto desarrollado para **Taller de Proyecto de Especialidad — AIEP (Sección 16156)** por **Víctor Martínez** y **Sebastián Aravena**.

- **Producción (Render):** https://stockbario-mvp.onrender.com/inicio
- **Healthcheck:** https://stockbario-mvp.onrender.com/api/v1/health

---

## Módulos y Rutas Principales

| Ruta | Módulo | Acceso | Descripción |
| :--- | :--- | :--- | :--- |
| `/inicio` | Landing comercial | Público | Propuesta de valor, recorrido de módulos y calculadora de ahorro con plan único (`$14.990/mes`, 30 días gratis, `+$9.990` por sucursal adicional). |
| `/cuenta` | Cuenta maestra | Público | Registro e inicio de sesión del dueño con correo y contraseña. |
| `/locales` | Multi-local | Dueño | Selector y creación de almacenes/sucursales bajo una misma cuenta maestra. |
| `/login` | Acceso por turno | Local | Selección de usuario del local e ingreso rápido con PIN de 4 dígitos. |
| `/` | Resumen diario | `ADMIN` | Panel operativo en vivo dividido en **Montos y Caja** e **Inventario y Alertas**. |
| `/pos` | Punto de Venta | `ADMIN`, `CAJERO` | Cobro rápido con lector de códigos de barras USB, ofertas activas, billetes CLP rápidos, medios de pago (Efectivo, Débito, Transferencia, Fiado) y comprobante térmico de 80mm. |
| `/inventario` | Inventario y FEFO | `ADMIN`, `CAJERO`* | Catálogo, alertas de stock mínimo y vencimiento, tandas/lotes opcionales (FEFO), ofertas rápidas (`-10%`, `-20%`, `-30%`) y registro de merma/ajuste en 1 clic. |
| `/fiados` | Libreta de Fiados | `ADMIN`, `CAJERO` | Cartera de clientes, control de cupo máximo y registro de abonos parciales o totales. |
| `/compras` | Compras y Reposición | `ADMIN` | Lista automática de productos bajo stock mínimo, pedido listo para copiar a WhatsApp y recepción con ingreso de lote/vencimiento. |
| `/caja` | Caja y Arqueo Z | `ADMIN`, `CAJERO` | Apertura de turno con fondo inicial, ventas acumuladas por medio de pago y cierre de caja con cálculo de diferencia de efectivo. |
| `/reportes` | Reportes Comerciales | `ADMIN` | Utilidad y margen real, pérdidas por merma, gráfico diario, ranking de rotación, productos sin movimiento y exportación a Excel (`.xlsx`, 3 hojas). |
| `/usuarios` | Equipo del local | `ADMIN` | Alta, edición y desactivación de cajeros y administradores del local con PIN. |

*\*El rol `CAJERO` tiene acceso de consulta y operación de turno; acciones sensibles como crear ofertas, ajustar costos, ver márgenes, gestionar compras o administrar usuarios están restringidas a `ADMIN`.*

---

## Arquitectura y Decisiones Técnicas

- **Backend:** Python 3.12+, FastAPI, Uvicorn, SQLAlchemy 2.0 y Pydantic v2.
- **Frontend:** Plantillas Jinja2 con HTML5, CSS3 modular y JavaScript nativo (sin frameworks pesados ni build step), pensado para funcionar fluido en PCs de almacén de bajos recursos.
- **Base de datos:** SQLite en desarrollo local (`stockbarrio_dev.db`) y PostgreSQL en producción (Render).
- **Modelo relacional en 3FN (13 tablas):**
  - **Multi-local y usuarios:** `cuentas`, `almacenes`, `usuarios`.
  - **Catálogo e inventario:** `categorias`, `proveedores`, `productos`, `lotes_producto`, `movimientos_stock`.
  - **Fiados:** `clientes`, `abonos_fiado`.
  - **Ventas y caja:** `sesiones_caja`, `ventas`, `detalle_ventas`.
- **Aislamiento multi-local:** Toda consulta y escritura filtra estrictamente por `almacen_id`, permitiendo que una cuenta maestra administre múltiples sucursales sin cruce de datos.
- **Persistencia ante cortes de luz o reinicios:** Las cookies firmadas `HttpOnly` (`sb_cuenta` y `sb_local`, 180 días) mantienen el local vinculado al computador de caja para que al reabrir el navegador el cajero entre directo al teclado PIN.
- **Trazabilidad FEFO opcional:** Al vender o mermar un producto con lotes registrados, el sistema descuenta automáticamente desde la tanda con fecha de vencimiento más próxima.
- **Histórico contable de precios:** `detalle_ventas` congela `precio_costo_momento` y `precio_venta_momento` en cada transacción, garantizando márgenes reales en `/reportes` incluso si los precios cambian después.
- **Lector USB e impresión térmica 80mm:** El POS escucha ráfagas de teclado de lectores de códigos de barras USB de forma global y genera un comprobante interno de 80mm compatible con impresión silenciosa en Chrome (`--kiosk-printing`).

---

## Estructura del Repositorio

```text
StockBarrio_MPV/
├── app/
│   ├── api/v1/          # Routers REST (auth, caja, compras, cuenta, dashboard, fiados, inventario, pos, reportes)
│   ├── core/            # Configuración, conexión BD, seguridad (bcrypt + cookies), semilla inicial
│   ├── models/          # Modelos SQLAlchemy 3FN (almacen, usuario, catalogo, fiado, venta)
│   ├── schemas/         # Esquemas Pydantic de entrada/salida
│   ├── services/        # Lógica de negocio (pos, lotes FEFO, inventario, fiados, compras, caja, dashboard, reportes)
│   ├── static/          # CSS, JS modular por vista e imágenes locales de la landing
│   ├── templates/       # Vistas Jinja2 y comprobante térmico ticket_80mm.html
│   └── main.py          # Punto de entrada FastAPI y rutas de vistas HTML
├── tests/               # 20 pruebas automatizadas con base de datos aislada (conftest.py)
├── requirements.txt     # Dependencias Python
├── render.yaml          # Configuración de despliegue en Render
└── .env.example         # Plantilla de variables de entorno
```

---

## Levantar el Proyecto en Local

### 1. Clonar o actualizar el repositorio

```bash
git clone https://github.com/Victoriouss1/StockBarrio_MPV.git
cd StockBarrio_MPV
git checkout dev
git pull origin dev
```

### 2. Crear entorno virtual e instalar dependencias

En Windows (PowerShell):

```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 3. Configurar variables de entorno

Copiar `.env.example` a `.env` (para uso local basta con los valores por defecto):

```powershell
Copy-Item .env.example .env
```

### 4. Iniciar el servidor de desarrollo

```powershell
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Al iniciar por primera vez se crea `stockbarrio_dev.db` y se carga automáticamente la semilla inicial con datos de demostración.

- **Landing:** `http://127.0.0.1:8000/inicio`
- **Acceso dueño:** `http://127.0.0.1:8000/cuenta`
- **Acceso rápido PIN:** `http://127.0.0.1:8000/login`

---

## Credenciales de Prueba (Semilla Local)

- **Cuenta maestra (`/cuenta`):**
  - Correo: `admin@stockbarrio.cl`
  - Contraseña: `stockbarrio123`
  - Local por defecto: `Almacén de Barrio`
- **Usuarios del local (`/login`):**
  - `Administrador` (`admin`) — PIN: `1234` — Rol: `ADMIN`
  - `Cajero Turno` (`cajero`) — PIN: `5678` — Rol: `CAJERO`
- **Datos precargados:** 8 productos de ejemplo (incluye producto en oferta con vencimiento próximo, producto vencido y productos con stock bajo) y 2 clientes en libreta de fiados (`Sra. Rosa Morales` y `Don Pedro Soto`).

---

## Pruebas Automatizadas

La suite cuenta con **20 pruebas** que cubren salud del sistema, autenticación y roles, cuentas multi-local, inventario/FEFO, ofertas, ventas POS, fiados, compras, caja/arqueo Z, dashboard y reportes/Excel.

```powershell
.\venv\Scripts\pytest.exe -v
```

`tests/conftest.py` aísla la ejecución en una base temporal (`stockbarrio_test.db`), por lo que correr `pytest` no ensucia ni altera `stockbarrio_dev.db`.

---

## Flujo de Ramas y Despliegue

- **`dev`:** Rama de integración y trabajo diario.
- **`main`:** Rama estable conectada al despliegue automático en Render con PostgreSQL.

Antes de pasar cambios a `main`, ejecutar `pytest -v` en local y verificar que los 20 tests pasen sin errores.
