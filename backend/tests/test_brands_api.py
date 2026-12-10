from pathlib import Path

import pytest

from backend.db import db
from backend.models import Photo, Stock, Variant


def create_brand(client, name, brand_type="propia"):
    response = client.post("/api/brands", json={"name": name, "type": brand_type})
    assert response.status_code == 201
    return response.get_json()["brand"]


def create_folder(client, name, *, brand_id):
    response = client.post(
        "/api/folders", json={"name": name, "brand_id": brand_id}
    )
    assert response.status_code == 201, response.get_json()
    return response.get_json()["folder"]


def create_garment(client, name, folder_id, *, talles=()):
    response = client.post(
        "/api/garments",
        json={"name": name, "folder_id": folder_id, "talles": list(talles)},
    )
    assert response.status_code == 201, response.get_json()
    return response.get_json()["garment"]


def save_stock(client, garment_id, *, talle, cantidad):
    response = client.put(
        f"/api/garments/{garment_id}/stock",
        json={"variant_id": None, "talle": talle, "cantidad": cantidad},
    )
    assert response.status_code == 200, response.get_json()
    return response.get_json()


def seed_variant(app, garment_id, name, *, filename=None):
    with app.app_context():
        variant = Variant(garment_id=garment_id, name=name, name_key=name.lower())
        db.session.add(variant)
        db.session.flush()
        if filename is not None:
            (Path(app.config["UPLOAD_FOLDER"]) / filename).write_bytes(b"foto")
            db.session.add(
                Photo(
                    garment_id=None,
                    variant_id=variant.id,
                    filename=filename,
                    position=1,
                )
            )
        db.session.commit()


def seed_garment_photo(app, garment_id, filename):
    with app.app_context():
        (Path(app.config["UPLOAD_FOLDER"]) / filename).write_bytes(b"foto")
        db.session.add(
            Photo(
                garment_id=garment_id,
                variant_id=None,
                filename=filename,
                position=1,
            )
        )
        db.session.commit()


def test_create_own_and_third_party_brands(client):
    own = client.post("/api/brands", json={"name": " Taller ", "type": "propia"})
    third = client.post(
        "/api/brands", json={"name": "Ñandú Béis 100 %", "type": "terceros"}
    )

    assert own.status_code == 201
    assert own.get_json()["brand"]["name"] == "Taller"
    assert own.get_json()["brand"]["type"] == "propia"
    assert third.status_code == 201
    assert third.get_json()["brand"]["name"] == "Ñandú Béis 100 %"
    assert third.get_json()["brand"]["type"] == "terceros"


def test_list_brands_shows_name_and_type(client):
    create_brand(client, "Taller", "propia")
    create_brand(client, "Ñandú Béis 100 %", "terceros")

    response = client.get("/api/brands")

    assert response.status_code == 200
    assert response.get_json()["brands"] == [
        {"id": 1, "name": "Taller", "type": "propia"},
        {"id": 2, "name": "Ñandú Béis 100 %", "type": "terceros"},
    ]


@pytest.mark.parametrize("name", ["", "   "])
def test_create_brand_without_name_is_rejected(client, name):
    response = client.post("/api/brands", json={"name": name, "type": "propia"})

    assert response.status_code == 400
    assert response.get_json()["error"] == {
        "code": "NAME_REQUIRED",
        "message": "el nombre es obligatorio",
    }
    assert client.get("/api/brands").get_json()["brands"] == []


def test_create_brand_with_duplicate_name_in_other_case_is_rejected(client):
    create_brand(client, "Vestidos")

    response = client.post("/api/brands", json={"name": "vestidos", "type": "terceros"})

    assert response.status_code == 409
    assert response.get_json()["error"]["message"] == (
        "ya existe una marca con ese nombre"
    )


def test_bebe_and_bebe_without_accent_can_coexist(client):
    create_brand(client, "Bebé")
    create_brand(client, "Bebe")

    names = [brand["name"] for brand in client.get("/api/brands").get_json()["brands"]]
    assert names == ["Bebé", "Bebe"]


def test_create_brand_accepts_80_characters_and_rejects_81(client):
    name80 = "a" * 80
    create_brand(client, name80)

    response = client.post("/api/brands", json={"name": "b" * 81, "type": "propia"})

    assert response.status_code == 400
    assert "80" in response.get_json()["error"]["message"]


def test_create_brand_with_invalid_type_is_rejected(client):
    response = client.post("/api/brands", json={"name": "Otra", "type": "ajena"})

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "INVALID_BRAND_TYPE"


@pytest.mark.parametrize("name", ["", "   "])
def test_rename_brand_without_name_is_rejected(client, name):
    brand = create_brand(client, "Taller")

    response = client.patch(f"/api/brands/{brand['id']}", json={"name": name})

    assert response.status_code == 400
    assert response.get_json()["error"] == {
        "code": "NAME_REQUIRED",
        "message": "el nombre es obligatorio",
    }
    assert client.get("/api/brands").get_json()["brands"][0]["name"] == "Taller"


def test_rename_brand_keeps_its_type(client):
    brand = create_brand(client, "Bebé", "terceros")

    response = client.patch(
        f"/api/brands/{brand['id']}", json={"name": " Bebé Importado "}
    )

    assert response.status_code == 200
    renamed = response.get_json()["brand"]
    assert renamed["name"] == "Bebé Importado"
    assert renamed["type"] == "terceros"

    ignored = client.patch(
        f"/api/brands/{brand['id']}",
        json={"name": "Bebé Importado 2", "type": "propia"},
    )
    assert ignored.get_json()["brand"]["type"] == "terceros"


