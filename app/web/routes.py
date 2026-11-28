from datetime import timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Cookie, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import (
    ACCOUNT_COOKIE_NAME,
    SESSION_COOKIE_NAME,
    STORE_COOKIE_NAME,
    read_account_token,
    read_session_token,
    read_store_token,
)
from app.models import Almacen, Cuenta, RolUsuario, Usuario
from app.services.pos_service import obtener_caja_abierta, obtener_venta_con_detalle

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))

router = APIRouter(include_in_schema=False)


def _get_session_user(
    db: Session,
    token: str | None,
) -> tuple[Usuario | None, Almacen | None]:
    if not token:
        return None, None
    payload = read_session_token(token)
    if not payload:
        return None, None
    usuario = db.scalar(
        select(Usuario).where(
            Usuario.id == payload["uid"],
            Usuario.almacen_id == payload["aid"],
            Usuario.activo.is_(True),
        )
    )
    if not usuario:
        return None, None
    almacen = db.get(Almacen, usuario.almacen_id)
    return usuario, almacen


def _get_account_user(db: Session, token: str | None) -> Cuenta | None:
    payload = read_account_token(token)
    if not payload:
        return None
    return db.scalar(
        select(Cuenta).where(Cuenta.id == payload["cid"], Cuenta.activo.is_(True))
    )


def _get_linked_store(db: Session, token: str | None) -> Almacen | None:
    payload = read_store_token(token)
    if not payload:
        return None
    return db.scalar(
        select(Almacen).where(Almacen.id == payload["aid"], Almacen.activo.is_(True))
    )


@router.get("/inicio", response_class=HTMLResponse)
def landing_page(request: Request):
    return templates.TemplateResponse(request, "landing.html", {})


@router.get("/cuenta", response_class=HTMLResponse)
def cuenta_page(
    request: Request,
    db: Session = Depends(get_db),
    sb_cuenta: str | None = Cookie(default=None, alias=ACCOUNT_COOKIE_NAME),
):
    if _get_account_user(db, sb_cuenta):
        return RedirectResponse(url="/locales", status_code=302)
    return templates.TemplateResponse(request, "cuenta_login.html", {})


@router.get("/locales", response_class=HTMLResponse)
def locales_page(
    request: Request,
    db: Session = Depends(get_db),
    sb_cuenta: str | None = Cookie(default=None, alias=ACCOUNT_COOKIE_NAME),
):
    cuenta = _get_account_user(db, sb_cuenta)
    if not cuenta:
        return RedirectResponse(url="/cuenta", status_code=302)
    return templates.TemplateResponse(
        request,
        "locales.html",
        {"cuenta": cuenta},
    )


@router.get("/login", response_class=HTMLResponse)
def login_page(
    request: Request,
    db: Session = Depends(get_db),
    sb_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
    sb_local: str | None = Cookie(default=None, alias=STORE_COOKIE_NAME),
    sb_cuenta: str | None = Cookie(default=None, alias=ACCOUNT_COOKIE_NAME),
):
    usuario, _ = _get_session_user(db, sb_session)
    if usuario:
        return RedirectResponse(url="/", status_code=302)

    almacen = _get_linked_store(db, sb_local)
    if not almacen:
        if _get_account_user(db, sb_cuenta):
            return RedirectResponse(url="/locales", status_code=302)
        return RedirectResponse(url="/cuenta", status_code=302)

    return templates.TemplateResponse(
        request,
        "login.html",
        {"almacen": almacen},
    )


@router.get("/", response_class=HTMLResponse)
def dashboard_page(
    request: Request,
    db: Session = Depends(get_db),
    sb_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
):
    usuario, almacen = _get_session_user(db, sb_session)
    if not usuario:
        return RedirectResponse(url="/login", status_code=302)
    caja_abierta = obtener_caja_abierta(db, usuario.almacen_id)
    return templates.TemplateResponse(
        request,
        "dashboard.html",
        {
            "usuario": usuario,
            "almacen": almacen,
            "active_page": "dashboard",
            "caja_abierta": caja_abierta,
        },
    )


@router.get("/pos", response_class=HTMLResponse)
def pos_page(
    request: Request,
    db: Session = Depends(get_db),
    sb_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
):
    usuario, almacen = _get_session_user(db, sb_session)
    if not usuario:
        return RedirectResponse(url="/login", status_code=302)
    caja_abierta = obtener_caja_abierta(db, usuario.almacen_id)
    return templates.TemplateResponse(
        request,
        "pos.html",
        {
            "usuario": usuario,
            "almacen": almacen,
            "active_page": "pos",
            "caja_abierta": caja_abierta,
        },
    )


def _formatear_fecha_chile(dt) -> str:
    try:
        tz = ZoneInfo("America/Santiago")
    except ZoneInfoNotFoundError:
        tz = timezone(timedelta(hours=-3))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(tz).strftime("%d/%m/%Y %H:%M")


