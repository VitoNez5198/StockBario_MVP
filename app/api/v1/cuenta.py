from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.rate_limit import check_rate_limit
from app.core.security import (
    ACCOUNT_COOKIE_NAME,
    PERSISTENT_COOKIE_MAX_AGE,
    SESSION_COOKIE_NAME,
    STORE_COOKIE_NAME,
    create_account_token,
    create_store_token,
    hash_password,
    hash_pin,
    read_account_token,
    verify_password,
)
from app.models import Almacen, Cuenta, RolUsuario, Usuario
from app.schemas.cuenta import (
    CrearLocalRequest,
    CuentaPublica,
    LocalPublico,
    LoginCuentaRequest,
    RegistroCuentaRequest,
)

router = APIRouter(prefix="/api/v1/cuenta", tags=["Cuenta y Locales"])


def _require_cuenta(
    db: Session = Depends(get_db),
    sb_cuenta: str | None = Cookie(default=None, alias=ACCOUNT_COOKIE_NAME),
) -> Cuenta:
    payload = read_account_token(sb_cuenta)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Debes iniciar sesion en tu cuenta",
        )
    cuenta = db.scalar(
        select(Cuenta).where(Cuenta.id == payload["cid"], Cuenta.activo.is_(True))
    )
    if not cuenta:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Cuenta no valida o desactivada",
        )
    return cuenta


def _set_account_cookie(response: Response, cuenta_id: int) -> None:
    settings = get_settings()
    response.set_cookie(
        key=ACCOUNT_COOKIE_NAME,
        value=create_account_token(cuenta_id),
        httponly=True,
        samesite="lax",
        secure=not settings.debug,
        max_age=PERSISTENT_COOKIE_MAX_AGE,
    )


def _set_store_cookie(response: Response, almacen_id: int) -> None:
    settings = get_settings()
    response.set_cookie(
        key=STORE_COOKIE_NAME,
        value=create_store_token(almacen_id),
        httponly=True,
        samesite="lax",
        secure=not settings.debug,
        max_age=PERSISTENT_COOKIE_MAX_AGE,
    )


@router.post("/registro", response_model=CuentaPublica, status_code=status.HTTP_201_CREATED)
def registrar_cuenta(
    data: RegistroCuentaRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    settings = get_settings()
    check_rate_limit(
        request,
        bucket="cuenta_registro",
        max_requests=settings.rate_limit_registro_max,
        window_seconds=settings.rate_limit_registro_window_seconds,
        detail="Demasiados intentos de registro. Intenta nuevamente en unos minutos.",
    )
    total_cuentas = db.scalar(select(func.count(Cuenta.id))) or 0
    if settings.max_cuentas_totales > 0 and total_cuentas >= settings.max_cuentas_totales:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Se alcanzo el limite maximo de cuentas permitidas en este entorno.",
        )
    existente = db.scalar(select(Cuenta).where(Cuenta.email == data.email))
    if existente:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Ya existe una cuenta registrada con ese correo",
        )
    cuenta = Cuenta(
        nombre=data.nombre,
        email=data.email,
        password_hash=hash_password(data.password),
        activo=True,
    )
    db.add(cuenta)
    db.commit()
    db.refresh(cuenta)
    _set_account_cookie(response, cuenta.id)
    response.delete_cookie(key=STORE_COOKIE_NAME)
    response.delete_cookie(key=SESSION_COOKIE_NAME)
    return CuentaPublica.model_validate(cuenta)


@router.post("/login", response_model=CuentaPublica)
def login_cuenta(
    data: LoginCuentaRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
):
    settings = get_settings()
    check_rate_limit(
        request,
        bucket="cuenta_login",
        max_requests=settings.rate_limit_login_max,
        window_seconds=settings.rate_limit_login_window_seconds,
        detail="Demasiados intentos de inicio de sesion. Espera unos minutos.",
    )
    cuenta = db.scalar(
        select(Cuenta).where(Cuenta.email == data.email, Cuenta.activo.is_(True))
    )
    if not cuenta or not verify_password(data.password, cuenta.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Correo o contrasena incorrectos",
        )
    _set_account_cookie(response, cuenta.id)
    return CuentaPublica.model_validate(cuenta)


@router.post("/logout")
def logout_cuenta(response: Response):
    response.delete_cookie(key=ACCOUNT_COOKIE_NAME)
    response.delete_cookie(key=STORE_COOKIE_NAME)
    response.delete_cookie(key=SESSION_COOKIE_NAME)
    return {"mensaje": "Sesion de cuenta cerrada"}


@router.get("/me", response_model=CuentaPublica)
def cuenta_actual(cuenta: Cuenta = Depends(_require_cuenta)):
    return CuentaPublica.model_validate(cuenta)


@router.get("/locales", response_model=list[LocalPublico])
def listar_locales(
    cuenta: Cuenta = Depends(_require_cuenta),
    db: Session = Depends(get_db),
):
    locales = db.scalars(
        select(Almacen)
        .where(Almacen.cuenta_id == cuenta.id, Almacen.activo.is_(True))
        .order_by(Almacen.id.asc())
    ).all()

    resultado = []
    for loc in locales:
        cant = db.scalar(
            select(func.count(Usuario.id)).where(
                Usuario.almacen_id == loc.id,
                Usuario.activo.is_(True),
            )
        )
        resultado.append(
            LocalPublico(
                id=loc.id,
                nombre=loc.nombre,
                direccion=loc.direccion,
                telefono=loc.telefono,
                activo=loc.activo,
                cantidad_usuarios=int(cant or 0),
            )
        )
    return resultado


@router.post("/locales", response_model=LocalPublico, status_code=status.HTTP_201_CREATED)
def crear_local(
    data: CrearLocalRequest,
    cuenta: Cuenta = Depends(_require_cuenta),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    locales_actuales = (
        db.scalar(
            select(func.count(Almacen.id)).where(
                Almacen.cuenta_id == cuenta.id,
                Almacen.activo.is_(True),
            )
        )
        or 0
    )
    if settings.max_locales_por_cuenta > 0 and locales_actuales >= settings.max_locales_por_cuenta:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Alcanzaste el limite de {settings.max_locales_por_cuenta} locales por cuenta.",
        )

    local = Almacen(
        cuenta_id=cuenta.id,
        nombre=data.nombre,
        direccion=data.direccion.strip() if data.direccion else None,
        telefono=data.telefono.strip() if data.telefono else None,
        activo=True,
    )
    db.add(local)
    db.flush()

    admin_local = Usuario(
        almacen_id=local.id,
        nombre=data.admin_nombre,
        username="admin",
        pin_hash=hash_pin(data.admin_pin),
        rol=RolUsuario.ADMIN.value,
        activo=True,
    )
    db.add(admin_local)
    db.commit()
    db.refresh(local)

    return LocalPublico(
        id=local.id,
        nombre=local.nombre,
        direccion=local.direccion,
        telefono=local.telefono,
        activo=local.activo,
        cantidad_usuarios=1,
    )


@router.post("/locales/{almacen_id}/seleccionar")
def seleccionar_local(
    almacen_id: int,
    response: Response,
    cuenta: Cuenta = Depends(_require_cuenta),
    db: Session = Depends(get_db),
):
    local = db.scalar(
        select(Almacen).where(
            Almacen.id == almacen_id,
            Almacen.cuenta_id == cuenta.id,
            Almacen.activo.is_(True),
        )
    )
    if not local:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Local no encontrado en tu cuenta",
        )
    _set_store_cookie(response, local.id)
    response.delete_cookie(key=SESSION_COOKIE_NAME)
    return {"almacen_id": local.id, "nombre": local.nombre}
