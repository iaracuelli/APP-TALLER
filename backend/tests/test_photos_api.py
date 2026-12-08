"""Tests de las rutas de fotos (RF-18 a RF-25, RF-35)."""

from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image


def make_image(width=1200, height=900, color=(120, 80, 40)):
    buffer = BytesIO()
    Image.new("RGB", (width, height), color).save(buffer, format="JPEG")
    return buffer.getvalue()


def create_brand(client, name="Taller", brand_type="propia"):
    response = client.post("/api/brands", json={"name": name, "type": brand_type})
    assert response.status_code == 201, response.get_json()
    return response.get_json()["brand"]


def create_folder(client, name, *, brand_id=None, parent_id=None):
    payload = {"name": name}
    if brand_id is not None:
        payload["brand_id"] = brand_id
    if parent_id is not None:
        payload["parent_id"] = parent_id
    response = client.post("/api/folders", json=payload)
    assert response.status_code == 201, response.get_json()
    return response.get_json()["folder"]


def create_garment(client, name="Blusa", *, brand_name="Taller"):
    brand = create_brand(client, name=brand_name)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])
    response = client.post(
        "/api/garments", json={"name": name, "folder_id": folder["id"]}
    )
    assert response.status_code == 201, response.get_json()
    return brand, folder, response.get_json()["garment"]


def upload_photo(client, garment_id, data=None, filename="foto.jpg"):
    payload = make_image() if data is None else data
    return client.post(
        f"/api/garments/{garment_id}/photos",
        data={"file": (BytesIO(payload), filename)},
        content_type="multipart/form-data",
    )


def replace_photo(client, photo_id, data=None, filename="nueva.jpg"):
    payload = make_image(800, 600, (20, 90, 160)) if data is None else data
    return client.put(
        f"/api/photos/{photo_id}",
        data={"file": (BytesIO(payload), filename)},
        content_type="multipart/form-data",
    )


def open_garment(client, garment_id):
    response = client.get(f"/api/garments/{garment_id}")
    assert response.status_code == 200, response.get_json()
    return response.get_json()["garment"]


def uploaded_files(app):
    return {
        path.name
        for path in Path(app.config["UPLOAD_FOLDER"]).iterdir()
        if path.is_file()
    }


def test_bulk_deletion_reports_photo_files_that_could_not_be_removed(
    client, app, monkeypatch
):
    _, folder, garment = create_garment(client)
    uploaded = upload_photo(client, garment["id"])
    assert uploaded.status_code == 201, uploaded.get_json()
    filename = uploaded.get_json()["photo"]["filename"]

    # La fila se borra igual, pero la respuesta avisa qué archivo quedó.
    monkeypatch.setattr("backend.app._remove_photo_file", lambda _: False)

    response = client.delete(f"/api/folders/{folder['id']}?confirm=true")

    assert response.status_code == 200
    body = response.get_json()
    assert body["deleted"] is True
    assert body["photo_file_errors"] == [filename]
    assert client.get(f"/api/garments/{garment['id']}").status_code == 404
    assert filename in uploaded_files(app)


def test_upload_five_photos_and_reject_the_sixth_with_the_reason(client, app):
    _, _, garment = create_garment(client)

    uploaded = [upload_photo(client, garment["id"]) for _ in range(5)]

    assert [response.status_code for response in uploaded] == [201] * 5
    photos = open_garment(client, garment["id"])["photos"]
    assert len(photos) == 5
    assert [photo["position"] for photo in photos] == [1, 2, 3, 4, 5]
    assert {photo["filename"] for photo in photos} <= uploaded_files(app)

    sixth = upload_photo(client, garment["id"])

    assert sixth.status_code == 409
    assert sixth.get_json()["error"]["message"] == "el máximo es cinco"
    assert len(open_garment(client, garment["id"])["photos"]) == 5


