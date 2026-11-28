from pydantic import BaseModel, ConfigDict, Field, field_validator


class RegistroCuentaRequest(BaseModel):
    nombre: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=160)
    password: str = Field(..., min_length=6, max_length=100)

    @field_validator("nombre")
    @classmethod
    def limpiar_nombre(cls, valor: str) -> str:
        limpio = valor.strip()
        if len(limpio) < 2:
            raise ValueError("El nombre debe tener al menos 2 caracteres")
        return limpio

    @field_validator("email")
    @classmethod
    def validar_email(cls, valor: str) -> str:
        limpio = valor.strip().lower()
        if "@" not in limpio or "." not in limpio.split("@")[-1]:
            raise ValueError("Ingresa un correo electronico valido")
        return limpio


class LoginCuentaRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=160)
    password: str = Field(..., min_length=1, max_length=100)

    @field_validator("email")
    @classmethod
    def limpiar_email(cls, valor: str) -> str:
        return valor.strip().lower()


class CuentaPublica(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    email: str


class LocalPublico(BaseModel):
    id: int
    nombre: str
    direccion: str | None = None
    telefono: str | None = None
    activo: bool
    cantidad_usuarios: int = 0


class CrearLocalRequest(BaseModel):
    nombre: str = Field(..., min_length=2, max_length=120)
    direccion: str | None = Field(default=None, max_length=200)
    telefono: str | None = Field(default=None, max_length=30)
    admin_nombre: str = Field(default="Administrador", min_length=2, max_length=100)
    admin_pin: str = Field(default="1234", pattern=r"^\d{4}$")

    @field_validator("nombre", "admin_nombre")
    @classmethod
    def limpiar_textos(cls, valor: str) -> str:
        limpio = valor.strip()
        if len(limpio) < 2:
            raise ValueError("Debe tener al menos 2 caracteres")
        return limpio
