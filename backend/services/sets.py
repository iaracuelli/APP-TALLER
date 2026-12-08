"""Reglas de piezas de un conjunto (RF-42, RF-43, RF-48).

Las funciones reciben datos en memoria (diccionarios con `kind` y `archived`):
así se prueban sin base y las rutas solo consultan y guardan.
"""

from backend.services import errors


def can_link(conjunto, pieza):
    """Devuelve `None` si la pieza se puede enlazar o un `Error` en español."""
    if pieza.get("kind") == "conjunto":
        return errors.SET_PIECE_IS_SET
    if pieza.get("archived"):
        return errors.SET_PIECE_ARCHIVED
    return None


def remove_piece_result(piece_ids, removed_id):
    """Indica cuántas piezas quedan y si el conjunto queda vacío (RF-48)."""
    remaining = [piece_id for piece_id in piece_ids if piece_id != removed_id]
    return {"remaining": len(remaining), "empty": len(remaining) == 0}
