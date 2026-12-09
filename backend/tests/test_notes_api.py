"""Tests de la API de notas: alta, lista, detalle, edición y borrado (RF-16 a RF-24, RF-33, RF-42, RF-44, RF-52 a RF-60)."""

from datetime import datetime
from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image


def make_image(width=600, height=400, color=(120, 80, 40)):
    buffer = BytesIO()
    Image.new("RGB", (width, height), color).save(buffer, format="JPEG")
    return buffer.getvalue()


def note_files(count):
    return [
        (BytesIO(make_image(color=(20 * index % 255, 80, 40))), f"foto-{index}.jpg")
        for index in range(1, count + 1)
    ]


def create_note(client, title="Nota", text=None, files=None):
    data = {}
    if title is not None:
        data["title"] = title
    if text is not None:
        data["text"] = text
    if files:
        data["file"] = files
    return client.post("/api/notes", data=data, content_type="multipart/form-data")


def create_note_ok(client, title="Nota", text=None, files=None):
    response = create_note(client, title, text, files)
    assert response.status_code == 201, response.get_json()
    return response.get_json()


def listed(client):
    response = client.get("/api/notes")
    assert response.status_code == 200, response.get_json()
    return response.get_json()["notes"]


def detail(client, note_id):
    response = client.get(f"/api/notes/{note_id}")
    assert response.status_code == 200, response.get_json()
    return response.get_json()["note"]


def edit_note(client, note_id, **fields):
    return client.patch(f"/api/notes/{note_id}", json=fields)


def uploads_of(app):
    return sorted(
        path.name
        for path in Path(app.config["UPLOAD_FOLDER"]).iterdir()
        if path.is_file()
    )


# --- Alta --------------------------------------------------------------------


def test_create_note_with_only_a_title(client):
    body = create_note_ok(client, "Lista de compras")

    note = body["note"]
    assert note["id"]
    assert note["title"] == "Lista de compras"
    assert note["text"] == ""
    assert note["photos"] == []
    assert body["photo_errors"] == []

    rows = listed(client)
    assert len(rows) == 1
    assert rows[0]["title"] == "Lista de compras"
    assert rows[0]["photo_count"] == 0
    assert rows[0]["photo"] is None


def test_create_note_with_text_and_two_photos(client):
    body = create_note_ok(
        client,
        "Proveedor de encaje",
        "Preguntar por el ancho de 3 cm.\nPedir muestra.",
        note_files(2),
    )

    note = body["note"]
    assert note["title"] == "Proveedor de encaje"
    assert note["text"] == "Preguntar por el ancho de 3 cm.\nPedir muestra."
    assert [photo["position"] for photo in note["photos"]] == [1, 2]
    assert len({photo["url"] for photo in note["photos"]}) == 2
    assert body["photo_errors"] == []

    opened = detail(client, note["id"])
    assert opened["text"] == "Preguntar por el ancho de 3 cm.\nPedir muestra."
    assert [photo["id"] for photo in opened["photos"]] == [
        photo["id"] for photo in note["photos"]
    ]


def test_create_note_trims_outer_spaces_of_title_and_text(client):
    body = create_note_ok(
        client, "  Lista de compras  ", "  Primera línea.\nSegunda línea.  "
    )

    assert body["note"]["title"] == "Lista de compras"
    assert body["note"]["text"] == "Primera línea.\nSegunda línea."


@pytest.mark.parametrize("raw_title", ["", "   "])
def test_empty_title_is_rejected_and_creates_nothing(client, raw_title):
    response = create_note(client, raw_title)

    assert response.status_code == 400, response.get_json()
    error = response.get_json()["error"]
    assert error["code"] == "NOTE_TITLE_REQUIRED"
    assert error["message"] == "el título es obligatorio"
    assert listed(client) == []


def test_missing_title_is_required(client):
    response = create_note(client, None)

    assert response.status_code == 400, response.get_json()
    assert response.get_json()["error"]["code"] == "NOTE_TITLE_REQUIRED"
    assert listed(client) == []


def test_title_of_80_is_accepted_and_81_is_rejected(client):
    accepted = create_note(client, "a" * 80)
    rejected = create_note(client, "a" * 81)

    assert accepted.status_code == 201, accepted.get_json()
    assert accepted.get_json()["note"]["title"] == "a" * 80

    assert rejected.status_code == 400, rejected.get_json()
    error = rejected.get_json()["error"]
    assert error["code"] == "NOTE_TITLE_TOO_LONG"
    assert error["message"] == "el máximo es 80 caracteres"
    assert len(listed(client)) == 1


