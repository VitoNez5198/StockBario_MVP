from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_user
from app.models import Usuario
from app.schemas.caja import (
    AbrirCajaZRequest,
    CerrarCajaZRequest,
    EstadoCajaActualResponse,
    ResumenTurnoCaja,
)
from app.services.caja_service import (
    abrir_turno_caja,
    cerrar_turno_caja,
    listar_historial_cajas,
    obtener_estado_caja_actual,
)

router = APIRouter(prefix="/api/v1/caja", tags=["Caja Z"])


@router.get("/actual", response_model=EstadoCajaActualResponse)
def get_caja_actual(
    usuario: Usuario = Depends(require_user),
    db: Session = Depends(get_db),
):
    return obtener_estado_caja_actual(db, usuario.almacen_id)


@router.post(
    "/abrir",
    response_model=ResumenTurnoCaja,
    status_code=status.HTTP_201_CREATED,
)
def post_abrir_caja(
    data: AbrirCajaZRequest,
    usuario: Usuario = Depends(require_user),
    db: Session = Depends(get_db),
):
    return abrir_turno_caja(db, usuario, data.fondo_inicial)


@router.post("/cerrar", response_model=ResumenTurnoCaja)
def post_cerrar_caja(
    data: CerrarCajaZRequest,
    usuario: Usuario = Depends(require_user),
    db: Session = Depends(get_db),
):
    return cerrar_turno_caja(db, usuario, data.efectivo_contado)


@router.get("/historial", response_model=list[ResumenTurnoCaja])
def get_historial_cajas(
    limit: int = Query(default=30, ge=1, le=100),
    usuario: Usuario = Depends(require_user),
    db: Session = Depends(get_db),
):
    return listar_historial_cajas(db, usuario.almacen_id, limit=limit)
