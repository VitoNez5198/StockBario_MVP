import csv
import io
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models import (
    DetalleVenta,
    EstadoVenta,
    MovimientoStock,
    Producto,
    TipoMovimiento,
    Venta,
)
from app.schemas.reportes import (
    MetodoPagoReporte,
    ProductoRotacionItem,
    ProductoSinMovimientoItem,
    ReporteAnaliticoPublico,
    SerieDiariaItem,
)


def _tz_chile():
    try:
        return ZoneInfo("America/Santiago")
    except ZoneInfoNotFoundError:
        return timezone(timedelta(hours=-3))


def _a_fecha_chile(dt: datetime) -> date:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(_tz_chile()).date()


def obtener_reporte_analitico(
    db: Session,
    almacen_id: int,
    fecha_desde: date | None = None,
    fecha_hasta: date | None = None,
) -> ReporteAnaliticoPublico:
    hoy_cl = datetime.now(_tz_chile()).date()
    hasta = fecha_hasta or hoy_cl
    desde = fecha_desde or (hasta - timedelta(days=6))

    if desde > hasta:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La fecha de inicio no puede ser mayor a la fecha de termino",
        )
    if (hasta - desde).days > 366:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El rango maximo permitido es de 366 dias",
        )

    ventas_all = (
        db.scalars(
            select(Venta)
            .options(
                joinedload(Venta.items)
                .joinedload(DetalleVenta.producto)
                .joinedload(Producto.categoria)
            )
            .where(
                Venta.almacen_id == almacen_id,
                Venta.estado == EstadoVenta.COMPLETADA.value,
            )
            .order_by(Venta.creada_en.asc())
        )
        .unique()
        .all()
    )

    ventas_rango: list[tuple[Venta, date]] = []
    for v in ventas_all:
        f_cl = _a_fecha_chile(v.creada_en)
        if desde <= f_cl <= hasta:
            ventas_rango.append((v, f_cl))

    dias_map: dict[date, dict[str, int]] = {}
    cursor = desde
    while cursor <= hasta:
        dias_map[cursor] = {"ventas_total": 0, "ganancia_bruta": 0, "cantidad_ventas": 0}
        cursor += timedelta(days=1)

    metodos_map: dict[str, dict[str, int]] = {
        "EFECTIVO": {"total": 0, "cantidad": 0},
        "DEBITO": {"total": 0, "cantidad": 0},
        "TRANSFERENCIA": {"total": 0, "cantidad": 0},
        "FIADO": {"total": 0, "cantidad": 0},
    }
    prod_agg: dict[int, dict] = {}

    ventas_total = 0
    costo_vendido = 0

    for venta, f_cl in ventas_rango:
        ventas_total += venta.total
        dias_map[f_cl]["ventas_total"] += venta.total
        dias_map[f_cl]["cantidad_ventas"] += 1

        if venta.metodo_pago in metodos_map:
            metodos_map[venta.metodo_pago]["total"] += venta.total
            metodos_map[venta.metodo_pago]["cantidad"] += 1

        costo_venta = 0
        for item in venta.items:
            cant = Decimal(str(item.cantidad))
            costo_item = int(round(cant * Decimal(item.precio_costo_momento)))
            costo_venta += costo_item
            costo_vendido += costo_item

            p = item.producto
            pid = item.producto_id
            if pid not in prod_agg:
                prod_agg[pid] = {
                    "producto_id": pid,
                    "nombre": p.nombre if p else f"Producto #{pid}",
                    "categoria_nombre": (
                        p.categoria.nombre if (p and p.categoria) else "General"
                    ),
                    "unidad": p.unidad if p else "UN",
                    "unidades_vendidas": Decimal("0"),
                    "ingresos": 0,
                    "costo_total": 0,
                    "stock_actual": float(p.stock_actual) if p else 0.0,
                }
            prod_agg[pid]["unidades_vendidas"] += cant
            prod_agg[pid]["ingresos"] += item.subtotal
            prod_agg[pid]["costo_total"] += costo_item

        dias_map[f_cl]["ganancia_bruta"] += venta.total - costo_venta

    cantidad_ventas = len(ventas_rango)
    ticket_promedio = int(round(ventas_total / cantidad_ventas)) if cantidad_ventas > 0 else 0
    ganancia_bruta = ventas_total - costo_vendido
    margen_pct = round((ganancia_bruta / ventas_total) * 100, 1) if ventas_total > 0 else 0.0

    productos_almacen = (
        db.scalars(
            select(Producto)
            .options(joinedload(Producto.categoria))
            .where(Producto.almacen_id == almacen_id)
        )
        .unique()
        .all()
    )
    mapa_prod = {p.id: p for p in productos_almacen}

    mermas_all = db.scalars(
        select(MovimientoStock).where(
            MovimientoStock.producto_id.in_(list(mapa_prod.keys())) if mapa_prod else False,
            MovimientoStock.tipo == TipoMovimiento.MERMA.value,
        )
    ).all()

    mermas_cantidad = 0
    mermas_costo_total = 0
    for m in mermas_all:
        f_cl = _a_fecha_chile(m.creado_en)
        if desde <= f_cl <= hasta:
            mermas_cantidad += 1
            p = mapa_prod.get(m.producto_id)
            if p:
                mermas_costo_total += int(round(abs(Decimal(str(m.cantidad))) * Decimal(p.precio_costo)))

    serie_diaria = [
        SerieDiariaItem(
            fecha=dia,
            etiqueta=dia.strftime("%d/%m"),
            ventas_total=vals["ventas_total"],
            ganancia_bruta=vals["ganancia_bruta"],
            cantidad_ventas=vals["cantidad_ventas"],
        )
        for dia, vals in dias_map.items()
    ]

    metodos_pago = [
        MetodoPagoReporte(
            metodo_pago=metodo,
            total=vals["total"],
            cantidad=vals["cantidad"],
            porcentaje=round((vals["total"] / ventas_total) * 100, 1) if ventas_total > 0 else 0.0,
        )
        for metodo, vals in metodos_map.items()
    ]

    top_productos = []
    for row in prod_agg.values():
        gan = row["ingresos"] - row["costo_total"]
        m_pct = round((gan / row["ingresos"]) * 100, 1) if row["ingresos"] > 0 else 0.0
        top_productos.append(
            ProductoRotacionItem(
                producto_id=row["producto_id"],
                nombre=row["nombre"],
                categoria_nombre=row["categoria_nombre"],
                unidad=row["unidad"],
                unidades_vendidas=float(row["unidades_vendidas"]),
                ingresos=row["ingresos"],
                costo_total=row["costo_total"],
                ganancia=gan,
                margen_pct=m_pct,
                stock_actual=row["stock_actual"],
            )
        )
    top_productos.sort(key=lambda x: (-x.ingresos, -x.unidades_vendidas))

    vendidos_ids = set(prod_agg.keys())
    sin_movimiento = [
        ProductoSinMovimientoItem(
            producto_id=p.id,
            nombre=p.nombre,
            categoria_nombre=p.categoria.nombre if p.categoria else "General",
            unidad=p.unidad,
            stock_actual=float(p.stock_actual),
            precio_venta=p.precio_venta,
        )
        for p in productos_almacen
        if p.activo and p.id not in vendidos_ids and float(p.stock_actual) > 0
    ]
    sin_movimiento.sort(key=lambda x: (-x.stock_actual, x.nombre))

    return ReporteAnaliticoPublico(
        fecha_desde=desde,
        fecha_hasta=hasta,
        ventas_total=ventas_total,
        cantidad_ventas=cantidad_ventas,
        ticket_promedio=ticket_promedio,
        costo_vendido=costo_vendido,
        ganancia_bruta=ganancia_bruta,
        margen_pct=margen_pct,
        mermas_cantidad=mermas_cantidad,
        mermas_costo_total=mermas_costo_total,
        serie_diaria=serie_diaria,
        metodos_pago=metodos_pago,
        top_productos=top_productos,
        sin_movimiento=sin_movimiento[:20],
    )


