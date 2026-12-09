"""Independencia de notas y fotos frente a la 001 y la 003 (RF-16, RF-39 a RF-41, RNF-3)."""

from io import BytesIO
from pathlib import Path

from PIL import Image

from backend.app import create_app
from backend.db import db


def make_image(width=600, height=400, color=(120, 80, 40)):
    buffer = BytesIO()
    Image.new("RGB", (width, height), color).save(buffer, format="JPEG")
    return buffer.getvalue()


def create_brand(client, name="Taller", brand_type="propia"):
    response = client.post("/api/brands", json={"name": name, "type": brand_type})
    assert response.status_code == 201, response.get_json()
    return response.get_json()["brand"]


def create_folder(client, name, *, brand_id):
    response = client.post("/api/folders", json={"name": name, "brand_id": brand_id})
    assert response.status_code == 201, response.get_json()
    return response.get_json()["folder"]


def create_garment(client, name, folder_id, **fields):
    response = client.post(
        "/api/garments", json={"name": name, "folder_id": folder_id, **fields}
    )
    assert response.status_code == 201, response.get_json()
    return response.get_json()["garment"]


def upload_garment_photo(client, garment_id, filename="prenda.jpg"):
    return client.post(
        f"/api/garments/{garment_id}/photos",
        data={"file": (BytesIO(make_image()), filename)},
        content_type="multipart/form-data",
    )


def create_variant(client, garment_id, name="Rojo"):
    response = client.post(
        f"/api/garments/{garment_id}/variants", json={"name": name}
    )
    assert response.status_code == 201, response.get_json()
    return response.get_json()["variant"]


def add_supply(client, name, quantity):
    response = client.post("/api/supplies", json={"name": name, "quantity": quantity})
    assert response.status_code == 201, response.get_json()
    return response.get_json()["supply"]


def toggle_supply(client, supply_id, bought=True):
    response = client.patch(
        f"/api/supplies/{supply_id}", json={"bought": bought}
    )
    assert response.status_code == 200, response.get_json()
    return response.get_json()["supply"]


def create_note(client, title="Nota", text=None, photos=0):
    data = {"title": title}
    if text is not None:
        data["text"] = text
    if photos:
        data["file"] = [
            (BytesIO(make_image(color=(20 * index % 255, 80, 40))), f"n-{index}.jpg")
            for index in range(1, photos + 1)
        ]
    response = client.post("/api/notes", data=data, content_type="multipart/form-data")
    assert response.status_code == 201, response.get_json()
    return response.get_json()["note"]


def detail(client, note_id):
    response = client.get(f"/api/notes/{note_id}")
    assert response.status_code == 200, response.get_json()
    return response.get_json()["note"]


def uploads_of(app):
    return sorted(
        path.name
        for path in Path(app.config["UPLOAD_FOLDER"]).iterdir()
        if path.is_file()
    )


def setup_garment(client, name="Blusa"):
    brand = create_brand(client)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])
    garment = create_garment(client, name, folder["id"], talles=[90])
    return brand, folder, garment


def test_note_photos_do_not_use_the_garment_quota_or_counts(client):
    brand, folder, garment = setup_garment(client)
    for index in range(1, 6):
        response = upload_garment_photo(client, garment["id"], f"prenda-{index}.jpg")
        assert response.status_code == 201, response.get_json()
    note = create_note(client, "Nota con cinco", photos=5)
    assert len(note["photos"]) == 5

    sixth = upload_garment_photo(client, garment["id"], "sexta.jpg")

    assert sixth.status_code == 409, sixth.get_json()
    assert sixth.get_json()["error"]["code"] == "PHOTO_LIMIT"
    assert len(detail(client, note["id"])["photos"]) == 5

    preview = client.get(f"/api/brands/{brand['id']}/deletion-preview")

    assert preview.status_code == 200, preview.get_json()
    assert preview.get_json()["counts"]["photos"] == 5


def test_deleting_a_brand_keeps_the_notes_and_their_photos(client, app):
    brand, folder, garment = setup_garment(client)
    upload_garment_photo(client, garment["id"])
    note = create_note(client, "Proveedor", "Pedir muestra.", photos=2)
    before = detail(client, note["id"])
    note_files = {photo["filename"] for photo in before["photos"]}
    assert note_files <= set(uploads_of(app))

    response = client.delete(f"/api/brands/{brand['id']}?confirm=true")

    assert response.status_code == 200, response.get_json()
    assert client.get(f"/api/brands/{brand['id']}").status_code == 404
    assert detail(client, note["id"]) == before
    assert set(uploads_of(app)) == note_files


def test_deleting_a_folder_with_a_garment_and_photo_keeps_notes_and_photos(
    client, app
):
    brand = create_brand(client)
    folder = create_folder(client, "Con prenda", brand_id=brand["id"])
    garment = create_garment(client, "Blusa", folder["id"], talles=[90])
    garment_photo = upload_garment_photo(client, garment["id"])
    assert garment_photo.status_code == 201, garment_photo.get_json()
    note = create_note(client, "Molde", "Guardar el molde.", photos=2)
    before = detail(client, note["id"])
    note_files = {photo["filename"] for photo in before["photos"]}
    assert note_files <= set(uploads_of(app))

    response = client.delete(f"/api/folders/{folder['id']}?confirm=true")

    assert response.status_code == 200, response.get_json()
    assert client.get(f"/api/folders/{folder['id']}").status_code == 404
    assert detail(client, note["id"]) == before
    assert set(uploads_of(app)) == note_files