def test_text_of_2000_counts_line_breaks_and_is_accepted(client):
    text = ("a" * 9 + "\n") * 199 + "a" * 10
    assert len(text) == 2000

    response = create_note(client, "Nota larga", text)

    assert response.status_code == 201, response.get_json()
    assert response.get_json()["note"]["text"] == text
    assert detail(client, response.get_json()["note"]["id"])["text"] == text


def test_text_of_2001_is_rejected_without_creating_the_note(client):
    text = ("a" * 9 + "\n") * 199 + "a" * 11
    assert len(text) == 2001

    response = create_note(client, "Nota larga", text)

    assert response.status_code == 400, response.get_json()
    error = response.get_json()["error"]
    assert error["code"] == "NOTE_TEXT_TOO_LONG"
    assert error["message"] == "el máximo es 2000 caracteres"
    assert listed(client) == []


def test_empty_text_is_stored_empty(client):
    body = create_note_ok(client, "Solo título", "   ")

    assert body["note"]["text"] == ""
    assert detail(client, body["note"]["id"])["text"] == ""


def test_text_with_crlf_at_the_limit_is_accepted_and_stored_with_lf(client):
    text = ("a" * 9 + "\n") * 199 + "a" * 10
    assert len(text) == 2000
    raw_text = text.replace("\n", "\r\n")
    assert len(raw_text) > 2000

    response = create_note(client, "Nota larga", raw_text)

    assert response.status_code == 201, response.get_json()
    stored = response.get_json()["note"]["text"]
    assert stored == text
    assert "\r" not in stored
    assert detail(client, response.get_json()["note"]["id"])["text"] == text


def test_text_with_crlf_of_2001_is_rejected_with_note_text_too_long(client):
    text = ("a" * 9 + "\n") * 199 + "a" * 11
    assert len(text) == 2001
    raw_text = text.replace("\n", "\r\n")

    response = create_note(client, "Nota larga", raw_text)

    assert response.status_code == 400, response.get_json()
    error = response.get_json()["error"]
    assert error["code"] == "NOTE_TEXT_TOO_LONG"
    assert error["message"] == "el máximo es 2000 caracteres"
    assert listed(client) == []


def test_note_with_crlf_is_returned_with_lf_and_counts_each_break_once(client):
    body = create_note_ok(client, "Medida", "85 cm\r\nRevisar")

    stored = body["note"]["text"]
    assert stored == "85 cm\nRevisar"
    assert len(stored) == 13
    assert "\r" not in stored
    assert detail(client, body["note"]["id"])["text"] == "85 cm\nRevisar"


def test_repeated_titles_are_separate_notes(client):
    first = create_note_ok(client, "Lista de compras")["note"]
    second = create_note_ok(client, "Lista de compras")["note"]

    assert first["id"] != second["id"]
    assert len(listed(client)) == 2


# --- Lista y detalle ---------------------------------------------------------


def test_list_returns_the_newest_first(client):
    first = create_note_ok(client, "Primera")["note"]
    second = create_note_ok(client, "Segunda")["note"]
    third = create_note_ok(client, "Tercera")["note"]

    rows = listed(client)
    assert [row["id"] for row in rows] == [third["id"], second["id"], first["id"]]
    assert [row["title"] for row in rows] == ["Tercera", "Segunda", "Primera"]


def test_list_thumbnail_is_the_first_photo_in_creation_order(client):
    body = create_note_ok(client, "Con fotos", "Texto", note_files(3))
    note = body["note"]

    rows = listed(client)
    assert len(rows) == 1
    assert rows[0]["photo_count"] == 3
    assert rows[0]["photo"] == note["photos"][0]
    assert set(rows[0]["photo"]) == {"id", "filename", "position", "url"}


def test_list_does_not_include_all_the_photos(client):
    body = create_note_ok(client, "Con fotos", files=note_files(3))

    row = listed(client)[0]

    assert row["photo_count"] == 3
    assert set(row) == {"id", "title", "created_at", "photo_count", "photo"}
    assert detail(client, body["note"]["id"])["photos"]


def test_detail_brings_title_full_text_and_ordered_photos(client):
    text = "Preguntar el ancho.\nPedir muestra.\nComparar precio."
    note = create_note_ok(client, "Encaje", text, note_files(3))["note"]

    opened = detail(client, note["id"])

    assert opened["title"] == "Encaje"
    assert opened["text"] == text
    assert [photo["position"] for photo in opened["photos"]] == [1, 2, 3]
    assert [photo["filename"] for photo in opened["photos"]] == [
        photo["filename"] for photo in note["photos"]
    ]
    assert isinstance(datetime.fromisoformat(opened["created_at"]), datetime)


