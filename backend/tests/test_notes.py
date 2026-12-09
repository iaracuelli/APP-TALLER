"""Tests de las reglas puras de notas (RF-16 a RF-28, RF-44)."""

from datetime import datetime, timezone

import pytest

from backend.services import errors, notes, photos


def note_photo(photo_id, position):
    return {
        "id": photo_id,
        "note_id": 1,
        "filename": f"{photo_id}.jpg",
        "position": position,
    }


def note(note_id, created_at):
    return {
        "id": note_id,
        "title": "Nota",
        "text": "",
        "created_at": created_at,
    }


def test_normalize_trims_title_and_text():
    assert notes.normalize("  Lista de compras  ", "  Pedir muestra  ") == (
        "Lista de compras",
        "Pedir muestra",
    )


@pytest.mark.parametrize("raw_title", ["", "   "])
def test_title_is_required(raw_title):
    error = notes.normalize(raw_title, "texto")

    assert error == errors.NOTE_TITLE_REQUIRED
    assert error.message == "el título es obligatorio"


@pytest.mark.parametrize("raw_text", ["", "   "])
def test_text_is_optional(raw_text):
    assert notes.normalize("Lista", raw_text) == ("Lista", "")


def test_title_is_valid_up_to_80_characters():
    assert notes.normalize("a" * 80, "") == ("a" * 80, "")

    error = notes.normalize("a" * 81, "")

    assert error == errors.NOTE_TITLE_TOO_LONG
    assert error.message == "el máximo es 80 caracteres"


def test_text_keeps_inner_line_breaks():
    assert notes.normalize("T", "uno\ndos\n\n tres") == (
        "T",
        "uno\ndos\n\n tres",
    )
    assert notes.normalize("T", "  uno\ndos \n") == ("T", "uno\ndos")


def test_text_is_valid_up_to_2000_characters_counting_line_breaks():
    text_2000 = ("a" * 99 + "\n") * 19 + "a" * 100
    assert len(text_2000) == 2000
    assert text_2000.count("\n") == 19

    assert notes.normalize("T", text_2000) == ("T", text_2000)


def test_text_of_2001_characters_is_rejected():
    text_2001 = ("a" * 99 + "\n") * 19 + "a" * 101

    error = notes.normalize("T", text_2001)

    assert error == errors.NOTE_TEXT_TOO_LONG
    assert error.message == "el máximo es 2000 caracteres"


def test_text_newlines_are_normalized_to_lf_before_trimming_and_counting():
    assert notes.normalize("T", "uno\r\ndos\r\n\r\ntres") == (
        "T",
        "uno\ndos\n\ntres",
    )
    assert notes.normalize("T", "  uno\rdos\r\n  ") == ("T", "uno\ndos")


def test_crlf_text_of_2000_characters_is_accepted_and_stored_with_lf():
    text_lf = ("a" * 99 + "\n") * 19 + "a" * 100
    raw_text = text_lf.replace("\n", "\r\n")
    assert len(raw_text) > 2000

    assert notes.normalize("T", raw_text) == ("T", text_lf)


def test_crlf_text_of_2001_characters_is_rejected():
    text_lf = ("a" * 99 + "\n") * 19 + "a" * 101
    raw_text = text_lf.replace("\n", "\r\n")

    error = notes.normalize("T", raw_text)

    assert error == errors.NOTE_TEXT_TOO_LONG
    assert error.message == "el máximo es 2000 caracteres"


def test_repeated_titles_are_not_rejected():
    first = notes.normalize("Lista de compras", "")
    second = notes.normalize("Lista de compras", "")

    assert first == second == ("Lista de compras", "")


@pytest.mark.parametrize(
    ("photo_count", "expected"),
    [(0, True), (1, True), (4, True), (5, False), (6, False)],
)
def test_can_add_photo_up_to_the_shared_quota(photo_count, expected):
    assert notes.can_add_photo(photo_count) is expected


def test_photo_quota_reuses_the_photos_constant():
    assert notes.MAX_PHOTOS is photos.MAX_PHOTOS
    assert notes.MAX_PHOTOS == 5


def test_next_photo_position_starts_at_one_and_skips_gaps():
    assert notes.next_photo_position([]) == 1
    assert notes.next_photo_position([note_photo(1, 1)]) == 2
    assert (
        notes.next_photo_position([note_photo(1, 1), note_photo(2, 4)]) == 5
    )


def test_sort_photos_follows_position_then_id():
    rows = [
        note_photo(5, 3),
        note_photo(3, 1),
        note_photo(2, 2),
        note_photo(1, 2),
    ]

    assert [row["id"] for row in notes.sort_photos(rows)] == [3, 1, 2, 5]


def test_first_photo_is_the_oldest_one_and_empty_list_has_none():
    rows = [note_photo(2, 1), note_photo(1, 1), note_photo(9, 3)]

    assert notes.first_photo(rows)["id"] == 1
    assert notes.first_photo([]) is None


def test_removing_a_middle_photo_keeps_the_rest_in_order():
    rows = [note_photo(1, 1), note_photo(2, 2), note_photo(3, 3)]

    remaining = [row for row in rows if row["id"] != 2]

    assert [row["id"] for row in notes.sort_photos(remaining)] == [1, 3]
    assert [row["position"] for row in notes.sort_photos(remaining)] == [1, 3]


def test_sort_notes_puts_the_newest_first():
    early = datetime(2026, 12, 1, 9, 0, tzinfo=timezone.utc)
    middle = datetime(2026, 12, 2, 9, 0, tzinfo=timezone.utc)
    late = datetime(2026, 12, 3, 9, 0, tzinfo=timezone.utc)

    rows = [note(1, early), note(3, late), note(2, middle)]

    assert [row["id"] for row in notes.sort_notes(rows)] == [3, 2, 1]


def test_equal_dates_are_tie_broken_by_descending_id():
    same = datetime(2026, 12, 3, 9, 0, tzinfo=timezone.utc)

    rows = [note(2, same), note(7, same)]

    assert [row["id"] for row in notes.sort_notes(rows)] == [7, 2]


@pytest.mark.parametrize(
    ("photo_rows", "expected"),
    [([], 0), ([note_photo(1, 1)], 1), ([note_photo(i, i) for i in range(1, 6)], 5)],
)
def test_photo_count(photo_rows, expected):
    assert notes.photo_count(photo_rows) == expected
