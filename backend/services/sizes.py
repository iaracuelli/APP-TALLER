"""Talles: normalizar, deduplicar y ordenar de menor a mayor (RF-58)."""

from backend.services import errors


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
        if isinstance(value, bool):
            return errors.INVALID_SIZE
        if isinstance(value, str):
            try:
                value = int(value.strip())
            except ValueError:
                return errors.INVALID_SIZE
        if not isinstance(value, int) or value <= 0:
            return errors.INVALID_SIZE
        result.add(value)

    return sorted(result)
