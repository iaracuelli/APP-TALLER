"""Limpieza, validación y clave de comparación de nombres (RF-54 a RF-57)."""

from backend.services import errors

MAX_NAME_LENGTH = 80


def clean(raw) -> str:
    """Recorta los espacios de los extremos; un valor que no es texto queda vacío."""
    if not isinstance(raw, str):
        return ""
    return raw.strip()


def name_key(name: str) -> str:
    """Clave para comparar nombres: minúsculas y tildes significativas."""
    return name.lower()


def validate(
    raw,
    *,
    existing_keys=(),
    allow_self_key=None,
    duplicate_error=None,
):
    """Devuelve `(nombre, clave)` o un `Error` en español.

    `allow_self_key` deja renombrar un registro con la misma clave que ya tenía.
    `duplicate_error` permite el mensaje propio de cada entidad (marca, carpeta...).
    """
    name = clean(raw)
    if not name:
        return errors.NAME_REQUIRED
    if len(name) > MAX_NAME_LENGTH:
        return errors.NAME_TOO_LONG

    key = name_key(name)
    if key != allow_self_key and key in existing_keys:
        return duplicate_error or errors.DUPLICATE_NAME
    return name, key