@router.get("/pos/ticket/{venta_id}", response_class=HTMLResponse)
def pos_ticket_page(
    venta_id: int,
    request: Request,
    embed: bool = False,
    db: Session = Depends(get_db),
    sb_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
):
    usuario, almacen = _get_session_user(db, sb_session)
    if not usuario:
        return RedirectResponse(url="/login", status_code=302)
    venta = obtener_venta_con_detalle(db, usuario.almacen_id, venta_id)
    return templates.TemplateResponse(
        request,
        "ticket_80mm.html",
        {
            "usuario": usuario,
            "almacen": almacen,
            "venta": venta,
            "embed": embed,
            "fecha_local": _formatear_fecha_chile(venta.creada_en),
        },
    )


@router.get("/usuarios", response_class=HTMLResponse)
def usuarios_page(
    request: Request,
    db: Session = Depends(get_db),
    sb_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
):
    usuario, almacen = _get_session_user(db, sb_session)
    if not usuario:
        return RedirectResponse(url="/login", status_code=302)
    if usuario.rol != RolUsuario.ADMIN.value:
        return RedirectResponse(url="/", status_code=302)
    caja_abierta = obtener_caja_abierta(db, usuario.almacen_id)
    return templates.TemplateResponse(
        request,
        "usuarios.html",
        {
            "usuario": usuario,
            "almacen": almacen,
            "active_page": "usuarios",
            "caja_abierta": caja_abierta,
        },
    )


@router.get("/inventario", response_class=HTMLResponse)
def inventario_page(
    request: Request,
    db: Session = Depends(get_db),
    sb_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
):
    usuario, almacen = _get_session_user(db, sb_session)
    if not usuario:
        return RedirectResponse(url="/login", status_code=302)
    caja_abierta = obtener_caja_abierta(db, usuario.almacen_id)
    return templates.TemplateResponse(
        request,
        "inventario.html",
        {
            "usuario": usuario,
            "almacen": almacen,
            "active_page": "inventario",
            "caja_abierta": caja_abierta,
            "es_admin": usuario.rol == RolUsuario.ADMIN.value,
        },
    )


@router.get("/fiados", response_class=HTMLResponse)
def fiados_page(
    request: Request,
    db: Session = Depends(get_db),
    sb_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
):
    usuario, almacen = _get_session_user(db, sb_session)
    if not usuario:
        return RedirectResponse(url="/login", status_code=302)
    caja_abierta = obtener_caja_abierta(db, usuario.almacen_id)
    return templates.TemplateResponse(
        request,
        "fiados.html",
        {
            "usuario": usuario,
            "almacen": almacen,
            "active_page": "fiados",
            "caja_abierta": caja_abierta,
            "es_admin": usuario.rol == RolUsuario.ADMIN.value,
        },
    )


@router.get("/compras", response_class=HTMLResponse)
def compras_page(
    request: Request,
    db: Session = Depends(get_db),
    sb_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
):
    usuario, almacen = _get_session_user(db, sb_session)
    if not usuario:
        return RedirectResponse(url="/login", status_code=302)
    caja_abierta = obtener_caja_abierta(db, usuario.almacen_id)
    return templates.TemplateResponse(
        request,
        "compras.html",
        {
            "usuario": usuario,
            "almacen": almacen,
            "active_page": "compras",
            "caja_abierta": caja_abierta,
            "es_admin": usuario.rol == RolUsuario.ADMIN.value,
        },
    )


@router.get("/caja", response_class=HTMLResponse)
def caja_page(
    request: Request,
    db: Session = Depends(get_db),
    sb_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
):
    usuario, almacen = _get_session_user(db, sb_session)
    if not usuario:
        return RedirectResponse(url="/login", status_code=302)
    caja_abierta = obtener_caja_abierta(db, usuario.almacen_id)
    return templates.TemplateResponse(
        request,
        "caja.html",
        {
            "usuario": usuario,
            "almacen": almacen,
            "active_page": "caja",
            "caja_abierta": caja_abierta,
        },
    )


@router.get("/reportes", response_class=HTMLResponse)
def reportes_page(
    request: Request,
    db: Session = Depends(get_db),
    sb_session: str | None = Cookie(default=None, alias=SESSION_COOKIE_NAME),
):
    usuario, almacen = _get_session_user(db, sb_session)
    if not usuario:
        return RedirectResponse(url="/login", status_code=302)
    if usuario.rol != RolUsuario.ADMIN.value:
        return RedirectResponse(url="/", status_code=302)
    caja_abierta = obtener_caja_abierta(db, usuario.almacen_id)
    return templates.TemplateResponse(
        request,
        "reportes.html",
        {
            "usuario": usuario,
            "almacen": almacen,
            "active_page": "reportes",
            "caja_abierta": caja_abierta,
        },
    )
