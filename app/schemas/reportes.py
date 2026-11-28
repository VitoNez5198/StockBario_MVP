from datetime import date

from pydantic import BaseModel, Field


class SerieDiariaItem(BaseModel):
    fecha: date
    etiqueta: str
    ventas_total: int
    ganancia_bruta: int
    cantidad_ventas: int


class MetodoPagoReporte(BaseModel):
    metodo_pago: str
    total: int
    cantidad: int
    porcentaje: float


class ProductoRotacionItem(BaseModel):
    producto_id: int
    nombre: str
    categoria_nombre: str
    unidad: str
    unidades_vendidas: float
    ingresos: int
    costo_total: int
    ganancia: int
    margen_pct: float
    stock_actual: float


class ProductoSinMovimientoItem(BaseModel):
    producto_id: int
    nombre: str
    categoria_nombre: str
    unidad: str
    stock_actual: float
    precio_venta: int


class ReporteAnaliticoPublico(BaseModel):
    fecha_desde: date
    fecha_hasta: date
    ventas_total: int
    cantidad_ventas: int
    ticket_promedio: int
    costo_vendido: int
    ganancia_bruta: int
    margen_pct: float
    mermas_cantidad: int
    mermas_costo_total: int
    serie_diaria: list[SerieDiariaItem] = Field(default_factory=list)
    metodos_pago: list[MetodoPagoReporte] = Field(default_factory=list)
    top_productos: list[ProductoRotacionItem] = Field(default_factory=list)
    sin_movimiento: list[ProductoSinMovimientoItem] = Field(default_factory=list)
