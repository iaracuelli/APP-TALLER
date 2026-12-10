import re
from pathlib import Path

# Test de contrato del cliente de la API (T19): no toca backend, solo lee api.js.
API_JS = Path(__file__).resolve().parents[2] / "frontend" / "js" / "api.js"
SOURCE = API_JS.read_text(encoding="utf-8")

FUNCTION_START = re.compile(
    r"^(?:export\s+)?(?:async\s+)?function\s+([A-Za-z_$][\w$]*)",
    re.MULTILINE,
)
AWAITED_RESPONSE = re.compile(r"readResponse\(\s*await\s+fetch\(")
RESPONSE_WITHOUT_AWAIT = re.compile(r"readResponse\(\s*fetch\(")


def function_body(name):
    """Devuelve el texto de la función `name` hasta la próxima función."""
    matches = list(FUNCTION_START.finditer(SOURCE))
    for index, match in enumerate(matches):
        if match.group(1) != name:
            continue
        end = matches[index + 1].start() if index + 1 < len(matches) else len(SOURCE)
        return SOURCE[match.start():end]
    raise AssertionError(f"No se encontró la función {name} en {API_JS}.")


def test_variant_photo_upload_awaits_the_response():
    for name in ("createVariant", "updateVariant"):
        body = function_body(name)
        assert "FormData" in body, (
            f"{name} debería conservar la rama multipart con FormData."
        )
        assert AWAITED_RESPONSE.search(body), (
            f"{name} debe subir la foto con readResponse(await fetch(...)): "
            "sin await, readResponse recibe una promesa y no puede leer la respuesta."
        )


def test_no_function_passes_fetch_without_await_to_read_response():
    assert RESPONSE_WITHOUT_AWAIT.search(SOURCE) is None, (
        "Ninguna función de api.js puede pasar fetch(...) sin await a readResponse."
    )


def test_other_photo_uploads_keep_awaiting_the_response():
    for name in ("sendPhoto", "createSet", "createNote"):
        body = function_body(name)
        assert "FormData" in body, f"{name} debería seguir armando un FormData."
        assert AWAITED_RESPONSE.search(body), (
            f"{name} debe seguir usando readResponse(await fetch(...))."
        )
