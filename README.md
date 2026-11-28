# StockBarrio — Plataforma Web SaaS de Inventario y POS

Plataforma web de gestión comercial, control de inventario y Punto de Venta (POS) diseñada específicamente para almacenes de barrio y minimarkets de proximidad.

**Taller de Proyecto de Especialidad (AIEP — Ingeniería en Informática, Sección 16156)**  
**Equipo:** Víctor Antonio Martínez Santibáñez & Sebastián Andrés Aravena Osorio

---

## Alcance del MVP (alineado con Canvas, Cadena de Valor y Entregable Parte I)

1. **Terminal POS Rápido (`<10s` por venta):** Operación fluida por teclado y lector de código de barras USB 1D/2D, cálculo de vuelto, comprobante interno de 80mm (sin timbraje SII ni Transbank según delimitación) e historial con reimpresión/anulación.
2. **Inventario & Semáforo de Caducidad:** Trazabilidad completa de movimientos (entradas, salidas, mermas, ajustes), tandas opcionales por vencimiento con descuento automático **FEFO** en POS y alertas preventivas (≤ 7 días + bloqueo real si no queda stock vigente).
3. **Libreta Digital de Fiados:** Gestión de vecinos con límite de crédito, validación atómica en caja, historial de deuda y registro de abonos.
4. **Lista de Compra Sugerida (WhatsApp):** Cálculo automático de reposición `(stock_mínimo × 2) − stock_actual` agrupado por proveedor con copia directa para WhatsApp.
5. **Caja y Arqueo Z:** Apertura de turno, seguimiento por medio de pago y cierre con cuadratura física.
6. **Reportes Analíticos y Resumen Diario:** Panel inicial de estado del negocio, rotación de productos, márgenes de ganancia e indicadores de impacto (**ERI** y **TMV**).

---

## Estado actual del MVP

- **Completado (MVP 100% operativo):** **Landing comercial pública (`/inicio`)** basada en Figma con animaciones al scroll, mockup POS interactivo, plan único (\$14.990/mes + 30 días gratis) y FAQ, **Cuentas SaaS y Multi-Locales (`/cuenta`, `/locales`)** con pantalla split-screen, registro/login por correo y contraseña, creación de locales aislados y cookie persistente de 180 días que reconoce el equipo automáticamente tras reinicios o cortes de luz, autenticación de turnos por PIN y roles (`ADMIN`/`CAJERO`), gestión de usuarios, despliegue PostgreSQL en Render, **Resumen diario (`/`)** con KPIs financieros y de stock en vivo más últimas ventas y alertas prioritarias, **Punto de Venta (`/pos`)** rediseñado (categorías horizontales con conteo, botones rápidos `+1`/`+2`, billetes rápidos, cobro Fiado `Alt+4`, comprobante 80mm y paleta cobalto), **Inventario (`/inventario`)** con semáforo, tandas opcionales FEFO, mermas/ajustes con opciones rápidas en 1 clic, **Ofertas rápidas** (precio oferta, `-10%`/`-20%`/`-30%` y vigencia opcional en Inventario y POS solo para `ADMIN`), **Libreta de Fiados (`/fiados`)** con cuentas corrientes, cupos, abonos e historial por cliente, **Compras Sugeridas WhatsApp (`/compras`)** con acordeón por distribuidora, buscador y gestión de proveedores, **Caja y Arqueo Z (`/caja`)** con efectivo esperado en vivo e historial de cierres, **Reportes Comerciales (`/reportes`, solo `ADMIN`)** con márgenes reales, mermas, rotación, gráfico diario y exportación a **Excel (`.xlsx`)** con 3 hojas y columnas autoajustadas, y **sistema visual unificado** (paleta clara/oscura y menú lateral único en todas las vistas).
- **Siguiente etapa (Sprint 3):** QA integral en producción (Render) y documentación final de defensa.

---

## Stack Tecnológico

- **Backend:** Python 3.12+ / FastAPI / SQLAlchemy 2.0 / Alembic
- **Base de Datos:** PostgreSQL (nube / producción) con fallback a SQLite en desarrollo local
- **Frontend:** Jinja2 + CSS moderno sobrio + JavaScript modular + íconos Lucide
- **Seguridad:** PIN hasheado con `bcrypt`, sesiones firmadas y roles (`ADMIN` / `CAJERO`)
- **Pruebas:** `pytest` + `httpx`
- **Despliegue:** GitHub (`main` / `dev`) → Render / Railway + PostgreSQL gestionado

---

## Puesta en Marcha Local

```bash
# 1. Crear entorno virtual
python -m venv venv
.\venv\Scripts\Activate.ps1

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Configurar variables de entorno
copy .env.example .env

# 4. Levantar servidor de desarrollo
uvicorn app.main:app --reload --port 8000
```

Verificar estado del servidor en: `http://127.0.0.1:8000/api/v1/health`

---

## Flujo de Ramas (Git)

- `main`: Versión estable conectada al despliegue en producción.
- `dev`: Rama de integración del sprint actual.
- `feat/<modulo>` / `fix/<detalle>`: Ramas cortas por tarjeta de Trello.