def generar_csv_reporte(reporte: ReporteAnaliticoPublico) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf, delimiter=";")

    writer.writerow(["REPORTE COMERCIAL STOCKBARRIO"])
    writer.writerow(["Periodo", f"{reporte.fecha_desde.isoformat()} a {reporte.fecha_hasta.isoformat()}"])
    writer.writerow(["Ventas totales ($)", reporte.ventas_total])
    writer.writerow(["Cantidad de ventas", reporte.cantidad_ventas])
    writer.writerow(["Ticket promedio ($)", reporte.ticket_promedio])
    writer.writerow(["Costo vendido ($)", reporte.costo_vendido])
    writer.writerow(["Ganancia bruta ($)", reporte.ganancia_bruta])
    writer.writerow(["Margen bruto (%)", reporte.margen_pct])
    writer.writerow(["Mermas registradas", reporte.mermas_cantidad])
    writer.writerow(["Perdida por mermas ($)", reporte.mermas_costo_total])
    writer.writerow([])

    writer.writerow(["ROTACION DE PRODUCTOS VENDIDOS"])
    writer.writerow(["Producto", "Categoria", "Unidad", "Vendidos", "Ingresos ($)", "Costo ($)", "Ganancia ($)", "Margen (%)", "Stock actual"])
    for p in reporte.top_productos:
        writer.writerow([
            p.nombre,
            p.categoria_nombre,
            p.unidad,
            p.unidades_vendidas,
            p.ingresos,
            p.costo_total,
            p.ganancia,
            p.margen_pct,
            p.stock_actual,
        ])
    writer.writerow([])

    writer.writerow(["VENTAS POR DIA"])
    writer.writerow(["Fecha", "Ventas", "Total ($)", "Ganancia bruta ($)"])
    for d in reporte.serie_diaria:
        writer.writerow([d.fecha.isoformat(), d.cantidad_ventas, d.ventas_total, d.ganancia_bruta])

    return "\ufeff" + buf.getvalue()