def test_rename_brand_rejects_duplicate_in_other_case(client):
    create_brand(client, "Vestidos")
    other = create_brand(client, "Bebé")

    response = client.patch(f"/api/brands/{other['id']}", json={"name": "vestidos"})

    assert response.status_code == 409
    assert response.get_json()["error"]["code"] == "DUPLICATE_NAME"


def test_rename_brand_allows_changing_only_the_case_of_its_own_name(client):
    brand = create_brand(client, "Vestidos")

    response = client.patch(f"/api/brands/{brand['id']}", json={"name": "vestidos"})

    assert response.status_code == 200
    assert response.get_json()["brand"]["name"] == "vestidos"


def test_rename_unknown_brand_returns_404(client):
    response = client.patch("/api/brands/99", json={"name": "Nueva"})

    assert response.status_code == 404
    assert response.get_json()["error"]["code"] == "BRAND_NOT_FOUND"


def test_deletion_preview_returns_counts_without_deleting(client):
    brand = create_brand(client, "Taller")

    response = client.get(f"/api/brands/{brand['id']}/deletion-preview")

    assert response.status_code == 200
    assert response.get_json()["counts"] == {
        "folders": 0,
        "garments": 0,
        "variants": 0,
        "photos": 0,
        "stock": 0,
    }
    assert client.get("/api/brands").get_json()["brands"][0]["id"] == brand["id"]


def test_delete_brand_without_confirmation_returns_counts_and_keeps_it(client):
    brand = create_brand(client, "Taller")

    response = client.delete(f"/api/brands/{brand['id']}")

    assert response.status_code == 409
    body = response.get_json()
    assert body["error"]["code"] == "CONFIRMATION_REQUIRED"
    assert body["counts"] == {
        "folders": 0,
        "garments": 0,
        "variants": 0,
        "photos": 0,
        "stock": 0,
    }
    assert len(client.get("/api/brands").get_json()["brands"]) == 1


def test_delete_empty_brand_with_confirmation(client):
    brand = create_brand(client, "Taller")

    response = client.delete(f"/api/brands/{brand['id']}?confirm=true")

    assert response.status_code == 200
    assert response.get_json() == {"deleted": True}
    assert client.get("/api/brands").get_json()["brands"] == []


def test_delete_unknown_brand_returns_404(client):
    response = client.delete("/api/brands/99?confirm=true")

    assert response.status_code == 404
    assert response.get_json()["error"]["code"] == "BRAND_NOT_FOUND"


def test_brand_deletion_counts_stock_including_archived_and_excludes_sets(
    client, app
):
    brand = create_brand(client, "Taller")
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])
    active = create_garment(client, "Blusa", folder["id"], talles=(90,))
    save_stock(client, active["id"], talle=90, cantidad=3)
    archived = create_garment(client, "Vestido", folder["id"], talles=(90,))
    save_stock(client, archived["id"], talle=90, cantidad=4)
    assert client.post(f"/api/garments/{archived['id']}/archive").status_code == 200
    conjunto = client.post(
        "/api/sets",
        json={
            "name": "Look",
            "folder_id": folder["id"],
            "piece_ids": [active["id"]],
        },
    )
    assert conjunto.status_code == 201, conjunto.get_json()

    preview = client.get(f"/api/brands/{brand['id']}/deletion-preview")
    refused = client.delete(f"/api/brands/{brand['id']}")

    assert preview.get_json()["counts"] == {
        "folders": 1,
        "garments": 3,
        "variants": 0,
        "photos": 0,
        "stock": 7,
    }
    assert refused.status_code == 409
    assert refused.get_json()["counts"]["stock"] == 7
    assert len(client.get("/api/brands").get_json()["brands"]) == 1

    deleted = client.delete(f"/api/brands/{brand['id']}?confirm=true")

    assert deleted.status_code == 200
    assert client.get("/api/brands").get_json()["brands"] == []
    with app.app_context():
        assert Stock.query.count() == 0


def test_brand_responses_do_not_expose_author_or_history(client):
    created = create_brand(client, "Taller")
    listed = client.get("/api/brands").get_json()["brands"][0]
    renamed = client.patch(
        f"/api/brands/{created['id']}", json={"name": "Taller Nuevo"}
    ).get_json()["brand"]

    for brand in (created, listed, renamed):
        assert set(brand) == {"id", "name", "type"}
        assert "author" not in brand
        assert "history" not in brand


def test_brand_deletion_counts_ignored_variants_as_photos_only(client, app):
    brand = create_brand(client, "Terceros", "terceros")
    folder = create_folder(client, "Ajenos", brand_id=brand["id"])
    garment = create_garment(client, "Blusa", folder["id"])
    seed_variant(app, garment["id"], "Rojo", filename="rojo.jpg")
    seed_variant(app, garment["id"], "Azul")
    seed_garment_photo(app, garment["id"], "una.jpg")
    seed_garment_photo(app, garment["id"], "dos.jpg")

    preview = client.get(f"/api/brands/{brand['id']}/deletion-preview")
    refused = client.delete(f"/api/brands/{brand['id']}")

    expected = {
        "folders": 1,
        "garments": 1,
        "variants": 0,
        "photos": 3,
        "stock": 0,
    }
    assert preview.status_code == 200
    assert preview.get_json()["counts"] == expected
    assert refused.status_code == 409
    assert refused.get_json()["counts"] == expected
    with app.app_context():
        assert Variant.query.count() == 2
        assert Photo.query.count() == 3

    deleted = client.delete(f"/api/brands/{brand['id']}?confirm=true")

    assert deleted.status_code == 200
    with app.app_context():
        assert Variant.query.count() == 0
        assert Photo.query.count() == 0
    assert set(Path(app.config["UPLOAD_FOLDER"]).iterdir()) == set()
    assert client.get("/api/brands").get_json()["brands"] == []
