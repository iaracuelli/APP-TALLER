"""Reglas de notas: título, texto, cupo de fotos y orden (RF-16 a RF-28, RF-44)."""

from backend.services import errors
from backend.services.photos import MAX_PHOTOS

MAX_TITLE_LENGTH = 80
MAX_TEXT_LENGTH = 2000


def clean(raw) -> str:
    """Recorta los espacios de los extremos; un valor que no es texto queda vacío."""
    if not isinstance(raw, str):
        return ""
    return raw.strip()


def normalize_newlines(raw) -> str:
    """Unifica CRLF y CR en LF antes de contar y guardar (RF-20)."""
    if not isinstance(raw, str):
        return ""
    return raw.replace("\r\n", "\n").replace("\r", "\n")


def normalize(raw_title, raw_text):
    """Devuelve `(título, texto)` recortados o un `Error` en español.

    El título es obligatorio; el texto es opcional y cada salto de línea cuenta
    como un carácter (RF-19 a RF-22). Los finales de línea se normalizan a `\n`
    antes de recortar, contar o guardar (RF-20). No controla títulos repetidos
    (RF-9).
    """
    title = clean(raw_title)
    if not title:
        return errors.NOTE_TITLE_REQUIRED
    if len(title) > MAX_TITLE_LENGTH:
        return errors.NOTE_TITLE_TOO_LONG

    body = clean(normalize_newlines(raw_text))
    if len(body) > MAX_TEXT_LENGTH:
        return errors.NOTE_TEXT_TOO_LONG

    return title, body


def can_add_photo(photo_count) -> bool:
    """El cupo de cinco sale de `photos.MAX_PHOTOS` (RF-27, RF-28)."""
    return photo_count < MAX_PHOTOS


def _value(row, field, default=None):
    if isinstance(row, dict):
        return row.get(field, default)
    return getattr(row, field, default)


def next_photo_position(photos) -> int:
    """Posición de alta para la próxima foto, al final de la nota."""
    return max((_value(photo, "position", 0) for photo in photos), default=0) + 1


def sort_photos(photos) -> list:
    """Orden de alta por `position` y, si empatan, por `id` (RF-27)."""
    return sorted(
        photos,
        key=lambda photo: (_value(photo, "position", 0), _value(photo, "id", 0)),
    )


def first_photo(photos):
    """Primera foto del orden de alta; `None` si la nota no tiene fotos."""
    ordered = sort_photos(photos)
    return ordered[0] if ordered else None


def sort_notes(notes) -> list:
    """La última creada primero y, si empatan, por `id` descendente (RF-44)."""
    return sorted(
        notes,
        key=lambda note: (_value(note, "created_at"), _value(note, "id", 0)),
        reverse=True,
    )


def photo_count(photos) -> int:
    """Fotos de la nota para el aviso de borrado (RF-24)."""
    return len(photos)
