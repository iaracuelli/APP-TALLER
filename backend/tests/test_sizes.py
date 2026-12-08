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
