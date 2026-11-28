from datetime import datetime

from pydantic import BaseModel, Field


class DesgloseMetodos(BaseModel):
    efectivo: int = 0
    debito: int = 0
    transferencia: int = 0
    fiado: int = 0


class ResumenTurnoCaja(BaseModel):
    id: int
    estado: str
    usuario_apertura_id: int
    usuario_apertura_nombre: str
    usuario_cierre_id: int | None = None
    usuario_cierre_nombre: str | None = None
    abierta_en: datetime
    cerrada_en: datetime | None = None
    fondo_inicial: int
    ventas_completadas: int
    ventas_anuladas: int
    total_ventas: int
    ventas_por_metodo: DesgloseMetodos
    abonos_cantidad: int
    total_abonos: int
    abonos_por_metodo: DesgloseMetodos
    efectivo_esperado: int
    total_ingresos_reales: int
    efectivo_contado: int | None = None
    diferencia: int | None = None


class EstadoCajaActualResponse(BaseModel):
    abierta: bool
    turno: ResumenTurnoCaja | None = None


class AbrirCajaZRequest(BaseModel):
    fondo_inicial: int = Field(default=0, ge=0)


class CerrarCajaZRequest(BaseModel):
    efectivo_contado: int = Field(..., ge=0)
