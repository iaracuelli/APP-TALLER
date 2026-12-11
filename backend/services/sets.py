"""Reglas de piezas de un conjunto (RF-39 a RF-43, RF-48, RF-68, RF-69).

Las funciones reciben datos en memoria (diccionarios con `kind`, `archived` y
`brand_type`): así se prueban sin base y las rutas solo consultan y guardan.
"""

from backend.services import errors


def piece_type_error(conjunto_type, pieza_type):
    """Rechaza una pieza de marca de otro tipo que la del conjunto (RF-40)."""
    if conjunto_type is None or pieza_type is None:
        return None
    if conjunto_type != pieza_type:
        return errors.SET_PIECE_OTHER_TYPE
    return None


def create_error(brand_type, piece_types):
    """Valida el alta por tipo de marca y el mínimo de una pieza propia (RF-39)."""
    for piece_type in piece_types:
        if piece_type != brand_type:
            return errors.SET_PIECE_OTHER_TYPE
    if brand_type == "propia" and not any(
        piece_type == "propia" for piece_type in piece_types
    ):
        return errors.SET_PIECE_REQUIRED
    return None


def is_mixed(piece_types):
    """Un conjunto es mixto mientras tenga piezas de los dos tipos (RF-68)."""
    types = set(piece_types)
    return "propia" in types and "terceros" in types


def move_error(kind, piece_count, is_piece, source_type, target_type):
    """Rechaza los movimientos entre tipos que crearían una mezcla (RF-34)."""
    if source_type == target_type:
        return None
    if kind == "conjunto" and piece_count > 0:
        return errors.SET_MOVE_PIECES
    if kind == "prenda" and is_piece:
        return errors.GARMENT_MOVE_PIECE
    return None


def can_link(conjunto, pieza):
    """Devuelve `None` si la pieza se puede enlazar o un `Error` en español."""
    if pieza.get("kind") == "conjunto":
        return errors.SET_PIECE_IS_SET
    if pieza.get("archived"):
        return errors.SET_PIECE_ARCHIVED
    return piece_type_error(conjunto.get("brand_type"), pieza.get("brand_type"))


def remove_piece_result(piece_ids, removed_id):
    """Indica cuántas piezas quedan y si el conjunto queda vacío (RF-48)."""
    remaining = [piece_id for piece_id in piece_ids if piece_id != removed_id]
    return {"remaining": len(remaining), "empty": len(remaining) == 0}
