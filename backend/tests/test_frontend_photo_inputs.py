import re
from pathlib import Path

INPUT_TAG = re.compile(r"<input\b[^>]*>", re.IGNORECASE)
ATTRIBUTE = re.compile(r'([-\w:]+)\s*=\s*"([^"]*)"')

# Cada lugar donde se agrega una foto debe ofrecer cámara y galería.
# No hay contexto de reemplazo: cada foto ya subida muestra solo «Eliminar».
REQUIRED_CONTEXTS = {
    "photo-add",
    "set-create",
    "variant-create",
    "variant-edit",
    "note-create",
    "note-add",
}

INDEX_HTML = Path(__file__).resolve().parents[2] / "frontend" / "index.html"
API_JS = Path(__file__).resolve().parents[2] / "frontend" / "js" / "api.js"


def photo_inputs_by_context():
    html = INDEX_HTML.read_text(encoding="utf-8")
    grouped = {}

    for tag in INPUT_TAG.findall(html):
        attrs = {name.lower(): value for name, value in ATTRIBUTE.findall(tag)}
        if attrs.get("type") != "file" or attrs.get("accept") != "image/*":
            continue
        grouped.setdefault(attrs.get("data-photo-context"), []).append(attrs)

    return grouped


def test_each_photo_context_has_camera_and_gallery_inputs():
    grouped = photo_inputs_by_context()

    assert None not in grouped, (
        "Hay un input de imagen sin data-photo-context; no se puede agrupar."
    )
    assert REQUIRED_CONTEXTS <= set(grouped), (
        f"Faltan contextos de foto: {sorted(REQUIRED_CONTEXTS - set(grouped))}"
    )
    assert set(grouped) == REQUIRED_CONTEXTS, (
        f"Solo los contextos de agregar llevan dos inputs; sobran: "
        f"{sorted(set(grouped) - REQUIRED_CONTEXTS)}"
    )

    for context, inputs in grouped.items():
        assert len(inputs) == 2, (
            f"El contexto {context!r} debe tener exactamente dos inputs "
            f"(cámara y galería); tiene {len(inputs)}."
        )

        camera = [item for item in inputs if item.get("capture") == "environment"]
        gallery = [item for item in inputs if "capture" not in item]

        assert len(camera) == 1, (
            f"El contexto {context!r} necesita un input con capture=\"environment\"."
        )
        assert len(gallery) == 1, (
            f"El contexto {context!r} necesita un input sin capture para la galería."
        )


def test_there_is_no_photo_replace_action():
    html = INDEX_HTML.read_text(encoding="utf-8")
    api = API_JS.read_text(encoding="utf-8")

    assert 'data-photo-context="photo-replace"' not in html, (
        "No debe quedar ningún input del contexto photo-replace."
    )
    assert 'id="photo-replace' not in html, (
        "No debe quedar ningún input con id photo-replace…."
    )
    assert not re.search(
        r"export\s+(?:async\s+)?function\s+replacePhoto\b", api
    ), "api.js no debe exportar replacePhoto: la interfaz no ofrece reemplazo."