@pytest.mark.parametrize(
    ("filename", "payload"),
    [
        ("ficha.pdf", b"%PDF-1.4\n% documento de prueba\n"),
        ("nota.txt", b"esto es texto, no una imagen\n"),
    ],
)
def test_non_image_files_are_rejected_with_the_reason(client, app, filename, payload):
    _, _, garment = create_garment(client)

    response = upload_photo(
        client, garment["id"], data=payload, filename=filename
    )

    assert response.status_code == 400
    assert "no es una imagen" in response.get_json()["error"]["message"]
    assert open_garment(client, garment["id"])["photos"] == []
    assert uploaded_files(app) == set()


def test_truncated_upload_leaves_no_row_nor_file_and_retry_works(client, app):
    _, _, garment = create_garment(client)
    complete = make_image(1600, 1200)
    truncated = complete[: len(complete) // 2]

    failed = upload_photo(
        client, garment["id"], data=truncated, filename="cortada.jpg"
    )

    assert failed.status_code == 400
    assert "no es una imagen" in failed.get_json()["error"]["message"]
    assert open_garment(client, garment["id"])["photos"] == []
    assert uploaded_files(app) == set()

    retry = upload_photo(client, garment["id"], data=complete, filename="completa.jpg")

    assert retry.status_code == 201
    photos = open_garment(client, garment["id"])["photos"]
    assert len(photos) == 1
    assert uploaded_files(app) == {photos[0]["filename"]}


def test_delete_photo_asks_for_confirmation_and_frees_a_slot(client, app):
    _, _, garment = create_garment(client)
    first = upload_photo(client, garment["id"]).get_json()["photo"]
    for _ in range(4):
        upload_photo(client, garment["id"])
    assert len(open_garment(client, garment["id"])["photos"]) == 5

    refused = client.delete(f"/api/photos/{first['id']}")

    assert refused.status_code == 409
    assert refused.get_json()["error"]["code"] == "CONFIRMATION_REQUIRED"
    assert first["filename"] in uploaded_files(app)
    assert len(open_garment(client, garment["id"])["photos"]) == 5

    deleted = client.delete(f"/api/photos/{first['id']}?confirm=true")

    assert deleted.status_code == 200
    assert deleted.get_json() == {"deleted": True}
    assert first["filename"] not in uploaded_files(app)
    assert len(open_garment(client, garment["id"])["photos"]) == 4

    # Eliminar libera un lugar: la prenda vuelve a aceptar una quinta foto.
    assert upload_photo(client, garment["id"]).status_code == 201
    assert len(open_garment(client, garment["id"])["photos"]) == 5
    assert upload_photo(client, garment["id"]).status_code == 409


def test_replacing_keeps_the_total_at_five_and_removes_the_old_file(client, app):
    _, _, garment = create_garment(client)
    first = upload_photo(client, garment["id"]).get_json()["photo"]
    for _ in range(4):
        upload_photo(client, garment["id"])

    response = replace_photo(client, first["id"])

    assert response.status_code == 200
    replaced = response.get_json()["photo"]
    assert replaced["id"] == first["id"]
    assert replaced["filename"] != first["filename"]
    photos = open_garment(client, garment["id"])["photos"]
    assert len(photos) == 5
    assert first["filename"] not in uploaded_files(app)
    assert replaced["filename"] in uploaded_files(app)

    # Reemplazar no suma al máximo: la sexta sigue rechazada.
    assert upload_photo(client, garment["id"]).status_code == 409


def test_replacing_with_an_invalid_file_keeps_the_old_photo(client, app):
    _, _, garment = create_garment(client)
    photo = upload_photo(client, garment["id"]).get_json()["photo"]

    response = replace_photo(
        client, photo["id"], data=b"%PDF-1.4\n", filename="ficha.pdf"
    )

    assert response.status_code == 400
    current = open_garment(client, garment["id"])["photos"]
    assert len(current) == 1
    assert current[0]["filename"] == photo["filename"]
    assert photo["filename"] in uploaded_files(app)


def test_uploaded_photo_is_served_compressed(client, app):
    _, _, garment = create_garment(client)
    upload_photo(client, garment["id"], data=make_image(3000, 2000))
    photo = open_garment(client, garment["id"])["photos"][0]

    response = client.get(f"/uploads/{photo['filename']}")

    assert response.status_code == 200
    with Image.open(BytesIO(response.data)) as image:
        assert max(image.size) == 1600


def test_viewer_serves_the_saved_compressed_photo_without_thumbnail(client, app):
    # Contrato del visor (RF-60): usa la misma URL de la API, que sirve el
    # archivo comprimido guardado, y no existe ninguna miniatura aparte.
    _, _, garment = create_garment(client)

    uploaded = upload_photo(client, garment["id"], data=make_image(3000, 2000))

    assert uploaded.status_code == 201, uploaded.get_json()
    photo = uploaded.get_json()["photo"]
    assert photo["url"] == f"/uploads/{photo['filename']}"

    response = client.get(photo["url"])
    stored = (Path(app.config["UPLOAD_FOLDER"]) / photo["filename"]).read_bytes()

    assert response.status_code == 200
    assert response.data == stored
    with Image.open(BytesIO(response.data)) as image:
        assert max(image.size) <= 1600
        assert max(image.size) == 1600
        assert image.size != (3000, 2000)
    assert "thumbnail" not in photo
    assert client.get(f"/api/photos/{photo['id']}/thumbnail").status_code == 404


def test_empty_upload_and_unknown_ids_are_rejected(client, app):
    _, _, garment = create_garment(client)

    empty = client.post(
        f"/api/garments/{garment['id']}/photos",
        data={},
        content_type="multipart/form-data",
    )

    assert empty.status_code == 400
    assert empty.get_json()["error"]["code"] == "PHOTO_REQUIRED"
    assert upload_photo(client, 999).status_code == 404
    assert client.put(
        "/api/photos/999",
        data={"file": (BytesIO(make_image()), "foto.jpg")},
        content_type="multipart/form-data",
    ).status_code == 404
    assert client.delete("/api/photos/999?confirm=true").status_code == 404


def test_deleting_a_garment_removes_its_photos_and_counts_them(client, app):
    brand, folder, garment = create_garment(client)
    for _ in range(2):
        upload_photo(client, garment["id"])
    filenames = {
        photo["filename"] for photo in open_garment(client, garment["id"])["photos"]
    }

    preview = client.get(f"/api/garments/{garment['id']}/deletion-preview")
    refused = client.delete(f"/api/garments/{garment['id']}")
    deleted = client.delete(f"/api/garments/{garment['id']}?confirm=true")

    assert preview.get_json()["counts"] == {
        "variants": 0,
        "photos": 2,
        "stock": 0,
    }
    assert refused.status_code == 409
    assert refused.get_json()["counts"]["photos"] == 2
    assert deleted.status_code == 200
    assert uploaded_files(app).isdisjoint(filenames)
    assert client.get(f"/api/garments/{garment['id']}").status_code == 404
    assert client.get(f"/api/folders/{folder['id']}").status_code == 200
    assert client.get(f"/api/brands/{brand['id']}/folders").status_code == 200


def test_folder_and_brand_deletion_count_and_delete_photos(client, app):
    brand, folder, garment = create_garment(client)
    for _ in range(3):
        upload_photo(client, garment["id"])
    filenames = {
        photo["filename"] for photo in open_garment(client, garment["id"])["photos"]
    }

    folder_preview = client.get(f"/api/folders/{folder['id']}/deletion-preview")
    brand_preview = client.get(f"/api/brands/{brand['id']}/deletion-preview")
    folder_deleted = client.delete(f"/api/folders/{folder['id']}?confirm=true")

    assert folder_preview.get_json()["counts"]["photos"] == 3
    assert brand_preview.get_json()["counts"]["photos"] == 3
    assert folder_deleted.status_code == 200
    assert uploaded_files(app).isdisjoint(filenames)
    assert client.get(f"/api/folders/{folder['id']}").status_code == 404
