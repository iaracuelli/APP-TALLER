import os
import time
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent
FRONTEND_DIR = PROJECT_ROOT / "frontend"

PASSWORD_ENV = "TALLER_PASSWORD"
PRODUCTION_ENV = "TALLER_PRODUCTION"
IP_HEADER_ENV = "TALLER_IP_HEADER"
PRODUCTION_VALUES = {
    "1",
    "true",
    "si",
    "sí",
    "yes",
    "produccion",
    "production",
}


class Config:
    """Configuración base; los tests reemplazan las rutas por unas temporales."""

    SQLALCHEMY_DATABASE_URI = f"sqlite:///{(BACKEND_DIR / 'taller.db').as_posix()}"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = str(PROJECT_ROOT / "uploads")
    AUTH_CLOCK = time.time


def _production_enabled(value):
    if value is None:
        return False
    return str(value).strip().lower() in PRODUCTION_VALUES


def _ip_header(value):
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def auth_settings(environ=None, overrides=None):
    """Resuelve la configuración de acceso al arrancar (RF-1, 2, 3, 29, 30).

    Los valores explícitos de `overrides` pisan el entorno. La contraseña se
    toma tal cual, sin recortar espacios.
    """
    environ = os.environ if environ is None else environ
    overrides = overrides or {}

    if "AUTH_PASSWORD" in overrides:
        password = overrides["AUTH_PASSWORD"]
    else:
        password = environ.get(PASSWORD_ENV)

    if "AUTH_PRODUCTION" in overrides:
        production = _production_enabled(overrides["AUTH_PRODUCTION"])
    else:
        production = _production_enabled(environ.get(PRODUCTION_ENV))

    if "AUTH_IP_HEADER" in overrides:
        ip_header = _ip_header(overrides["AUTH_IP_HEADER"])
    else:
        ip_header = _ip_header(environ.get(IP_HEADER_ENV))

    return {
        "password": password,
        "production": production,
        "ip_header": ip_header,
    }
