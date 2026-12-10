"""Tests de talles como función pura (RF-58)."""

from backend.services import errors, sizes


def test_sizes_are_sorted_from_low_to_high():
    assert sizes.normalize([90, 85, 95]) == [85, 90, 95]


def test_repeated_sizes_are_not_duplicated():
    assert sizes.normalize([90, 85, 90, 95, 85]) == [85, 90, 95]


def test_zero_and_negative_sizes_are_rejected():
    assert sizes.normalize([0]) == errors.INVALID_SIZE
    assert sizes.normalize([-5]) == errors.INVALID_SIZE
    assert sizes.normalize([90, -1]) == errors.INVALID_SIZE
    assert sizes.normalize([90, 0]) == errors.INVALID_SIZE


def test_empty_size_list_is_allowed():
    assert sizes.normalize([]) == []
    assert sizes.normalize(None) == []


def test_non_numeric_sizes_are_rejected():
    assert sizes.normalize(["grande"]) == errors.INVALID_SIZE
    assert sizes.normalize([90.5]) == errors.INVALID_SIZE
    assert sizes.normalize(90) == errors.INVALID_SIZE


def test_a_single_size_accepts_an_integer_or_its_text_form():
    assert sizes.normalize_one(90) == 90
    assert sizes.normalize_one("90") == 90
    assert sizes.normalize_one(" 90 ") == 90
    assert sizes.normalize_one("00090") == 90


def test_a_single_size_rejects_zero_negatives_decimals_text_and_empty():
    for raw in (
        "0",
        0,
        "-1",
        -1,
        "2,5",
        "2.5",
        "dos",
        "",
        "   ",
        None,
        2.5,
        True,
    ):
        assert sizes.normalize_one(raw) == errors.INVALID_SIZE


def test_size_mode_only_accepts_numeric_and_unique():
    assert sizes.normalize_mode(None) == "numeric"
    assert sizes.normalize_mode("numeric") == "numeric"
    assert sizes.normalize_mode("unique") == "unique"
    assert sizes.normalize_mode("otro") == errors.SIZE_MODE_INVALID
    assert sizes.normalize_mode(1) == errors.SIZE_MODE_INVALID