def _autoajustar_columnas(ws) -> None:
    from openpyxl.utils import get_column_letter

    for idx, col_cells in enumerate(ws.columns, start=1):
        max_len = 10
        for cell in col_cells:
            val = cell.value
            if val is None:
                continue
            texto = str(val)
            if cell.number_format and "$" in cell.number_format:
                texto = f"${texto}"
            max_len = max(max_len, len(texto))
        ws.column_dimensions[get_column_letter(idx)].width = min(max(max_len + 4, 12), 44)


def generar_xlsx_reporte(reporte: ReporteAnaliticoPublico) -> bytes:
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side

    wb = Workbook()

    fill_title = PatternFill("solid", fgColor="1E3A8A")
    fill_header = PatternFill("solid", fgColor="2563EB")
    fill_section = PatternFill("solid", fgColor="DBEAFE")
    fill_zebra = PatternFill("solid", fgColor="F8FAFC")

    font_title = Font(name="Calibri", size=13, bold=True, color="FFFFFF")
    font_header = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    font_section = Font(name="Calibri", size=11, bold=True, color="1E3A8A")
    font_bold = Font(name="Calibri", size=11, bold=True, color="0F172A")
    font_body = Font(name="Calibri", size=11, color="0F172A")

    thin = Side(style="thin", color="CBD5E1")
    border_cell = Border(left=thin, right=thin, top=thin, bottom=thin)

    fmt_clp = '"$"#,##0'
    fmt_pct = "0.0%"
    fmt_num = "#,##0.###"

    # Hoja 1: Resumen
    ws_res = wb.active
    ws_res.title = "Resumen"
    ws_res.views.sheetView[0].showGridLines = True

    ws_res.merge_cells("A1:D1")
    ws_res["A1"] = "REPORTE COMERCIAL STOCKBARRIO"
    ws_res["A1"].font = font_title
    ws_res["A1"].fill = fill_title
    ws_res["A1"].alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws_res.row_dimensions[1].height = 28

    ws_res["A2"] = "Periodo analizado"
    ws_res["A2"].font = font_bold
    ws_res["B2"] = f"{reporte.fecha_desde.strftime('%d/%m/%Y')} al {reporte.fecha_hasta.strftime('%d/%m/%Y')}"
    ws_res["B2"].font = font_body

    kpis = [
        ("Ventas totales", reporte.ventas_total, fmt_clp),
        ("Cantidad de ventas", reporte.cantidad_ventas, "#,##0"),
        ("Ticket promedio", reporte.ticket_promedio, fmt_clp),
        ("Costo de lo vendido", reporte.costo_vendido, fmt_clp),
        ("Ganancia bruta", reporte.ganancia_bruta, fmt_clp),
        ("Margen bruto", reporte.margen_pct / 100.0, fmt_pct),
        ("Mermas registradas", reporte.mermas_cantidad, "#,##0"),
        ("Perdida por mermas", reporte.mermas_costo_total, fmt_clp),
    ]

    ws_res["A4"] = "Indicador"
    ws_res["B4"] = "Valor"
    for col in ("A4", "B4"):
        ws_res[col].font = font_header
        ws_res[col].fill = fill_header
        ws_res[col].alignment = Alignment(horizontal="left", vertical="center")
        ws_res[col].border = border_cell
    ws_res.row_dimensions[4].height = 22

    for i, (label, valor, num_fmt) in enumerate(kpis, start=5):
        c1 = ws_res.cell(row=i, column=1, value=label)
        c2 = ws_res.cell(row=i, column=2, value=valor)
        c1.font = font_bold if label in ("Ventas totales", "Ganancia bruta") else font_body
        c2.font = font_bold if label in ("Ventas totales", "Ganancia bruta") else font_body
        c2.number_format = num_fmt
        c2.alignment = Alignment(horizontal="right")
        c1.border = border_cell
        c2.border = border_cell
        if i % 2 == 0:
            c1.fill = fill_zebra
            c2.fill = fill_zebra

    # Medios de pago
    row_mp = 15
    ws_res.merge_cells(start_row=row_mp, start_column=1, end_row=row_mp, end_column=4)
    ws_res.cell(row=row_mp, column=1, value="DESGLOSE POR MEDIO DE PAGO").font = font_section
    ws_res.cell(row=row_mp, column=1).fill = fill_section
    ws_res.row_dimensions[row_mp].height = 22

    headers_mp = ["Medio de pago", "Ventas", "Total ($)", "Participacion"]
    for idx, h in enumerate(headers_mp, start=1):
        c = ws_res.cell(row=row_mp + 1, column=idx, value=h)
        c.font = font_header
        c.fill = fill_header
        c.border = border_cell
        c.alignment = Alignment(horizontal="right" if idx > 1 else "left")

    for offset, m in enumerate(reporte.metodos_pago, start=row_mp + 2):
        vals = [m.metodo_pago, m.cantidad, m.total, m.porcentaje / 100.0]
        fmts = [None, "#,##0", fmt_clp, fmt_pct]
        for idx, (v, f) in enumerate(zip(vals, fmts), start=1):
            c = ws_res.cell(row=offset, column=idx, value=v)
            c.font = font_body
            c.border = border_cell
            if f:
                c.number_format = f
                c.alignment = Alignment(horizontal="right")
            if offset % 2 == 0:
                c.fill = fill_zebra

    # Ventas por dia
    row_dia = row_mp + 2 + len(reporte.metodos_pago) + 2
    ws_res.merge_cells(start_row=row_dia, start_column=1, end_row=row_dia, end_column=4)
    ws_res.cell(row=row_dia, column=1, value="VENTAS POR DIA").font = font_section
    ws_res.cell(row=row_dia, column=1).fill = fill_section
    ws_res.row_dimensions[row_dia].height = 22

    headers_dia = ["Fecha", "Ventas", "Total ($)", "Ganancia bruta ($)"]
    for idx, h in enumerate(headers_dia, start=1):
        c = ws_res.cell(row=row_dia + 1, column=idx, value=h)
        c.font = font_header
        c.fill = fill_header
        c.border = border_cell
        c.alignment = Alignment(horizontal="right" if idx > 1 else "left")

    for offset, d in enumerate(reporte.serie_diaria, start=row_dia + 2):
        vals = [d.fecha.strftime("%d/%m/%Y"), d.cantidad_ventas, d.ventas_total, d.ganancia_bruta]
        fmts = [None, "#,##0", fmt_clp, fmt_clp]
        for idx, (v, f) in enumerate(zip(vals, fmts), start=1):
            c = ws_res.cell(row=offset, column=idx, value=v)
            c.font = font_body
            c.border = border_cell
            if f:
                c.number_format = f
                c.alignment = Alignment(horizontal="right")
            if offset % 2 == 0:
                c.fill = fill_zebra

    _autoajustar_columnas(ws_res)

    # Hoja 2: Productos vendidos
    ws_top = wb.create_sheet("Productos vendidos")
    headers_top = [
        "Producto",
        "Categoria",
        "Unidad",
        "Vendidos",
        "Ingresos ($)",
        "Costo ($)",
        "Ganancia ($)",
        "Margen (%)",
        "Stock actual",
    ]
    for idx, h in enumerate(headers_top, start=1):
        c = ws_top.cell(row=1, column=idx, value=h)
        c.font = font_header
        c.fill = fill_header
        c.border = border_cell
        c.alignment = Alignment(horizontal="right" if idx >= 4 else "left")
    ws_top.row_dimensions[1].height = 24
    ws_top.freeze_panes = "A2"

    for r_idx, p in enumerate(reporte.top_productos, start=2):
        vals = [
            p.nombre,
            p.categoria_nombre,
            p.unidad,
            p.unidades_vendidas,
            p.ingresos,
            p.costo_total,
            p.ganancia,
            p.margen_pct / 100.0,
            p.stock_actual,
        ]
        fmts = [None, None, None, fmt_num, fmt_clp, fmt_clp, fmt_clp, fmt_pct, fmt_num]
        for c_idx, (v, f) in enumerate(zip(vals, fmts), start=1):
            c = ws_top.cell(row=r_idx, column=c_idx, value=v)
            c.font = font_body
            c.border = border_cell
            if f:
                c.number_format = f
                c.alignment = Alignment(horizontal="right")
            if r_idx % 2 == 1:
                c.fill = fill_zebra
    _autoajustar_columnas(ws_top)

    # Hoja 3: Sin movimiento
    ws_sin = wb.create_sheet("Sin movimiento")
    headers_sin = ["Producto", "Categoria", "Unidad", "Stock disponible", "Precio normal ($)"]
    for idx, h in enumerate(headers_sin, start=1):
        c = ws_sin.cell(row=1, column=idx, value=h)
        c.font = font_header
        c.fill = fill_header
        c.border = border_cell
        c.alignment = Alignment(horizontal="right" if idx >= 4 else "left")
    ws_sin.row_dimensions[1].height = 24
    ws_sin.freeze_panes = "A2"

    for r_idx, p in enumerate(reporte.sin_movimiento, start=2):
        vals = [p.nombre, p.categoria_nombre, p.unidad, p.stock_actual, p.precio_venta]
        fmts = [None, None, None, fmt_num, fmt_clp]
        for c_idx, (v, f) in enumerate(zip(vals, fmts), start=1):
            c = ws_sin.cell(row=r_idx, column=c_idx, value=v)
            c.font = font_body
            c.border = border_cell
            if f:
                c.number_format = f
                c.alignment = Alignment(horizontal="right")
            if r_idx % 2 == 1:
                c.fill = fill_zebra
    _autoajustar_columnas(ws_sin)

    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()
