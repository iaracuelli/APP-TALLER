"""Tests puros de las reglas de piezas de un conjunto (RF-42, RF-43, RF-48)."""

from backend.services import errors, sets


def test_a_set_cannot_be_a_piece_of_another_set():
    result = sets.can_link(
        {"kind": "conjunto", "archived": False},
        {"kind": "conjunto", "archived": False},
    )

    assert result is errors.SET_PIECE_IS_SET
    assert "un conjunto no puede contener otro conjunto" in result.message


def test_an_archived_piece_cannot_be_linked():
    result = sets.can_link(
        {"kind": "conjunto", "archived": False},
        {"kind": "prenda", "archived": True},
    )

    assert result is errors.SET_PIECE_ARCHIVED
    assert "desarchivarla" in result.message


def test_a_regular_piece_is_accepted():
    assert (
        sets.can_link(
            {"kind": "conjunto", "archived": False},
            {"kind": "prenda", "archived": False},
        )
        is None
    )


def test_removing_the_only_piece_leaves_the_set_empty():
    result = sets.remove_piece_result([7], 7)

    assert result == {"remaining": 0, "empty": True}


def test_removing_one_of_several_pieces_keeps_the_set_with_pieces():
    result = sets.remove_piece_result([7, 8], 7)

    assert result == {"remaining": 1, "empty": False}


def test_removing_a_piece_that_is_not_linked_does_not_empty_the_set():
    result = sets.remove_piece_result([7, 8], 99)

    assert result == {"remaining": 2, "empty": False}


def test_create_in_an_own_brand_requires_an_own_piece():
    assert sets.create_error("propia", []) is errors.SET_PIECE_REQUIRED
    assert sets.create_error("propia", ["terceros"]) is errors.SET_PIECE_OTHER_TYPE
    assert sets.create_error("propia", ["propia"]) is None
    assert sets.create_error("propia", ["propia", "propia"]) is None


def test_create_in_a_third_party_brand_allows_no_pieces_or_third_party_pieces():
    assert sets.create_error("terceros", []) is None
    assert sets.create_error("terceros", ["terceros"]) is None
    assert sets.create_error("terceros", ["propia"]) is errors.SET_PIECE_OTHER_TYPE


def test_create_errors_use_the_exact_spanish_messages():
    assert errors.SET_PIECE_REQUIRED.message == (
        "Un conjunto de una marca propia necesita al menos una pieza propia."
    )
    assert errors.SET_PIECE_OTHER_TYPE.message == (
        "Un conjunto solo admite piezas de marcas del mismo tipo que su marca."
    )


def test_a_piece_of_another_brand_type_is_rejected_in_both_directions():
    own_set = {"kind": "conjunto", "archived": False, "brand_type": "propia"}
    third_set = {"kind": "conjunto", "archived": False, "brand_type": "terceros"}

    assert (
        sets.can_link(
            own_set, {"kind": "prenda", "archived": False, "brand_type": "terceros"}
        )
        is errors.SET_PIECE_OTHER_TYPE
    )
    assert (
        sets.can_link(
            third_set, {"kind": "prenda", "archived": False, "brand_type": "propia"}
        )
        is errors.SET_PIECE_OTHER_TYPE
    )
    assert (
        sets.can_link(
            own_set, {"kind": "prenda", "archived": False, "brand_type": "propia"}
        )
        is None
    )


def test_an_archived_piece_keeps_priority_over_the_brand_type():
    result = sets.can_link(
        {"kind": "conjunto", "archived": False, "brand_type": "propia"},
        {"kind": "prenda", "archived": True, "brand_type": "terceros"},
    )

    assert result is errors.SET_PIECE_ARCHIVED


def test_a_set_is_mixed_only_while_it_has_pieces_of_both_types():
    assert sets.is_mixed(["propia", "terceros"]) is True
    assert sets.is_mixed(["terceros", "propia"]) is True
    assert sets.is_mixed(["propia", "propia"]) is False
    assert sets.is_mixed(["terceros", "terceros"]) is False
    assert sets.is_mixed([]) is False


def test_moving_a_set_with_pieces_between_brand_types_is_rejected():
    error = sets.move_error("conjunto", 2, False, "propia", "terceros")

    assert error is errors.SET_MOVE_PIECES
    assert error.message == (
        "No se puede mover un conjunto con piezas a una marca de otro tipo."
    )
    assert sets.move_error("conjunto", 0, False, "propia", "terceros") is None
    assert sets.move_error("conjunto", 2, False, "terceros", "propia") is errors.SET_MOVE_PIECES
    assert sets.move_error("conjunto", 2, False, "propia", "propia") is None


def test_moving_a_garment_that_is_a_piece_between_brand_types_is_rejected():
    error = sets.move_error("prenda", 0, True, "propia", "terceros")

    assert error is errors.GARMENT_MOVE_PIECE
    assert error.message == (
        "No se puede mover una prenda que es pieza de un conjunto "
        "a una marca de otro tipo."
    )
    assert sets.move_error("prenda", 0, False, "propia", "terceros") is None
    assert sets.move_error("prenda", 0, True, "terceros", "propia") is errors.GARMENT_MOVE_PIECE
    assert sets.move_error("prenda", 0, True, "propia", "propia") is None
