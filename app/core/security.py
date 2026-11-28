import bcrypt
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer

from app.core.config import get_settings

SESSION_COOKIE_NAME = "sb_session"
ACCOUNT_COOKIE_NAME = "sb_cuenta"
STORE_COOKIE_NAME = "sb_local"
PERSISTENT_COOKIE_MAX_AGE = 180 * 24 * 3600


def hash_password(password: str) -> str:
    limpio = password.strip()
    if len(limpio) < 6:
        raise ValueError("La contrasena debe tener al menos 6 caracteres")
    hashed = bcrypt.hashpw(limpio.encode("utf-8"), bcrypt.gensalt())
    return hashed.decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    if not password or not password_hash:
        return False
    return bcrypt.checkpw(password.strip().encode("utf-8"), password_hash.encode("utf-8"))


def hash_pin(pin: str) -> str:
    pin_limpio = pin.strip()
    if not (pin_limpio.isdigit() and len(pin_limpio) == 4):
        raise ValueError("El PIN debe tener exactamente 4 digitos")
    hashed = bcrypt.hashpw(pin_limpio.encode("utf-8"), bcrypt.gensalt())
    return hashed.decode("utf-8")


def verify_pin(pin: str, pin_hash: str) -> bool:
    if not pin or not pin_hash:
        return False
    return bcrypt.checkpw(pin.strip().encode("utf-8"), pin_hash.encode("utf-8"))


def _get_serializer() -> URLSafeTimedSerializer:
    settings = get_settings()
    return URLSafeTimedSerializer(settings.secret_key, salt="stockbarrio-session")


def create_session_token(usuario_id: int, almacen_id: int, rol: str) -> str:
    return _get_serializer().dumps(
        {"uid": usuario_id, "aid": almacen_id, "rol": rol}
    )


def read_session_token(token: str) -> dict | None:
    if not token:
        return None
    settings = get_settings()
    max_age = settings.session_expire_hours * 3600
    try:
        data = _get_serializer().loads(token, max_age=max_age)
        if isinstance(data, dict) and "uid" in data and "aid" in data:
            return data
        return None
    except (BadSignature, SignatureExpired):
        return None


def _get_account_serializer() -> URLSafeTimedSerializer:
    settings = get_settings()
    return URLSafeTimedSerializer(settings.secret_key, salt="stockbarrio-account")


def create_account_token(cuenta_id: int) -> str:
    return _get_account_serializer().dumps({"cid": cuenta_id})


def read_account_token(token: str | None) -> dict | None:
    if not token:
        return None
    try:
        data = _get_account_serializer().loads(token, max_age=PERSISTENT_COOKIE_MAX_AGE)
        if isinstance(data, dict) and "cid" in data:
            return data
        return None
    except (BadSignature, SignatureExpired):
        return None


def _get_store_serializer() -> URLSafeTimedSerializer:
    settings = get_settings()
    return URLSafeTimedSerializer(settings.secret_key, salt="stockbarrio-store")


def create_store_token(almacen_id: int) -> str:
    return _get_store_serializer().dumps({"aid": almacen_id})


def read_store_token(token: str | None) -> dict | None:
    if not token:
        return None
    try:
        data = _get_store_serializer().loads(token, max_age=PERSISTENT_COOKIE_MAX_AGE)
        if isinstance(data, dict) and "aid" in data:
            return data
        return None
    except (BadSignature, SignatureExpired):
        return None
