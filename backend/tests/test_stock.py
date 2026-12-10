"""Tests del servicio de stock como función pura (RF-2, 3, 21-23, 27-31)."""

from backend.services import errors, stock


def row(quantity, *, variant_id=None, talle=90):
    """Fila de stock en memoria, con los mismos nombres que devuelve la API."""
    return {"variant_id": variant_id, "talle": talle, "cantidad": quantity}


def test_normalize_accepts_zero_integers_and_numeric_strings():
    assert stock.normalize_quantity(0) == 0
    assert stock.normalize_quantity(7) == 7
    assert stock.normalize_quantity(9999) == 9999
    assert stock.normalize_quantity(" 12 ") == 12
    assert stock.normalize_quantity("0") == 0


def test_normalize_rejects_negative_quantities():
    assert stock.normalize_quantity(-1) == errors.STOCK_NEGATIVE
    assert stock.normalize_quantity("-3") == errors.STOCK_NEGATIVE


def test_normalize_rejects_decimals_with_comma_or_dot():
    assert stock.normalize_quantity(2.5) == errors.STOCK_DECIMAL
    assert stock.normalize_quantity("2,5") == errors.STOCK_DECIMAL
    assert stock.normalize_quantity("2.5") == errors.STOCK_DECIMAL
    assert stock.normalize_quantity("2.0") == errors.STOCK_DECIMAL


def test_normalize_rejects_values_that_are_not_numbers():
    assert stock.normalize_quantity("dos") == errors.STOCK_NOT_A_NUMBER
    assert stock.normalize_quantity(None) == errors.STOCK_NOT_A_NUMBER
    assert stock.normalize_quantity(True) == errors.STOCK_NOT_A_NUMBER
    assert stock.normalize_quantity([]) == errors.STOCK_NOT_A_NUMBER


def test_normalize_rejects_empty_and_blank_values():
    assert stock.normalize_quantity("") == errors.STOCK_EMPTY
    assert stock.normalize_quantity("   ") == errors.STOCK_EMPTY


def test_should_create_unvariant_row_only_without_variants_and_with_stock():
    assert stock.should_create_unvariant_row(False, 1) is True
    assert stock.should_create_unvariant_row(False, 0) is False
    assert stock.should_create_unvariant_row(True, 5) is False


def test_total_sums_all_variants_and_the_unvariant_row():
    rows = [
        row(2, variant_id=1, talle=90),
        row(3, variant_id=1, talle=95),
        row(1, variant_id=2, talle=90),
        row(0, variant_id=2, talle=95),
        row(5, variant_id=None, talle=90),
    ]

    assert stock.total(rows) == 11
    assert stock.total([]) == 0


def test_state_uses_zero_low_and_high_thresholds():
    assert stock.state(0) == "sin_stock"
    assert stock.state(1) == "poco_stock"
    assert stock.state(6) == "poco_stock"
    assert stock.state(7) == "con_stock"
    assert stock.state(100) == "con_stock"


def test_state_labels_are_exact_and_in_spanish():
    assert stock.STATE_LABELS == {
        "sin_stock": "Sin stock",
        "poco_stock": "Poco stock",
        "con_stock": "Con stock",
        "ficha_tecnica": "Ficha técnica",
    }


def test_summary_combines_total_state_and_label():
    assert stock.summary(0) == {
        "total": 0,
        "state": "sin_stock",
        "label": "Sin stock",
    }
    assert stock.summary(7) == {
        "total": 7,
        "state": "con_stock",
        "label": "Con stock",
    }


def test_set_total_is_the_minimum_of_the_piece_totals():
    assert stock.set_total([8, 3]) == 3
    assert stock.set_total([5]) == 5
    assert stock.set_total([]) is None


def test_loss_for_variant_does_not_count_the_unvariant_row():
    rows = [
        row(4, variant_id=3, talle=90),
        row(9, variant_id=None, talle=90),
        row(6, variant_id=2, talle=90),
    ]

    assert stock.loss_for_variant(rows, 3) == 4
    assert stock.loss_for_variant(rows, 99) == 0


