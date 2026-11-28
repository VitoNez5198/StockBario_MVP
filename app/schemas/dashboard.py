from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class VentaRecienteDashboard(BaseModel):
    id: int
    folio: str
    metodo_pago: str
    total: int
    usuario_nombre: str
    creada_en: datetime


class AlertaProductoDashboard(BaseModel):
    producto_id: int
    nombre: str
    tipo: Literal["VENCIDO", "POR_VENCER", "STOCK_BAJO"]
    detalle: str
    enlace: str


class ResumenDashboardPublico(BaseModel):
    ventas_hoy_total: int
    ventas_hoy_cantidad: int
    caja_abierta: bool
    caja_id: int | None = None
    efectivo_esperado: int
    fiados_total: int
    fiados_cuentas: int
    por_vencer: int
    vencidos: int
    stock_bajo: int
    en_oferta: int
    ultimas_ventas: list[VentaRecienteDashboard] = Field(default_factory=list)
    alertas: list[AlertaProductoDashboard] = Field(default_factory=list)
