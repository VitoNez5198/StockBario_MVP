from datetime import date

from fastapi import APIRouter, Depends, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_admin
from app.models import Usuario
from app.schemas.reportes import ReporteAnaliticoPublico
from app.services.reportes_service import (
    generar_csv_reporte,
    generar_xlsx_reporte,
    obtener_reporte_analitico,
)

router = APIRouter(prefix="/api/v1/reportes", tags=["Reportes"])


@router.get("/resumen", response_model=ReporteAnaliticoPublico)
def get_reporte_resumen(
    desde: date | None = None,
    hasta: date | None = None,
    usuario: Usuario = Depends(require_admin),
    db: Session = Depends(get_db),
):
    return obtener_reporte_analitico(db, usuario.almacen_id, desde, hasta)


@router.get("/exportar.csv")
def exportar_reporte_csv(
    desde: date | None = None,
    hasta: date | None = None,
    usuario: Usuario = Depends(require_admin),
    db: Session = Depends(get_db),
):
    reporte = obtener_reporte_analitico(db, usuario.almacen_id, desde, hasta)
    contenido = generar_csv_reporte(reporte)
    nombre_archivo = (
        f"reporte_stockbarrio_{reporte.fecha_desde.isoformat()}_{reporte.fecha_hasta.isoformat()}.csv"
    )
    return Response(
        content=contenido.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{nombre_archivo}"'},
    )


@router.get("/exportar.xlsx")
def exportar_reporte_xlsx(
    desde: date | None = None,
    hasta: date | None = None,
    usuario: Usuario = Depends(require_admin),
    db: Session = Depends(get_db),
):
    reporte = obtener_reporte_analitico(db, usuario.almacen_id, desde, hasta)
    contenido = generar_xlsx_reporte(reporte)
    nombre_archivo = (
        f"reporte_stockbarrio_{reporte.fecha_desde.isoformat()}_{reporte.fecha_hasta.isoformat()}.xlsx"
    )
    return Response(
        content=contenido,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{nombre_archivo}"'},
    )
