import pytest

from backend.services import errors, names


def test_clean_trims_spaces_and_keeps_accents():
    assert names.clean(" Vestidos ") == "Vestidos"
    assert names.clean("Ñandú Béis 100 %") == "Ñandú Béis 100 %"


def test_clean_returns_empty_for_blank_names():
    assert names.clean("") == ""
    assert names.clean("   ") == ""


def test_name_key_ignores_case_but_keeps_accents():
    assert names.name_key("Vestidos") == "vestidos"
    assert names.name_key("Bebé") != names.name_key("Bebe")
    assert names.name_key("Ñandú Béis 100 %") == "ñandú béis 100 %"


@pytest.mark.parametrize("raw", ["", "   "])
def test_validate_rejects_blank_name(raw):
    result = names.validate(raw)

    assert isinstance(result, errors.Error)
    assert result.code == "NAME_REQUIRED"
    assert result.message == "el nombre es obligatorio"


def test_validate_accepts_80_characters_and_rejects_81():
    name80 = "a" * 80

    assert names.validate(name80) == (name80, "a" * 80)

    result = names.validate("a" * 81)
    assert isinstance(result, errors.Error)
    assert result.code == "NAME_TOO_LONG"
    assert "80" in result.message


def test_validate_keeps_tildes_and_symbols():
    assert names.validate("Ñandú Béis 100 %") == (
        "Ñandú Béis 100 %",
        "ñandú béis 100 %",
    )


def test_validate_rejects_duplicate_ignoring_case():
    result = names.validate(
        "vestidos",
        existing_keys={"vestidos"},
        duplicate_error=errors.BRAND_DUPLICATE,
    )

    assert isinstance(result, errors.Error)
    assert result.code == "DUPLICATE_NAME"
    assert result.message == "ya existe una marca con ese nombre"


def test_validate_accepts_bebe_next_to_bebe_without_accent():
    assert names.validate("Bebé", existing_keys={"bebe"}) == ("Bebé", "bebé")


def test_validate_allows_same_key_when_renaming_itself():
    result = names.validate(
        "vestidos",
        existing_keys={"vestidos"},
        allow_self_key="vestidos",
    )

    assert result == ("vestidos", "vestidos")
