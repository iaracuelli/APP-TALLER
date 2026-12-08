"""Tests de compresión de fotos con Pillow (RF-20, RF-22, RF-23)."""

from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image

from backend.services import images


def make_image(width, height, *, mode="RGB", color=(120, 80, 40), **save_kwargs):
    image = Image.new(mode, (width, height), color)
    buffer = BytesIO()
    image.save(buffer, format="JPEG", **save_kwargs)
    return buffer.getvalue()


def test_target_size_keeps_the_largest_side_at_1600():
    assert images.target_size(3000, 2000) == (1600, 1067)
    assert images.target_size(2000, 3000) == (1067, 1600)
    assert images.target_size(3000, 3000) == (1600, 1600)


def test_target_size_does_not_enlarge_small_images():
    assert images.target_size(800, 600) == (800, 600)
    assert images.target_size(1600, 1200) == (1600, 1200)
    assert images.target_size(1, 1) == (1, 1)


def test_compress_reduces_the_largest_side_to_1600(tmp_path):
    source = tmp_path / "original.jpg"
    destination = tmp_path / "comprimida.jpg"
    source.write_bytes(make_image(3000, 2000))

    images.compress(source, destination)

    with Image.open(destination) as result:
        assert max(result.size) == 1600
        assert result.size == (1600, 1067)
        assert result.format == "JPEG"


def test_compress_keeps_small_images_at_their_size(tmp_path):
    source = tmp_path / "original.jpg"
    destination = tmp_path / "comprimida.jpg"
    source.write_bytes(make_image(800, 600))

    images.compress(source, destination)

    with Image.open(destination) as result:
        assert result.size == (800, 600)


def test_compress_respects_the_exif_orientation(tmp_path):
    source = tmp_path / "original.jpg"
    destination = tmp_path / "comprimida.jpg"
    exif = Image.Exif()
    exif[274] = 6  # Rotar 90° a la derecha al mostrar.
    image = Image.new("RGB", (3000, 2000), (200, 100, 50))
    image.save(source, format="JPEG", exif=exif)

    images.compress(source, destination)

    with Image.open(destination) as result:
        # La foto se guarda ya orientada: 3000 de alto termina en 1600.
        assert result.size == (1067, 1600)


def test_compress_rejects_an_invalid_file_without_leaving_anything(tmp_path):
    source = tmp_path / "no-es-imagen.txt"
    destination = tmp_path / "comprimida.jpg"
    source.write_bytes(b"esto no es una imagen")

    with pytest.raises(images.InvalidImage):
        images.compress(source, destination)

    assert not destination.exists()
    assert list(tmp_path.glob("*.tmp")) == []
    assert source.read_bytes() == b"esto no es una imagen"


def test_compress_does_not_modify_the_original_file(tmp_path):
    source = tmp_path / "original.jpg"
    destination = tmp_path / "comprimida.jpg"
    original = make_image(3000, 2000, color=(10, 20, 30))
    source.write_bytes(original)

    images.compress(source, destination)

    assert source.read_bytes() == original
    assert destination.exists()
    assert destination.read_bytes() != original


def test_compress_accepts_a_file_object_as_source(tmp_path):
    source = BytesIO(make_image(3000, 2000))
    destination = tmp_path / "comprimida.jpg"

    images.compress(source, destination)

    with Image.open(destination) as result:
        assert max(result.size) == 1600
