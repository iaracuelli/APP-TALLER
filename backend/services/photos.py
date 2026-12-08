"""Reglas del cupo de fotos de prenda y variante (RF-18, RF-19, RF-24, RF-25)."""

MAX_PHOTOS = 5
OWNERS = {"garment", "variant"}
ACTIONS = {"add", "delete", "replace"}


def garment_photo_count(photos):
    """Fotos que ocupan cupo: solo las de la prenda, no las de sus variantes."""
    return sum(
        1
        for photo in photos
        if photo.get("variant_id") is None and photo.get("garment_id") is not None
    )


def can_add(owner, photos):
    """Indica si el dueño admite otra foto; las variantes no consumen cupo."""
    if owner not in OWNERS:
        raise ValueError(f"dueño de foto desconocido: {owner}")
    if owner == "variant":
        return True
    return garment_photo_count(photos) < MAX_PHOTOS


def quota_after(action, owner, photos):
    """Cupo de la prenda después de agregar, eliminar o reemplazar una foto."""
    if owner not in OWNERS:
        raise ValueError(f"dueño de foto desconocido: {owner}")
    if action not in ACTIONS:
        raise ValueError(f"acción de foto desconocida: {action}")

    count = garment_photo_count(photos)
    if owner == "variant":
        return count
    if action == "add":
        return count + 1
    if action == "delete":
        return max(count - 1, 0)
    return count


def next_position(photos):
    """Posición para la próxima foto, al final de la galería."""
    return max((photo.get("position", 0) for photo in photos), default=0) + 1
