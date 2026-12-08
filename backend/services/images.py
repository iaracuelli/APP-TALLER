"""Compresión y guardado atómico de fotos con Pillow (RF-20, RF-22, RF-23)."""

import os
from pathlib import Path
from uuid import uuid4

from PIL import Image, ImageOps, UnidentifiedImageError

MAX_SIDE = 1600
JPEG_QUALITY = 85


class InvalidImage(Exception):
    """El archivo recibido no es una imagen que Pillow pueda abrir."""


def target_size(width, height, max_side=MAX_SIDE):
    """Lado mayor hasta `max_side`, sin agrandar las imágenes menores."""
    largest = max(width, height)
    if largest <= max_side:
        return width, height

    scale = max_side / largest
    return max(1, round(width * scale)), max(1, round(height * scale))


def new_filename():
    """Nombre único para la copia comprimida que se guarda en uploads/."""
    return f"{uuid4().hex}.jpg"


def _to_rgb(image):
    """JPEG no guarda transparencias: las fotos con alfa van sobre blanco."""
    if image.mode == "RGB":
        return image

    if image.mode in {"RGBA", "LA"} or (
        image.mode == "P" and "transparency" in image.info
    ):
        rgba = image.convert("RGBA")
        background = Image.new("RGB", rgba.size, (255, 255, 255))
        background.paste(rgba, mask=rgba.getchannel("A"))
        return background

    return image.convert("RGB")


def compress(src, dest):
    """Corrige la orientación EXIF, comprime a JPEG y guarda de forma atómica.

    `src` puede ser una ruta o un archivo abierto (por ejemplo el flujo de la
    subida). Se escribe primero un temporal y recién al terminar se renombra:
    si algo falla, no queda ni el destino ni un archivo parcial.
    """
    destination = Path(dest)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(
        f".{destination.name}.{uuid4().hex}.tmp"
    )

    try:
        with Image.open(src) as image:
            image.load()
            oriented = ImageOps.exif_transpose(image)
            rgb = _to_rgb(oriented)
            size = target_size(*rgb.size)
            if size != rgb.size:
                rgb = rgb.resize(size, Image.Resampling.LANCZOS)
            rgb.save(temporary, format="JPEG", quality=JPEG_QUALITY, optimize=True)
        os.replace(temporary, destination)
    except (
        UnidentifiedImageError,
        OSError,
        ValueError,
        SyntaxError,
        Image.DecompressionBombError,
    ) as exc:
        temporary.unlink(missing_ok=True)
        raise InvalidImage("el archivo no es una imagen") from exc
    except Exception:
        temporary.unlink(missing_ok=True)
        raise

    return destination
