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
