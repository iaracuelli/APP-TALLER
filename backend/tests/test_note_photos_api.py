"""Tests de las fotos de nota: cupo, compresión y errores de subida (RF-26 a RF-32, RNF-4)."""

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
    data = {"title": title}
    if text is not None:
        data["text"] = text
    if files:
        data["file"] = files
    return client.post("/api/notes", data=data, content_type="multipart/form-data")


def create_note_ok(client, title="Nota", text=None, files=None):
    response = create_note(client, title, text, files)
    assert response.status_code == 201, response.get_json()
    return response.get_json()


def add_photo(client, note_id, data=None, filename="foto.jpg"):
    payload = make_image() if data is None else data
    return client.post(
        f"/api/notes/{note_id}/photos",
        data={"file": (BytesIO(payload), filename)},
        content_type="multipart/form-data",
    )


def detail(client, note_id):
    response = client.get(f"/api/notes/{note_id}")
    assert response.status_code == 200, response.get_json()
    return response.get_json()["note"]


def uploads_of(app):
    return sorted(
        path
        for path in Path(app.config["UPLOAD_FOLDER"]).iterdir()
        if path.is_file()
    )


# --- Cupo de cinco -----------------------------------------------------------


def test_create_note_with_five_photos(client):
    body = create_note_ok(client, "Cinco fotos", files=note_files(5))

    photos = body["note"]["photos"]
    assert [photo["position"] for photo in photos] == [1, 2, 3, 4, 5]
    assert body["photo_errors"] == []


def test_sixth_photo_at_creation_is_reported_but_the_note_is_created(client, app):
    body = create_note_ok(
        client, "Seis fotos", "Texto", note_files(6)
    )

    assert body["note"]["title"] == "Seis fotos"
    assert body["note"]["text"] == "Texto"
    assert len(body["note"]["photos"]) == 5
    assert [photo["position"] for photo in body["note"]["photos"]] == [
        1,
        2,
        3,
        4,
        5,
    ]
    assert body["photo_errors"] == [
        {
            "filename": "foto-6.jpg",
            "code": "PHOTO_LIMIT",
            "message": "el máximo es cinco",
        }
    ]
    assert len(detail(client, body["note"]["id"])["photos"]) == 5
    assert len(uploads_of(app)) == 5


def test_sixth_photo_on_an_existing_note_is_rejected(client, app):
    note = create_note_ok(client, "Cinco fotos", files=note_files(5))["note"]
    files = uploads_of(app)

    response = add_photo(client, note["id"], filename="sexta.jpg")

    assert response.status_code == 409, response.get_json()
    error = response.get_json()["error"]
    assert error["code"] == "PHOTO_LIMIT"
    assert error["message"] == "el máximo es cinco"
    assert len(detail(client, note["id"])["photos"]) == 5
    assert uploads_of(app) == files


def test_adding_a_photo_uses_the_next_position(client):
    note = create_note_ok(client, "Dos fotos", files=note_files(2))["note"]

    response = add_photo(client, note["id"], filename="tercera.jpg")

    assert response.status_code == 201, response.get_json()
    assert response.get_json()["photo"]["position"] == 3
    assert [photo["position"] for photo in detail(client, note["id"])["photos"]] == [
        1,
        2,
        3,
    ]


# --- Quitar fotos ------------------------------------------------------------


def test_removing_a_middle_photo_keeps_the_order_and_frees_a_place(client, app):
    body = create_note_ok(
        client, "Tres fotos", "No se toca", note_files(3)
    )
    note = body["note"]
    first, middle, last = note["photos"]
    files = uploads_of(app)

    refused = client.delete(f"/api/notes/{note['id']}/photos/{middle['id']}")

    assert refused.status_code == 409, refused.get_json()
    assert refused.get_json()["error"]["code"] == "CONFIRMATION_REQUIRED"
    assert len(detail(client, note["id"])["photos"]) == 3
    assert uploads_of(app) == files

    removed = client.delete(
        f"/api/notes/{note['id']}/photos/{middle['id']}?confirm=true"
    )

    assert removed.status_code == 200, removed.get_json()
    assert removed.get_json() == {"deleted": True}

    opened = detail(client, note["id"])
    assert opened["title"] == "Tres fotos"
    assert opened["text"] == "No se toca"
    assert [photo["id"] for photo in opened["photos"]] == [first["id"], last["id"]]
    assert [photo["position"] for photo in opened["photos"]] == [1, 3]
    assert len(uploads_of(app)) == 2

    added = add_photo(client, note["id"], filename="nueva.jpg")
    assert added.status_code == 201, added.get_json()
    assert [photo["id"] for photo in detail(client, note["id"])["photos"]] == [
        first["id"],
        last["id"],
        added.get_json()["photo"]["id"],
    ]