def test_loss_for_sizes_counts_those_sizes_in_every_variant():
    rows = [
        row(3, variant_id=1, talle=90),
        row(5, variant_id=2, talle=95),
        row(2, variant_id=None, talle=90),
        row(7, variant_id=1, talle=100),
    ]

    assert stock.loss_for_sizes(rows, [90, 95]) == 10


def test_loss_for_garments_includes_archived_and_ignores_sets():
    rows_by_garment = {
        1: [row(3), row(3)],
        2: [row(4)],  # archivada: igual cuenta
        3: [],  # conjunto: no tiene filas propias
    }

    assert stock.loss_for_garments(rows_by_garment, archived_ids={2}) == 10


def test_removed_sizes_returns_only_the_sizes_the_patch_removes():
    assert stock.removed_sizes([85, 90, 95], [85]) == [90, 95]
    assert stock.removed_sizes([85, 90], [85, 90, 100]) == []
    assert stock.removed_sizes([], [90]) == []


def test_move_to_third_party_error_blocks_stock_or_stored_variants():
    assert (
        stock.move_to_third_party_error("prenda", 2, False)
        == errors.STOCK_TO_THIRD_PARTY
    )
    assert (
        stock.move_to_third_party_error("prenda", 0, True)
        == errors.STOCK_TO_THIRD_PARTY
    )
    assert stock.move_to_third_party_error("prenda", 0, False) is None
    assert stock.move_to_third_party_error("conjunto", 5, False) is None


def test_move_from_third_party_error_blocks_stored_variants_going_to_an_own_brand():
    assert (
        stock.move_from_third_party_error("prenda", 1, "propia")
        == errors.THIRD_PARTY_VARIANTS
    )
    assert stock.move_from_third_party_error("prenda", 0, "propia") is None
    assert stock.move_from_third_party_error("prenda", 2, "terceros") is None
    assert stock.move_from_third_party_error("conjunto", 2, "propia") is None


def test_move_from_third_party_error_blocks_any_stored_row_even_in_zero():
    # `has_stock_rows` indica que existe al menos una fila, aunque su cantidad sea 0.
    assert (
        stock.move_from_third_party_error(
            "prenda", 0, "propia", has_stock_rows=True
        )
        == errors.THIRD_PARTY_STOCK
    )
    assert (
        stock.move_from_third_party_error("prenda", 0, "propia", has_stock_rows=False)
        is None
    )
    # Las variantes guardadas tienen prioridad en el mensaje.
    assert (
        stock.move_from_third_party_error(
            "prenda", 1, "propia", has_stock_rows=True
        )
        == errors.THIRD_PARTY_VARIANTS
    )
    assert (
        stock.move_from_third_party_error("prenda", 0, "terceros", has_stock_rows=True)
        is None
    )
    assert (
        stock.move_from_third_party_error(
            "conjunto", 0, "propia", has_stock_rows=True
        )
        is None
    )


def test_unique_talle_is_zero_and_is_not_a_numeric_size():
    assert stock.UNIQUE_TALLE == 0


def test_loss_for_mode_sums_every_row_including_unvariant_and_unique():
    rows = [
        row(2, variant_id=1, talle=stock.UNIQUE_TALLE),
        row(3, variant_id=1, talle=90),
        row(4, variant_id=None, talle=95),
        row(5, variant_id=None, talle=stock.UNIQUE_TALLE),
    ]

    assert stock.loss_for_mode(rows) == 14
    assert stock.loss_for_mode([]) == 0


def test_mode_change_plan_reports_the_loss_and_deletes_the_whole_previous_mode():
    rows = [
        row(2, variant_id=1, talle=stock.UNIQUE_TALLE),
        row(4, variant_id=None, talle=stock.UNIQUE_TALLE),
    ]

    plan = stock.mode_change_plan(rows)

    assert plan["loss"] == 6
    assert plan["delete_stock"] is True
    assert plan["delete_sizes"] is True
    assert plan["remove_unique"] is True
    assert stock.mode_change_plan([]) == {
        "loss": 0,
        "delete_stock": True,
        "delete_sizes": True,
        "remove_unique": False,
    }


def test_mode_change_plan_with_numeric_rows_does_not_report_the_unique_column():
    plan = stock.mode_change_plan([row(3, talle=90), row(2, talle=95)])

    assert plan["loss"] == 5
    assert plan["remove_unique"] is False
