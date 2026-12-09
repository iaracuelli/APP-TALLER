"""Tests de las reglas puras de insumos (RF-1 a RF-14, RF-43)."""

import pytest

from backend.services import errors, supplies


def supply(row_id, bought=False, position=None):
    return {
        "id": row_id,
        "name": "Elástico",
        "quantity": "2 metros",
        "bought": bought,
        "position": row_id if position is None else position,
    }


def test_normalize_trims_outer_spaces():
    assert supplies.normalize("  Elástico  ", " 2 metros ") == (
        "Elástico",
        "2 metros",
    )


def test_normalize_keeps_accents_symbols_and_fractions():
    assert supplies.normalize("Ñandú 100 %", "1/2 metro") == (
        "Ñandú 100 %",
        "1/2 metro",
    )
    assert supplies.normalize("Cinta", "2,5 m") == ("Cinta", "2,5 m")


@pytest.mark.parametrize("raw_name", ["", "   "])
def test_name_is_required(raw_name):
    error = supplies.normalize(raw_name, "2 metros")

    assert error == errors.SUPPLY_NAME_REQUIRED
    assert error.message == "el nombre es obligatorio"


@pytest.mark.parametrize("raw_quantity", ["", "   "])
def test_quantity_is_required(raw_quantity):
    error = supplies.normalize("Elástico", raw_quantity)

    assert error == errors.SUPPLY_QUANTITY_REQUIRED
    assert error.message == "la cantidad es obligatoria"


def test_name_is_valid_up_to_80_characters():
    assert supplies.normalize("a" * 80, "x") == ("a" * 80, "x")

    error = supplies.normalize("a" * 81, "x")

    assert error == errors.SUPPLY_NAME_TOO_LONG
    assert error.message == "el máximo es 80 caracteres"


def test_quantity_is_valid_up_to_40_characters():
    assert supplies.normalize("Elástico", "a" * 40) == ("Elástico", "a" * 40)

    error = supplies.normalize("Elástico", "a" * 41)

    assert error == errors.SUPPLY_QUANTITY_TOO_LONG
    assert error.message == "el máximo es 40 caracteres"


def test_lengths_are_counted_after_trimming():
    assert supplies.normalize("  " + "a" * 80 + "  ", "  " + "b" * 40 + "  ") == (
        "a" * 80,
        "b" * 40,
    )


def test_free_text_quantities_are_kept_as_typed():
    assert supplies.normalize("Elástico", "un poco") == ("Elástico", "un poco")
    assert supplies.normalize("Botones", "3 botones") == ("Botones", "3 botones")


def test_repeated_names_are_not_rejected():
    first = supplies.normalize("Elástico", "2 metros")
    second = supplies.normalize("Elástico", "2 metros")
    third = supplies.normalize("Elástico", "3 metros")

    assert first == second == ("Elástico", "2 metros")
    assert third == ("Elástico", "3 metros")
    assert len({first, third}) == 2


def test_sort_puts_pending_first_and_keeps_position_order():
    rows = [
        supply(5, position=5),
        supply(2, bought=True, position=2),
        supply(1, position=1),
        supply(4, bought=True, position=4),
        supply(3, position=3),
    ]

    assert [row["id"] for row in supplies.sort_supplies(rows)] == [1, 3, 5, 2, 4]


def test_toggling_bought_only_moves_that_supply():
    rows = [supply(row_id) for row_id in range(1, 6)]

    rows[1]["bought"] = True
    assert [row["id"] for row in supplies.sort_supplies(rows)] == [1, 3, 4, 5, 2]

    rows[3]["bought"] = True
    assert [row["id"] for row in supplies.sort_supplies(rows)] == [1, 3, 5, 2, 4]


def test_sorting_does_not_change_the_original_list():
    rows = [supply(2, bought=True, position=2), supply(1, position=1)]

    supplies.sort_supplies(rows)

    assert [row["id"] for row in rows] == [2, 1]


@pytest.mark.parametrize(
    ("rows", "expected"),
    [
        ([], 0),
        ([supply(1)], 0),
        ([supply(1, bought=True), supply(2)], 1),
        (
            [
                supply(1, bought=True),
                supply(2, bought=True),
                supply(3),
                supply(4, bought=True),
            ],
            3,
        ),
    ],
)
def test_bought_count(rows, expected):
    assert supplies.bought_count(rows) == expected


@pytest.mark.parametrize(
    ("rows", "expected"),
    [
        ([], 0),
        ([supply(1, bought=True)], 0),
        ([supply(1), supply(2, bought=True), supply(3)], 2),
    ],
)
def test_pending_count(rows, expected):
    assert supplies.pending_count(rows) == expected


def test_next_position_starts_at_one_and_skips_gaps():
    assert supplies.next_position([]) == 1
    assert supplies.next_position([supply(1, position=1)]) == 2
    assert supplies.next_position([supply(1, position=1), supply(2, position=5)]) == 6