def test_removing_the_only_photo_leaves_the_note_without_a_strip(client):
    note = create_note_ok(client, "Una foto", files=note_files(1))["note"]
    photo = note["photos"][0]

    removed = client.delete(
        f"/api/notes/{note['id']}/photos/{photo['id']}?confirm=true"
    )

    assert removed.status_code == 200, removed.get_json()
    assert detail(client, note["id"])["photos"] == []
    assert client.get("/api/notes").get_json()["notes"][0]["photo"] is None

    added = add_photo(client, note["id"])
    assert added.status_code == 201, added.get_json()


def test_removing_a_photo_of_another_note_returns_404(client):
    first = create_note_ok(client, "Primera", files=note_files(1))["note"]
    second = create_note_ok(client, "Segunda")["note"]

    response = client.delete(
        f"/api/notes/{second['id']}/photos/{first['photos'][0]['id']}?confirm=true"
    )

    assert response.status_code == 404, response.get_json()
    assert response.get_json()["error"]["code"] == "NOTE_PHOTO_NOT_FOUND"
    assert len(detail(client, first["id"])["photos"]) == 1


def test_removing_a_missing_photo_returns_404(client):
    note = create_note_ok(client, "Nota")["note"]

    response = client.delete(f"/api/notes/{note['id']}/photos/999?confirm=true")

    assert response.status_code == 404
    assert response.get_json()["error"]["code"] == "NOTE_PHOTO_NOT_FOUND"


def test_removing_a_photo_reports_a_file_that_could_not_be_deleted(
    client, app, monkeypatch
):
    note = create_note_ok(client, "Nota", files=note_files(1))["note"]
    photo = note["photos"][0]
    monkeypatch.setattr("backend.app._remove_photo_file", lambda _: False)

    response = client.delete(
        f"/api/notes/{note['id']}/photos/{photo['id']}?confirm=true"
    )

    assert response.status_code == 200, response.get_json()
    assert response.get_json() == {
        "deleted": True,
        "photo_file_errors": [photo["filename"]],
    }
    assert detail(client, note["id"])["photos"] == []


# --- Compresión y almacenamiento --------------------------------------------


def test_photos_are_compressed_to_1600_without_enlarging_and_keep_the_original(
    client, app, tmp_path
):
    source = tmp_path / "celular.jpg"
    source.write_bytes(make_image(3000, 2000))
    original_size = source.stat().st_size

    with source.open("rb") as handle:
        response = client.post(
            "/api/notes",
            data={"title": "Del celular", "file": (handle, "celular.jpg")},
            content_type="multipart/form-data",
        )

    assert response.status_code == 201, response.get_json()
    big_filename = response.get_json()["note"]["photos"][0]["filename"]
    small = make_image(800, 600, (20, 90, 160))
    added = add_photo(client, response.get_json()["note"]["id"], small, "chica.jpg")
    assert added.status_code == 201, added.get_json()
    small_filename = added.get_json()["photo"]["filename"]

    saved = uploads_of(app)
    assert len(saved) == 2

    with Image.open(Path(app.config["UPLOAD_FOLDER"]) / big_filename) as image:
        assert max(image.size) == 1600
        assert image.size == (1600, 1067)
    with Image.open(Path(app.config["UPLOAD_FOLDER"]) / small_filename) as image:
        assert image.size == (800, 600)

    assert source.stat().st_size == original_size
    with Image.open(source) as image:
        assert image.size == (3000, 2000)


