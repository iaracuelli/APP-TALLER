"""Stock: validar cantidades, totales, estado y pérdidas (RF-2, 3, 21-23, 27-31).

Funciones puras: reciben números, listas y diccionarios en memoria, sin Flask ni
SQLAlchemy. Cada fila es un diccionario con `variant_id` (None = «Sin variante»),
`talle` y `cantidad`.
"""

from backend.services import errors

STATE_LABELS = {
    "sin_stock": "Sin stock",
    "poco_stock": "Poco stock",
    "con_stock": "Con stock",
    "ficha_tecnica": "Ficha técnica",
}


def normalize_quantity(raw):
    """Devuelve la cantidad como entero o un `Error` si no es válida (RF-14 a 19).

    Acepta 0 y cualquier entero sin máximo, también en texto con espacios.
    Rechaza negativos, decimales con coma o punto, texto, vacío y solo espacios.
    """
    if isinstance(raw, bool):
        return errors.STOCK_NOT_A_NUMBER
    if isinstance(raw, float):
        if raw < 0:
            return errors.STOCK_NEGATIVE
        return errors.STOCK_DECIMAL
    if isinstance(raw, int):
        return raw if raw >= 0 else errors.STOCK_NEGATIVE
    if isinstance(raw, str):
        text = raw.strip()
        if not text:
            return errors.STOCK_EMPTY
        try:
            quantity = int(text)
        except ValueError:
            if "." in text or "," in text:
                return errors.STOCK_DECIMAL
            return errors.STOCK_NOT_A_NUMBER
        return quantity if quantity >= 0 else errors.STOCK_NEGATIVE
    return errors.STOCK_NOT_A_NUMBER


def should_create_unvariant_row(has_variants, quantity):
    """La fila «Sin variante» nace solo al guardar > 0 en una prenda sin variantes (RF-2)."""
    return not has_variants and quantity > 0


def total(rows):
    """Suma todas las cantidades, incluida la fila «Sin variante» (RF-21)."""
    return sum(row["cantidad"] for row in rows)


def state(total_quantity):
    """Estado de stock según el total: 0, 1-6 o 7 y más (RF-22)."""
    if total_quantity >= 7:
        return "con_stock"
    if total_quantity >= 1:
        return "poco_stock"
    return "sin_stock"


def summary(total_quantity):
    """Total, estado y etiqueta, para que ficha y listas usen la misma cuenta."""
    current = state(total_quantity)
    return {
        "total": total_quantity,
        "state": current,
        "label": STATE_LABELS[current],
    }


def set_total(piece_totals):
    """Conjuntos completos que se pueden armar: el mínimo de sus piezas (RF-3)."""
    totals = list(piece_totals)
    return min(totals) if totals else None


def loss_for_variant(rows, variant_id):
    """Unidades de una variante, sin contar la fila «Sin variante» (RF-27)."""
    if variant_id is None:
        return 0
    return sum(
        row["cantidad"] for row in rows if row["variant_id"] == variant_id
    )


def loss_for_sizes(rows, sizes):
    """Unidades de esos talles en todas las variantes y en «Sin variante» (RF-28)."""
    wanted = set(sizes)
    return sum(row["cantidad"] for row in rows if row["talle"] in wanted)


def loss_for_garments(rows_by_garment, archived_ids=()):
    """Unidades de las prendas dadas, archivadas incluidas (RF-30).

    `rows_by_garment` asocia el id de cada prenda con sus filas de stock; los
    conjuntos no tienen filas propias, así que no suman.
    """
    garment_ids = set(rows_by_garment) | set(archived_ids)
    return sum(total(rows_by_garment.get(garment_id, [])) for garment_id in garment_ids)


def removed_sizes(old_sizes, new_sizes):
    """Talles que el `PATCH` quita de la ficha, para pedir una sola confirmación."""
    current = set(new_sizes)
    return [size for size in old_sizes if size not in current]


def move_to_third_party_error(kind, total_quantity):
    """Rechaza mover a terceros una prenda con stock mayor que 0 (RF-31)."""
    if kind == "prenda" and total_quantity > 0:
        return errors.STOCK_TO_THIRD_PARTY
    return None
