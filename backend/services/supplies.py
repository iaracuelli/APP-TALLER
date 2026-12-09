"""Reglas de insumos: limpieza, validación, orden y conteos (RF-1 a RF-14, RF-43)."""

from backend.services import errors

MAX_NAME_LENGTH = 80
MAX_QUANTITY_LENGTH = 40


def clean(raw) -> str:
    """Recorta los espacios de los extremos; un valor que no es texto queda vacío."""
    if not isinstance(raw, str):
        return ""
    return raw.strip()


def normalize(raw_name, raw_quantity):
    """Devuelve `(nombre, cantidad)` recortados o un `Error` en español.

    No controla repetidos: dos insumos pueden llamarse igual (RF-9).
    """
    name = clean(raw_name)
    if not name:
        return errors.SUPPLY_NAME_REQUIRED
    if len(name) > MAX_NAME_LENGTH:
        return errors.SUPPLY_NAME_TOO_LONG

    quantity = clean(raw_quantity)
    if not quantity:
        return errors.SUPPLY_QUANTITY_REQUIRED
    if len(quantity) > MAX_QUANTITY_LENGTH:
        return errors.SUPPLY_QUANTITY_TOO_LONG

    return name, quantity


def _value(row, field, default=None):
    if isinstance(row, dict):
        return row.get(field, default)
    return getattr(row, field, default)


def sort_supplies(rows) -> list:
    """Pendientes primero y, dentro de cada grupo, por orden de alta (RF-43)."""
    return sorted(
        rows,
        key=lambda row: (
            bool(_value(row, "bought", False)),
            _value(row, "position", 0),
            _value(row, "id", 0),
        ),
    )


def bought_count(rows) -> int:
    """Cuántos insumos están comprados (RF-13, RF-14)."""
    return sum(1 for row in rows if _value(row, "bought", False))


def pending_count(rows) -> int:
    """Cuántos insumos faltan comprar (RF-14)."""
    return len(rows) - bought_count(rows)


def next_position(rows) -> int:
    """Posición de alta para el próximo insumo: al final de la lista."""
    return max((_value(row, "position", 0) for row in rows), default=0) + 1