def test_detail_of_a_note_without_text_or_photos(client):
    note = create_note_ok(client, "Solo título")["note"]

    opened = detail(client, note["id"])

    assert opened["text"] == ""
    assert opened["photos"] == []


# --- Borrado -----------------------------------------------------------------


def test_deleting_a_note_with_photos_reports_the_count_and_requires_confirmation(
    client, app
):
    body = create_note_ok(client, "Con fotos", "Texto", note_files(3))
    note = body["note"]
    files = uploads_of(app)
    assert len(files) == 3

    preview = client.get(f"/api/notes/{note['id']}/deletion-preview")

    assert preview.status_code == 200, preview.get_json()
    assert preview.get_json() == {"counts": {"photos": 3}}

    refused = client.delete(f"/api/notes/{note['id']}")

    assert refused.status_code == 409, refused.get_json()
    error = refused.get_json()["error"]
    assert error["code"] == "CONFIRMATION_REQUIRED"
    assert refused.get_json()["counts"] == {"photos": 3}
    assert len(listed(client)) == 1
    assert uploads_of(app) == files

    deleted = client.delete(f"/api/notes/{note['id']}?confirm=true")

    assert deleted.status_code == 200, deleted.get_json()
    assert deleted.get_json() == {"deleted": True}
    assert listed(client) == []
    assert client.get(f"/api/notes/{note['id']}").status_code == 404
    assert uploads_of(app) == []


def test_deleting_a_note_without_photos_also_requires_confirmation(client):
    note = create_note_ok(client, "Solo título")["note"]

    preview = client.get(f"/api/notes/{note['id']}/deletion-preview")
    assert preview.get_json() == {"counts": {"photos": 0}}

    refused = client.delete(f"/api/notes/{note['id']}")
    assert refused.status_code == 409
    assert refused.get_json()["counts"] == {"photos": 0}
    assert len(listed(client)) == 1

    deleted = client.delete(f"/api/notes/{note['id']}?confirm=true")
    assert deleted.status_code == 200
    assert listed(client) == []


def test_deleting_a_note_reports_files_that_could_not_be_removed(
    client, monkeypatch
):
    note = create_note_ok(client, "Con fotos", files=note_files(2))["note"]
    filenames = [photo["filename"] for photo in note["photos"]]
    monkeypatch.setattr("backend.app._remove_photo_file", lambda _: False)

    deleted = client.delete(f"/api/notes/{note['id']}?confirm=true")

    assert deleted.status_code == 200, deleted.get_json()
    assert deleted.get_json() == {
        "deleted": True,
        "photo_file_errors": filenames,
    }
    assert listed(client) == []


def test_deleting_a_note_with_an_already_missing_file_succeeds(client, app):
    note = create_note_ok(client, "Con fotos", files=note_files(1))["note"]
    path = Path(app.config["UPLOAD_FOLDER"]) / note["photos"][0]["filename"]
    path.unlink()

    deleted = client.delete(f"/api/notes/{note['id']}?confirm=true")

    assert deleted.status_code == 200, deleted.get_json()
    assert deleted.get_json() == {"deleted": True}
    assert listed(client) == []


def test_deleting_a_missing_note_returns_404(client):
    for method in ("get", "delete"):
        response = getattr(client, method)("/api/notes/999")
        assert response.status_code == 404, response.get_json()
        assert response.get_json()["error"]["code"] == "NOTE_NOT_FOUND"

    preview = client.get("/api/notes/999/deletion-preview")
    assert preview.status_code == 404
    assert preview.get_json()["error"]["code"] == "NOTE_NOT_FOUND"


# --- Orden estable al agregar o quitar fotos ---------------------------------


def test_adding_or_removing_photos_does_not_move_the_note(client):
    first = create_note_ok(client, "Primera")["note"]
    second = create_note_ok(client, "Segunda")["note"]
    assert [row["id"] for row in listed(client)] == [second["id"], first["id"]]

    added = client.post(
        f"/api/notes/{first['id']}/photos",
        data={"file": (BytesIO(make_image()), "foto.jpg")},
        content_type="multipart/form-data",
    )
    assert added.status_code == 201, added.get_json()

    assert [row["id"] for row in listed(client)] == [second["id"], first["id"]]

    removed = client.delete(
        f"/api/notes/{first['id']}/photos/{added.get_json()['photo']['id']}"
        "?confirm=true"
    )
    assert removed.status_code == 200, removed.get_json()

    assert [row["id"] for row in listed(client)] == [second["id"], first["id"]]


