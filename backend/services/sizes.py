"""Talles: normalizar, deduplicar y ordenar de menor a mayor (RF-58, 64, 65)."""

from backend.services import errors

SIZE_MODES = ("numeric", "unique")


def normalize_one(raw):
    """Un solo talle numérico: entero positivo o un `Error` (RF-64).

    Acepta un entero (o su forma en texto, con espacios) y rechaza 0, negativos,
    decimales, texto, vacío y booleanos.
    """
    if isinstance(raw, bool):
        return errors.INVALID_SIZE
    if isinstance(raw, int):
        return raw if raw > 0 else errors.INVALID_SIZE
    if isinstance(raw, str):
        text = raw.strip()
        if not text or not text.isdigit():
            return errors.INVALID_SIZE
        value = int(text)
        return value if value > 0 else errors.INVALID_SIZE
    return errors.INVALID_SIZE


def normalize(values):
    """Devuelve la lista de talles ordenada o un `Error` si alguno no es válido.

    Acepta números enteros positivos (o su forma en texto) y una lista vacía.
    El cero, los negativos y los valores no enteros se rechazan.
    """
    if values is None:
        return []
    if not isinstance(values, (list, tuple)):
        return errors.INVALID_SIZE

    result = set()
    for value in values:
        size = normalize_one(value)
        if isinstance(size, errors.Error):
            return size
        result.add(size)

    return sorted(result)


def normalize_mode(raw):
    """Modo de talles: `numeric` por defecto, `unique` o un `Error` (RF-65)."""
    if raw is None:
        return "numeric"
    if isinstance(raw, str) and raw in SIZE_MODES:
        return raw
    return errors.SIZE_MODE_INVALID
