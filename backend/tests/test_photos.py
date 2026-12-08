"""Tests del cupo de fotos como funciones puras (RF-18, RF-19, RF-24, RF-25)."""

import pytest

from backend.services import photos


def photo(photo_id, garment_id=1, variant_id=None, position=1):
    return {
        "id": photo_id,
        "garment_id": garment_id,
        "variant_id": variant_id,
        "position": position,
    }


def garment_photos(amount):
    return [photo(photo_id, position=photo_id) for photo_id in range(1, amount + 1)]


def test_five_photos_fill_the_quota_and_the_sixth_is_rejected():
    five = garment_photos(5)

    assert photos.can_add("garment", []) is True
    assert photos.can_add("garment", garment_photos(4)) is True
    assert photos.can_add("garment", five) is False


def test_deleting_a_garment_photo_frees_one_slot():
    five = garment_photos(5)

    assert photos.quota_after("delete", "garment", five) == 4
    assert photos.can_add("garment", garment_photos(4)) is True


def test_replacing_a_garment_photo_does_not_change_the_total():
    five = garment_photos(5)

    assert photos.quota_after("replace", "garment", five) == 5
    assert photos.can_add("garment", five) is False


def test_variant_photos_do_not_consume_the_garment_quota():
    with_variant = [*garment_photos(5), photo(99, garment_id=None, variant_id=7)]

    assert photos.garment_photo_count(with_variant) == 5
    assert photos.can_add("variant", with_variant) is True
    assert photos.quota_after("add", "variant", with_variant) == 5
    assert photos.quota_after("delete", "variant", with_variant) == 5
    assert photos.quota_after("replace", "variant", with_variant) == 5


def test_next_position_appends_after_the_last_photo():
    assert photos.next_position([]) == 1
    assert photos.next_position([photo(1, position=1), photo(2, position=4)]) == 5


def test_unknown_owner_or_action_is_rejected():
    with pytest.raises(ValueError):
        photos.can_add("conjunto", [])
    with pytest.raises(ValueError):
        photos.quota_after("move", "garment", [])