def test_deleting_a_garment_keeps_the_notes_and_their_photos(client, app):
    brand, folder, garment = setup_garment(client)
    upload_garment_photo(client, garment["id"])
    note = create_note(client, "Idea", "Guardar el molde.", photos=1)
    before = detail(client, note["id"])

    response = client.delete(f"/api/garments/{garment['id']}?confirm=true")

    assert response.status_code == 200, response.get_json()
    assert detail(client, note["id"]) == before


def test_deleting_a_variant_keeps_the_notes(client):
    brand, folder, garment = setup_garment(client)
    variant = create_variant(client, garment["id"])
    note = create_note(client, "Nota", photos=1)
    before = detail(client, note["id"])

    response = client.delete(f"/api/variants/{variant['id']}?confirm=true")

    assert response.status_code == 200, response.get_json()
    assert detail(client, note["id"]) == before


def test_archiving_and_unarchiving_a_garment_keeps_the_notes(client):
    brand, folder, garment = setup_garment(client)
    note = create_note(client, "Nota", "Texto con\nsalto.", photos=1)
    before = detail(client, note["id"])

    archived = client.post(f"/api/garments/{garment['id']}/archive")
    assert archived.status_code == 200, archived.get_json()
    assert detail(client, note["id"]) == before

    unarchived = client.post(f"/api/garments/{garment['id']}/unarchive")
    assert unarchived.status_code == 200, unarchived.get_json()
    assert detail(client, note["id"]) == before


def test_creating_notes_does_not_change_stock_counts_or_totals(client):
    brand, folder, garment = setup_garment(client)
    saved = client.put(
        f"/api/garments/{garment['id']}/stock",
        json={"variant_id": None, "talle": 90, "cantidad": 5},
    )
    assert saved.status_code == 200, saved.get_json()

    def snapshot():
        return {
            "brands": client.get("/api/brands").get_json(),
            "folder": client.get(f"/api/folders/{folder['id']}").get_json(),
            "garment": client.get(f"/api/garments/{garment['id']}").get_json(),
            "brand_preview": client.get(
                f"/api/brands/{brand['id']}/deletion-preview"
            ).get_json(),
            "folder_preview": client.get(
                f"/api/folders/{folder['id']}/deletion-preview"
            ).get_json(),
            "garment_preview": client.get(
                f"/api/garments/{garment['id']}/deletion-preview"
            ).get_json(),
            "archived": client.get("/api/archived").get_json(),
        }

    before = snapshot()

    note = create_note(client, "Nota", "Texto", photos=2)
    create_note(client, "Otra nota")

    assert snapshot() == before

    client.delete(f"/api/notes/{note['id']}/photos/{note['photos'][0]['id']}"
                  "?confirm=true")
    assert snapshot() == before


def test_notes_do_not_appear_in_search_or_add_filters(client):
    brand, folder, garment = setup_garment(client, "Blusa")
    create_note(client, "Vestido de fiesta", "Comprar tul.")

    response = client.get("/api/search?q=vestido")

    assert response.status_code == 200, response.get_json()
    body = response.get_json()
    assert body["total"] == 0
    assert body["results"] == []
    assert "notes" not in body["filters"]
    assert "supplies" not in body["filters"]

    blouse = client.get("/api/search?q=blusa")
    assert blouse.get_json()["total"] == 1
    assert blouse.get_json()["results"][0]["garment"]["id"] == garment["id"]


def test_updating_the_app_keeps_notes_with_and_without_photos(tmp_path):
    config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / 'keep.db').as_posix()}",
        "UPLOAD_FOLDER": str(tmp_path / "uploads"),
    }
    first_app = create_app(config)
    try:
        with first_app.test_client() as client:
            add_supply(client, "Elástico", "2 metros")
            bought_supply = add_supply(client, "Botones", "3 botones")
            toggle_supply(client, bought_supply["id"], True)
            supplies_before = client.get("/api/supplies").get_json()
            with_photo = create_note(
                client, "Proveedor", "Pedir muestra.", photos=2
            )
            without_photo = create_note(client, "Solo título")
            before = detail(client, with_photo["id"])
            files = uploads_of(first_app)
            assert len(files) == 2
    finally:
        with first_app.app_context():
            db.session.remove()
            db.engine.dispose()

    second_app = create_app(config)
    try:
        with second_app.test_client() as client:
            supplies = client.get("/api/supplies").get_json()
            assert supplies == supplies_before
            assert supplies["counts"] == {"pending": 1, "bought": 1}
            assert [
                (row["name"], row["quantity"], row["bought"])
                for row in supplies["supplies"]
            ] == [
                ("Elástico", "2 metros", False),
                ("Botones", "3 botones", True),
            ]

            rows = client.get("/api/notes").get_json()["notes"]
            assert [row["id"] for row in rows] == [
                without_photo["id"],
                with_photo["id"],
            ]
            assert rows[1]["photo_count"] == 2
            assert rows[0]["photo"] is None
            assert detail(client, with_photo["id"]) == before
        assert uploads_of(second_app) == files
    finally:
        for application in (first_app, second_app):
            with application.app_context():
                db.session.remove()
                db.engine.dispose()