# --- Edición -----------------------------------------------------------------


def test_edit_note_changes_title_and_text(client):
    note = create_note_ok(client, "Título viejo", "Texto viejo")["note"]

    response = edit_note(
        client,
        note["id"],
        title="Título nuevo",
        text="Texto nuevo\ncon salto.",
    )

    assert response.status_code == 200, response.get_json()
    body = response.get_json()
    assert set(body) == {"note"}
    updated = body["note"]
    assert updated["id"] == note["id"]
    assert updated["title"] == "Título nuevo"
    assert updated["text"] == "Texto nuevo\ncon salto."
    assert listed(client)[0]["title"] == "Título nuevo"
    assert detail(client, note["id"])["text"] == "Texto nuevo\ncon salto."


@pytest.mark.parametrize("raw_title", ["", "   "])
def test_edit_with_empty_title_is_rejected_and_keeps_title_and_text(
    client, raw_title
):
    note = create_note_ok(client, "Lista de compras", "Texto original")["note"]

    response = edit_note(
        client, note["id"], title=raw_title, text="Otro texto"
    )

    assert response.status_code == 400, response.get_json()
    error = response.get_json()["error"]
    assert error["code"] == "NOTE_TITLE_REQUIRED"
    assert error["message"] == "el título es obligatorio"
    opened = detail(client, note["id"])
    assert opened["title"] == "Lista de compras"
    assert opened["text"] == "Texto original"


def test_edit_can_leave_the_text_empty(client):
    note = create_note_ok(client, "Con texto", "Algo escrito")["note"]

    response = edit_note(
        client, note["id"], title="Sin texto", text="   "
    )

    assert response.status_code == 200, response.get_json()
    assert response.get_json()["note"]["text"] == ""
    assert detail(client, note["id"])["text"] == ""


def test_edit_title_of_80_is_accepted_and_81_is_rejected(client):
    note = create_note_ok(client, "Original", "Texto")["note"]

    accepted = edit_note(
        client, note["id"], title="a" * 80, text="Texto"
    )
    assert accepted.status_code == 200, accepted.get_json()
    assert accepted.get_json()["note"]["title"] == "a" * 80

    before = detail(client, note["id"])
    rejected = edit_note(
        client, note["id"], title="b" * 81, text="Cambio"
    )

    assert rejected.status_code == 400, rejected.get_json()
    error = rejected.get_json()["error"]
    assert error["code"] == "NOTE_TITLE_TOO_LONG"
    assert error["message"] == "el máximo es 80 caracteres"
    assert detail(client, note["id"]) == before


def test_edit_text_of_2000_is_accepted_and_2001_is_rejected(client):
    text = ("a" * 9 + "\n") * 199 + "a" * 10
    assert len(text) == 2000
    note = create_note_ok(client, "Nota larga", "Corto")["note"]

    accepted = edit_note(client, note["id"], title="Nota larga", text=text)
    assert accepted.status_code == 200, accepted.get_json()
    assert accepted.get_json()["note"]["text"] == text

    before = detail(client, note["id"])
    too_long = text + "a"
    assert len(too_long) == 2001
    rejected = edit_note(
        client, note["id"], title="Otra", text=too_long
    )

    assert rejected.status_code == 400, rejected.get_json()
    error = rejected.get_json()["error"]
    assert error["code"] == "NOTE_TEXT_TOO_LONG"
    assert error["message"] == "el máximo es 2000 caracteres"
    assert detail(client, note["id"]) == before


def test_edit_normalizes_crlf_to_lf_and_counts_each_break_once(client):
    note = create_note_ok(client, "Medida", "Original")["note"]

    response = edit_note(
        client, note["id"], title="Medida", text="85 cm\r\nRevisar\rFin"
    )

    assert response.status_code == 200, response.get_json()
    stored = response.get_json()["note"]["text"]
    assert stored == "85 cm\nRevisar\nFin"
    assert "\r" not in stored


