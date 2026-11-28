from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_user
from app.models import Usuario
from app.schemas.dashboard import ResumenDashboardPublico
from app.services.dashboard_service import obtener_resumen_dashboard

router = APIRouter(prefix="/api/v1/dashboard", tags=["Dashboard"])


@router.get("/resumen", response_model=ResumenDashboardPublico)
def get_resumen_dashboard(
    usuario: Usuario = Depends(require_user),
    db: Session = Depends(get_db),
):
    return obtener_resumen_dashboard(db, usuario.almacen_id)