def test_one_file_per_photo_and_the_same_url_in_list_and_detail(client, app):
    body = create_note_ok(client, "Tres", files=note_files(3))
    note = body["note"]

    saved = uploads_of(app)
    assert len(saved) == 3

    row = client.get("/api/notes").get_json()["notes"][0]
    opened = detail(client, note["id"])

    assert row["photo"]["url"] == opened["photos"][0]["url"]
    assert {photo["url"] for photo in opened["photos"]} == {
        f"/uploads/{path.name}" for path in saved
    }
    assert len(set(uploads_of(app))) == 3


# --- Errores de subida -------------------------------------------------------


@pytest.mark.parametrize(
    ("payload", "filename"),
    [
        (b"%PDF-1.4\n", "ficha.pdf"),
        (b"texto plano", "nota.txt"),
    ],
)
def test_a_file_that_is_not_an_image_is_rejected(client, app, payload, filename):
    note = create_note_ok(client, "Nota")["note"]

    response = add_photo(client, note["id"], payload, filename)

    assert response.status_code == 400, response.get_json()
    error = response.get_json()["error"]
    assert error["code"] == "INVALID_IMAGE"
    assert error["message"] == "el archivo no es una imagen"
    assert detail(client, note["id"])["photos"] == []
    assert uploads_of(app) == []


def test_a_cut_upload_leaves_no_partial_photo_and_can_be_retried(client, app):
    payload = make_image(1200, 900)
    cut = payload[: len(payload) // 2]
    note = create_note_ok(client, "Nota")["note"]

    failed = add_photo(client, note["id"], cut, "cortada.jpg")

    assert failed.status_code == 400, failed.get_json()
    assert failed.get_json()["error"]["code"] == "INVALID_IMAGE"
    assert detail(client, note["id"])["photos"] == []
    assert uploads_of(app) == []

    retried = add_photo(client, note["id"], payload, "completa.jpg")

    assert retried.status_code == 201, retried.get_json()
    assert len(detail(client, note["id"])["photos"]) == 1
    assert len(uploads_of(app)) == 1


def test_a_failed_photo_on_creation_keeps_the_title_text_and_valid_photos(
    client, app
):
    response = create_note(
        client,
        "Con una fallida",
        "Este texto no se pierde.",
        note_files(1) + [(BytesIO(b"%PDF-1.4\n"), "ficha.pdf")],
    )

    assert response.status_code == 201, response.get_json()
    body = response.get_json()
    assert body["note"]["title"] == "Con una fallida"
    assert body["note"]["text"] == "Este texto no se pierde."
    assert len(body["note"]["photos"]) == 1
    assert body["photo_errors"] == [
        {
            "filename": "ficha.pdf",
            "code": "INVALID_IMAGE",
            "message": "el archivo no es una imagen",
        }
    ]
    assert len(uploads_of(app)) == 1


def test_a_cut_photo_on_creation_does_not_lose_the_note(client, app):
    payload = make_image(1200, 900)
    response = create_note(
        client,
        "Nota con corte",
        "Texto conservado",
        [(BytesIO(payload[: len(payload) // 2]), "cortada.jpg")],
    )

    assert response.status_code == 201, response.get_json()
    body = response.get_json()
    assert body["note"]["title"] == "Nota con corte"
    assert body["note"]["text"] == "Texto conservado"
    assert body["note"]["photos"] == []
    assert body["photo_errors"][0]["code"] == "INVALID_IMAGE"
    assert uploads_of(app) == []


def test_adding_without_a_file_returns_photo_required(client):
    note = create_note_ok(client, "Nota")["note"]

    response = client.post(
        f"/api/notes/{note['id']}/photos",
        data={},
        content_type="multipart/form-data",
    )

    assert response.status_code == 400, response.get_json()
    error = response.get_json()["error"]
    assert error["code"] == "PHOTO_REQUIRED"
    assert error["message"] == "falta la foto para subir"


def test_adding_a_photo_to_a_missing_note_returns_404(client):
    response = add_photo(client, 999)

    assert response.status_code == 404, response.get_json()
    assert response.get_json()["error"]["code"] == "NOTE_NOT_FOUND"
