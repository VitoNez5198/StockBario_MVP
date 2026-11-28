from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import Cliente, EstadoVenta, Producto, Venta
from app.schemas.dashboard import (
    AlertaProductoDashboard,
    ResumenDashboardPublico,
    VentaRecienteDashboard,
)
from app.services.caja_service import obtener_estado_caja_actual
from app.services.lotes_service import evaluar_estado_producto, evaluar_oferta


def _inicio_hoy_utc() -> datetime:
    try:
        tz = ZoneInfo("America/Santiago")
    except ZoneInfoNotFoundError:
        tz = timezone(timedelta(hours=-3))
    ahora_local = datetime.now(tz)
    inicio_local = ahora_local.replace(hour=0, minute=0, second=0, microsecond=0)
    return inicio_local.astimezone(timezone.utc)


def _es_de_hoy(dt: datetime, inicio_hoy_utc: datetime) -> bool:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt >= inicio_hoy_utc


def obtener_resumen_dashboard(db: Session, almacen_id: int) -> ResumenDashboardPublico:
    inicio_hoy = _inicio_hoy_utc()

    ventas_stmt = (
        select(Venta)
        .options(joinedload(Venta.usuario))
        .where(
            Venta.almacen_id == almacen_id,
            Venta.estado == EstadoVenta.COMPLETADA.value,
        )
        .order_by(Venta.creada_en.desc())
    )
    ventas_almacen = db.scalars(ventas_stmt).unique().all()
    ventas_hoy = [v for v in ventas_almacen if _es_de_hoy(v.creada_en, inicio_hoy)]

    ventas_hoy_total = sum(v.total for v in ventas_hoy)
    ventas_hoy_cantidad = len(ventas_hoy)
    ultimas_ventas = [
        VentaRecienteDashboard(
            id=v.id,
            folio=v.folio,
            metodo_pago=v.metodo_pago,
            total=v.total,
            usuario_nombre=v.usuario.nombre if v.usuario else "",
            creada_en=v.creada_en,
        )
        for v in ventas_hoy[:6]
    ]

    estado_caja = obtener_estado_caja_actual(db, almacen_id)
    caja_abierta = estado_caja.abierta and estado_caja.turno is not None
    caja_id = estado_caja.turno.id if caja_abierta and estado_caja.turno else None
    efectivo_esperado = (
        estado_caja.turno.efectivo_esperado if caja_abierta and estado_caja.turno else 0
    )

    clientes_deuda = db.scalars(
        select(Cliente).where(
            Cliente.almacen_id == almacen_id,
            Cliente.activo.is_(True),
            Cliente.deuda_actual > 0,
        )
    ).all()
    fiados_total = sum(c.deuda_actual for c in clientes_deuda)
    fiados_cuentas = len(clientes_deuda)

    productos = (
        db.scalars(
            select(Producto)
            .options(joinedload(Producto.lotes))
            .where(Producto.almacen_id == almacen_id, Producto.activo.is_(True))
            .order_by(Producto.nombre.asc())
        )
        .unique()
        .all()
    )

    por_vencer = 0
    vencidos = 0
    stock_bajo = 0
    en_oferta = 0
    alertas_vencido: list[AlertaProductoDashboard] = []
    alertas_por_vencer: list[AlertaProductoDashboard] = []
    alertas_stock: list[AlertaProductoDashboard] = []

    for prod in productos:
        info = evaluar_estado_producto(prod)
        oferta = evaluar_oferta(prod)
        if oferta["en_oferta"]:
            en_oferta += 1

        tiene_vencido = info["estado_vencimiento"] == "VENCIDO" or info["stock_vencido"] > 0
        es_por_vencer = info["estado_vencimiento"] == "POR_VENCER"
        es_stock_bajo = info["stock_vendible"] <= prod.stock_minimo

        if tiene_vencido:
            vencidos += 1
            alertas_vencido.append(
                AlertaProductoDashboard(
                    producto_id=prod.id,
                    nombre=prod.nombre,
                    tipo="VENCIDO",
                    detalle=f"{float(info['stock_vencido'] or prod.stock_actual):g} {prod.unidad} vencido(s)",
                    enlace="/inventario",
                )
            )
        if es_por_vencer:
            por_vencer += 1
            fecha_txt = (
                info["proxima_fecha"].strftime("%d/%m/%Y") if info["proxima_fecha"] else ""
            )
            alertas_por_vencer.append(
                AlertaProductoDashboard(
                    producto_id=prod.id,
                    nombre=prod.nombre,
                    tipo="POR_VENCER",
                    detalle=f"Vence {fecha_txt} ({float(info['stock_vendible']):g} {prod.unidad})",
                    enlace="/inventario",
                )
            )
        if es_stock_bajo:
            stock_bajo += 1
            alertas_stock.append(
                AlertaProductoDashboard(
                    producto_id=prod.id,
                    nombre=prod.nombre,
                    tipo="STOCK_BAJO",
                    detalle=f"Stock {float(info['stock_vendible']):g} / min {float(prod.stock_minimo):g} {prod.unidad}",
                    enlace="/compras",
                )
            )

    alertas = (alertas_vencido + alertas_por_vencer + alertas_stock)[:6]

    return ResumenDashboardPublico(
        ventas_hoy_total=ventas_hoy_total,
        ventas_hoy_cantidad=ventas_hoy_cantidad,
        caja_abierta=caja_abierta,
        caja_id=caja_id,
        efectivo_esperado=efectivo_esperado,
        fiados_total=fiados_total,
        fiados_cuentas=fiados_cuentas,
        por_vencer=por_vencer,
        vencidos=vencidos,
        stock_bajo=stock_bajo,
        en_oferta=en_oferta,
        ultimas_ventas=ultimas_ventas,
        alertas=alertas,
    )
