import re
from pathlib import Path

# Test de contrato del alta de conjuntos (T23): no toca backend, solo lee sets.js.
SETS_JS = Path(__file__).resolve().parents[2] / "frontend" / "js" / "views" / "sets.js"
SOURCE = SETS_JS.read_text(encoding="utf-8")

FUNCTION_START = re.compile(
    r"^(?:export\s+)?(?:async\s+)?function\s+([A-Za-z_$][\w$]*)",
    re.MULTILINE,
)


def function_body(name):
    """Devuelve el texto de la función `name` hasta la próxima función."""
    matches = list(FUNCTION_START.finditer(SOURCE))
    for index, match in enumerate(matches):
        if match.group(1) != name:
            continue
        end = matches[index + 1].start() if index + 1 < len(matches) else len(SOURCE)
        return SOURCE[match.start():end]
    raise AssertionError(f"No se encontró la función {name} en {SETS_JS}.")


def test_load_piece_options_normalizes_a_missing_or_non_list_response():
    body = function_body("loadPieceOptions")
    assert "Array.isArray(" in body, (
        "loadPieceOptions debe normalizar la respuesta con Array.isArray: "
        "una lista ausente o con otra forma se trata como «no hay prendas», no como error."
    )
    assert ".filter(" in body, "loadPieceOptions debe seguir filtrando por kind = prenda."


def test_empty_piece_state_uses_the_exact_spec_text():
    assert "No hay prendas para elegir" in SOURCE, (
        "El estado vacío del selector debe decir «No hay prendas para elegir»."
    )
    assert "Todavía no hay prendas para elegir." not in SOURCE, (
        "El texto viejo «Todavía no hay prendas para elegir.» ya no debe existir."
    )
