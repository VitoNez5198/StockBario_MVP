from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import (
    AbonoFiado,
    EstadoCaja,
    EstadoVenta,
    MetodoPago,
    SesionCaja,
    Usuario,
    Venta,
)
from app.schemas.caja import (
    DesgloseMetodos,
    EstadoCajaActualResponse,
    ResumenTurnoCaja,
)
from app.services.pos_service import abrir_caja, obtener_caja_abierta


def _nombre_usuario(db: Session, cache: dict[int, str], usuario_id: int | None) -> str | None:
    if usuario_id is None:
        return None
    if usuario_id not in cache:
        u = db.get(Usuario, usuario_id)
        cache[usuario_id] = u.nombre if u else f"Usuario #{usuario_id}"
    return cache[usuario_id]


def _construir_resumen_turno(
    db: Session,
    sesion: SesionCaja,
    cache_usuarios: dict[int, str] | None = None,
) -> ResumenTurnoCaja:
    cache = cache_usuarios if cache_usuarios is not None else {}

    ventas = db.scalars(
        select(Venta).where(Venta.sesion_caja_id == sesion.id)
    ).all()
    abonos = db.scalars(
        select(AbonoFiado).where(AbonoFiado.sesion_caja_id == sesion.id)
    ).all()

    v_comp = 0
    v_anul = 0
    v_metodos = {"EFECTIVO": 0, "DEBITO": 0, "TRANSFERENCIA": 0, "FIADO": 0}
    for v in ventas:
        if v.estado == EstadoVenta.COMPLETADA.value:
            v_comp += 1
            if v.metodo_pago in v_metodos:
                v_metodos[v.metodo_pago] += v.total
        elif v.estado == EstadoVenta.ANULADA.value:
            v_anul += 1

    a_metodos = {"EFECTIVO": 0, "DEBITO": 0, "TRANSFERENCIA": 0}
    for a in abonos:
        if a.metodo_pago in a_metodos:
            a_metodos[a.metodo_pago] += a.monto

    total_ventas = sum(v_metodos.values())
    total_abonos = sum(a_metodos.values())
    efectivo_esperado = sesion.fondo_inicial + v_metodos["EFECTIVO"] + a_metodos["EFECTIVO"]
    total_ingresos_reales = (
        v_metodos["EFECTIVO"]
        + v_metodos["DEBITO"]
        + v_metodos["TRANSFERENCIA"]
        + total_abonos
    )

    return ResumenTurnoCaja(
        id=sesion.id,
        estado=sesion.estado,
        usuario_apertura_id=sesion.usuario_apertura_id,
        usuario_apertura_nombre=_nombre_usuario(db, cache, sesion.usuario_apertura_id) or "",
        usuario_cierre_id=sesion.usuario_cierre_id,
        usuario_cierre_nombre=_nombre_usuario(db, cache, sesion.usuario_cierre_id),
        abierta_en=sesion.abierta_en,
        cerrada_en=sesion.cerrada_en,
        fondo_inicial=sesion.fondo_inicial,
        ventas_completadas=v_comp,
        ventas_anuladas=v_anul,
        total_ventas=total_ventas,
        ventas_por_metodo=DesgloseMetodos(
            efectivo=v_metodos[MetodoPago.EFECTIVO.value],
            debito=v_metodos[MetodoPago.DEBITO.value],
            transferencia=v_metodos[MetodoPago.TRANSFERENCIA.value],
            fiado=v_metodos[MetodoPago.FIADO.value],
        ),
        abonos_cantidad=len(abonos),
        total_abonos=total_abonos,
        abonos_por_metodo=DesgloseMetodos(
            efectivo=a_metodos["EFECTIVO"],
            debito=a_metodos["DEBITO"],
            transferencia=a_metodos["TRANSFERENCIA"],
            fiado=0,
        ),
        efectivo_esperado=efectivo_esperado,
        total_ingresos_reales=total_ingresos_reales,
        efectivo_contado=sesion.efectivo_contado,
        diferencia=sesion.diferencia,
    )


def obtener_estado_caja_actual(db: Session, almacen_id: int) -> EstadoCajaActualResponse:
    sesion = obtener_caja_abierta(db, almacen_id)
    if sesion is None:
        return EstadoCajaActualResponse(abierta=False, turno=None)
    return EstadoCajaActualResponse(abierta=True, turno=_construir_resumen_turno(db, sesion))


def abrir_turno_caja(db: Session, usuario: Usuario, fondo_inicial: int) -> ResumenTurnoCaja:
    sesion = abrir_caja(db, usuario, fondo_inicial)
    return _construir_resumen_turno(db, sesion)


def cerrar_turno_caja(
    db: Session,
    usuario: Usuario,
    efectivo_contado: int,
) -> ResumenTurnoCaja:
    sesion = obtener_caja_abierta(db, usuario.almacen_id)
    if sesion is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No hay una caja abierta para cerrar",
        )

    resumen_previo = _construir_resumen_turno(db, sesion)
    sesion.efectivo_contado = efectivo_contado
    sesion.diferencia = efectivo_contado - resumen_previo.efectivo_esperado
    sesion.usuario_cierre_id = usuario.id
    sesion.cerrada_en = datetime.now(timezone.utc)
    sesion.estado = EstadoCaja.CERRADA.value

    db.commit()
    db.refresh(sesion)
    return _construir_resumen_turno(db, sesion)


def listar_historial_cajas(
    db: Session,
    almacen_id: int,
    limit: int = 30,
) -> list[ResumenTurnoCaja]:
    sesiones = db.scalars(
        select(SesionCaja)
        .where(
            SesionCaja.almacen_id == almacen_id,
            SesionCaja.estado == EstadoCaja.CERRADA.value,
        )
        .order_by(SesionCaja.id.desc())
        .limit(limit)
    ).all()

    cache_usuarios: dict[int, str] = {}
    return [_construir_resumen_turno(db, s, cache_usuarios) for s in sesiones]