def test_edit_text_at_the_limit_with_crlf_is_accepted_and_2001_rejected(
    client,
):
    text = ("a" * 9 + "\n") * 199 + "a" * 10
    assert len(text) == 2000
    raw_text = text.replace("\n", "\r\n")
    assert len(raw_text) > 2000
    note = create_note_ok(client, "Nota larga", "Corto")["note"]

    accepted = edit_note(
        client, note["id"], title="Nota larga", text=raw_text
    )

    assert accepted.status_code == 200, accepted.get_json()
    stored = accepted.get_json()["note"]["text"]
    assert stored == text
    assert "\r" not in stored

    too_long = (text + "a").replace("\n", "\r\n")
    rejected = edit_note(
        client, note["id"], title="Nota larga", text=too_long
    )

    assert rejected.status_code == 400, rejected.get_json()
    error = rejected.get_json()["error"]
    assert error["code"] == "NOTE_TEXT_TOO_LONG"
    assert error["message"] == "el máximo es 2000 caracteres"


def test_edit_keeps_photos_thumbnail_created_at_and_list_position(client):
    first = create_note_ok(client, "Primera")["note"]
    middle = create_note_ok(
        client, "Segunda", "Texto", note_files(2)
    )["note"]
    third = create_note_ok(client, "Tercera")["note"]
    assert [row["id"] for row in listed(client)] == [
        third["id"],
        middle["id"],
        first["id"],
    ]

    detail_before = detail(client, middle["id"])
    rows_before = {row["id"]: row for row in listed(client)}

    response = edit_note(
        client,
        middle["id"],
        title="Segunda editada",
        text="Texto nuevo\ncon salto.",
    )

    assert response.status_code == 200, response.get_json()
    detail_after = detail(client, middle["id"])
    assert detail_after["photos"] == detail_before["photos"]
    assert detail_after["created_at"] == detail_before["created_at"]
    assert detail_after["title"] == "Segunda editada"

    rows_after = {row["id"]: row for row in listed(client)}
    assert [row["id"] for row in listed(client)] == [
        third["id"],
        middle["id"],
        first["id"],
    ]
    before = rows_before[middle["id"]]
    after = rows_after[middle["id"]]
    assert after["title"] == "Segunda editada"
    assert after["photo_count"] == before["photo_count"] == 2
    assert after["photo"] == before["photo"]
    assert after["created_at"] == before["created_at"]


def test_edit_does_not_add_remove_or_replace_photos(client, app):
    note = create_note_ok(client, "Con fotos", files=note_files(2))["note"]
    photos_before = detail(client, note["id"])["photos"]
    files_before = uploads_of(app)

    response = edit_note(
        client,
        note["id"],
        title="Con fotos editada",
        text="Nuevo texto",
        photos=[],
        file="no-es-un-archivo",
    )

    assert response.status_code == 200, response.get_json()
    assert response.get_json()["note"]["photos"] == photos_before
    assert detail(client, note["id"])["photos"] == photos_before
    assert uploads_of(app) == files_before


def test_edit_does_not_ask_for_confirmation_or_return_author(client):
    note = create_note_ok(client, "Original", "Texto")["note"]

    response = edit_note(
        client, note["id"], title="Nuevo", text="Otro texto"
    )

    assert response.status_code == 200, response.get_json()
    body = response.get_json()
    assert set(body) == {"note"}
    assert set(body["note"]) == {"id", "title", "text", "created_at", "photos"}


def test_edit_of_a_missing_note_returns_404(client):
    response = edit_note(client, 999, title="Otra", text="Otro")

    assert response.status_code == 404, response.get_json()
    error = response.get_json()["error"]
    assert error["code"] == "NOTE_NOT_FOUND"
    assert error["message"] == "no existe la nota"


# --- Sin reemplazo de foto ni autor ------------------------------------------


def test_there_is_no_route_to_replace_photos(client):
    note = create_note_ok(client, "Nota")["note"]

    replaced = client.put(
        f"/api/notes/{note['id']}/photos/1",
        data={"file": (BytesIO(make_image()), "otra.jpg")},
        content_type="multipart/form-data",
    )
    assert replaced.status_code == 404
    assert replaced.get_json()["error"]["code"] == "NOT_FOUND"

    assert detail(client, note["id"])["title"] == "Nota"


def test_responses_do_not_include_author_or_history(client):
    body = create_note_ok(client, "Nota", "Texto", note_files(1))

    assert set(body) == {"note", "photo_errors"}
    assert set(body["note"]) == {"id", "title", "text", "created_at", "photos"}
    assert set(body["note"]["photos"][0]) == {
        "id",
        "filename",
        "position",
        "url",
    }

    row = listed(client)[0]
    assert set(row) == {"id", "title", "created_at", "photo_count", "photo"}

    preview = client.get(f"/api/notes/{body['note']['id']}/deletion-preview")
    assert set(preview.get_json()) == {"counts"}
