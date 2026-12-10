"""Tests de las rutas de carpetas (RF-5 a RF-14)."""

from pathlib import Path

import pytest

from backend.db import db
from backend.models import Photo, Stock, Variant

EMPTY_COUNTS = {
    "folders": 0,
    "garments": 0,
    "variants": 0,
    "photos": 0,
    "stock": 0,
}


def create_brand(client, name="Taller", brand_type="propia"):
    response = client.post("/api/brands", json={"name": name, "type": brand_type})
    assert response.status_code == 201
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


def open_folder(client, folder_id):
    response = client.get(f"/api/folders/{folder_id}")
    assert response.status_code == 200, response.get_json()
    return response.get_json()


def open_brand(client, brand_id):
    response = client.get(f"/api/brands/{brand_id}/folders")
    assert response.status_code == 200, response.get_json()
    return response.get_json()


def names(items):
    return [item["name"] for item in items]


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


def test_create_folder_inside_a_brand_and_inside_another_folder(client):
    brand = create_brand(client)

    root = create_folder(client, "Vestidos", brand_id=brand["id"])
    child = create_folder(client, "Largos", parent_id=root["id"])

    assert root["brand_id"] == brand["id"]
    assert root["parent_id"] is None
    assert child["brand_id"] == brand["id"]
    assert child["parent_id"] == root["id"]


@pytest.mark.parametrize("name", ["", "   "])
def test_create_folder_without_name_is_rejected(client, name):
    brand = create_brand(client)

    response = client.post(
        "/api/folders", json={"name": name, "brand_id": brand["id"]}
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == {
        "code": "NAME_REQUIRED",
        "message": "el nombre es obligatorio",
    }


def test_create_folder_with_repeated_name_in_same_place_is_rejected(client):
    brand = create_brand(client)
    create_folder(client, "Vestidos", brand_id=brand["id"])

    response = client.post(
        "/api/folders", json={"name": "vestidos", "brand_id": brand["id"]}
    )

    assert response.status_code == 409
    assert response.get_json()["error"]["message"] == (
        "ya existe una carpeta con ese nombre"
    )


def test_same_folder_name_in_another_branch_is_accepted(client):
    brand = create_brand(client)
    first = create_folder(client, "Vestidos", brand_id=brand["id"])
    second = create_folder(client, "Bebés", brand_id=brand["id"])

    create_folder(client, "Largos", parent_id=first["id"])
    other = create_folder(client, "Largos", parent_id=second["id"])

    assert open_folder(client, first["id"])["subfolders"][0]["name"] == "Largos"
    assert open_folder(client, second["id"])["subfolders"][0]["name"] == "Largos"
    assert other["parent_id"] == second["id"]


def test_rename_folder_keeps_its_content_and_trims_the_name(client):
    brand = create_brand(client)
    root = create_folder(client, "Vestidos", brand_id=brand["id"])
    child = create_folder(client, "Largos", parent_id=root["id"])
    create_folder(client, "Verano", parent_id=child["id"])

    response = client.patch(
        f"/api/folders/{root['id']}", json={"name": "  Vestidos de fiesta  "}
    )

    assert response.status_code == 200
    assert response.get_json()["folder"]["name"] == "Vestidos de fiesta"
    reopened = open_folder(client, root["id"])
    assert names(reopened["subfolders"]) == ["Largos"]
    assert open_folder(client, child["id"])["path"] == [
        "Taller",
        "Vestidos de fiesta",
        "Largos",
    ]


@pytest.mark.parametrize("name", ["", "   "])
def test_rename_folder_without_name_is_rejected(client, name):
    brand = create_brand(client)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])

    response = client.patch(f"/api/folders/{folder['id']}", json={"name": name})

    assert response.status_code == 400
    assert response.get_json()["error"] == {
        "code": "NAME_REQUIRED",
        "message": "el nombre es obligatorio",
    }
    assert names(open_brand(client, brand["id"])["subfolders"]) == ["Vestidos"]


def test_rename_folder_to_a_name_used_in_the_same_place_is_rejected(client):
    brand = create_brand(client)
    create_folder(client, "Vestidos", brand_id=brand["id"])
    other = create_folder(client, "Bebés", brand_id=brand["id"])

    response = client.patch(
        f"/api/folders/{other['id']}", json={"name": "VESTIDOS"}
    )

    assert response.status_code == 409
    assert response.get_json()["error"]["message"] == (
        "ya existe una carpeta con ese nombre"
    )


def test_move_folder_keeps_its_subtree(client):
    brand = create_brand(client)
    root = create_folder(client, "Vestidos", brand_id=brand["id"])
    child = create_folder(client, "Largos", parent_id=root["id"])
    create_folder(client, "Verano", parent_id=child["id"])
    destination = create_folder(client, "Bebés", brand_id=brand["id"])

    response = client.patch(
        f"/api/folders/{root['id']}", json={"parent_id": destination["id"]}
    )

    assert response.status_code == 200
    assert response.get_json()["folder"]["parent_id"] == destination["id"]
    assert names(open_brand(client, brand["id"])["subfolders"]) == ["Bebés"]
    assert names(open_folder(client, destination["id"])["subfolders"]) == ["Vestidos"]
    assert names(open_folder(client, root["id"])["subfolders"]) == ["Largos"]
    assert open_folder(client, child["id"])["path"] == [
        "Taller",
        "Bebés",
        "Vestidos",
        "Largos",
    ]
    assert open_folder(client, child["id"])["subfolders"][0]["name"] == "Verano"


def test_move_folder_to_root_of_its_brand(client):
    brand = create_brand(client)
    parent = create_folder(client, "Vestidos", brand_id=brand["id"])
    child = create_folder(client, "Largos", parent_id=parent["id"])

    response = client.patch(f"/api/folders/{child['id']}", json={"parent_id": None})

    assert response.status_code == 200
    assert response.get_json()["folder"]["parent_id"] is None
    assert sorted(names(open_brand(client, brand["id"])["subfolders"])) == [
        "Largos",
        "Vestidos",
    ]


def test_move_folder_to_an_occupied_destination_is_rejected(client):
    brand = create_brand(client)
    destination = create_folder(client, "Vestidos", brand_id=brand["id"])
    create_folder(client, "Largos", parent_id=destination["id"])
    root = create_folder(client, "Largos", brand_id=brand["id"])

    response = client.patch(
        f"/api/folders/{root['id']}", json={"parent_id": destination["id"]}
    )

    assert response.status_code == 409
    assert response.get_json()["error"]["message"] == (
        "el destino ya tiene una carpeta con ese nombre"
    )
    assert names(open_brand(client, brand["id"])["subfolders"]) == [
        "Largos",
        "Vestidos",
    ]


def test_move_folder_inside_itself_is_rejected(client):
    brand = create_brand(client)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])

    response = client.patch(
        f"/api/folders/{folder['id']}", json={"parent_id": folder["id"]}
    )

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "FOLDER_CYCLE"
    assert open_brand(client, brand["id"])["subfolders"][0]["parent_id"] is None


def test_move_folder_inside_its_descendant_is_rejected(client):
    brand = create_brand(client)
    root = create_folder(client, "Vestidos", brand_id=brand["id"])
    child = create_folder(client, "Largos", parent_id=root["id"])
    grandchild = create_folder(client, "Verano", parent_id=child["id"])

    response = client.patch(
        f"/api/folders/{root['id']}", json={"parent_id": grandchild["id"]}
    )

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "FOLDER_CYCLE"
    assert open_folder(client, root["id"])["path"] == ["Taller", "Vestidos"]
    assert open_folder(client, grandchild["id"])["path"] == [
        "Taller",
        "Vestidos",
        "Largos",
        "Verano",
    ]


def test_open_folder_returns_subfolders_garments_and_path(client):
    brand = create_brand(client)
    root = create_folder(client, "Vestidos", brand_id=brand["id"])
    child = create_folder(client, "Largos", parent_id=root["id"])

    body = open_folder(client, root["id"])

    assert body["folder"]["name"] == "Vestidos"
    assert body["brand"] == {"id": brand["id"], "name": "Taller", "type": "propia"}
    assert body["path"] == ["Taller", "Vestidos"]
    assert [sub["id"] for sub in body["subfolders"]] == [child["id"]]
    assert body["garments"] == []
    assert "author" not in body["folder"]
    assert "history" not in body["folder"]


def test_open_brand_returns_its_root_folders(client):
    brand = create_brand(client)
    root = create_folder(client, "Vestidos", brand_id=brand["id"])
    create_folder(client, "Largos", parent_id=root["id"])

    body = open_brand(client, brand["id"])

    assert body["path"] == ["Taller"]
    assert [sub["id"] for sub in body["subfolders"]] == [root["id"]]
    assert len(body["all_folders"]) == 2


def test_tree_of_twenty_levels_is_opened_and_deleted_with_confirmation(client):
    brand = create_brand(client)
    root = create_folder(client, "Nivel 1", brand_id=brand["id"])
    current = root
    for level in range(2, 21):
        current = create_folder(client, f"Nivel {level}", parent_id=current["id"])

    opened = open_folder(client, current["id"])
    assert len(opened["path"]) == 21
    assert opened["path"][0] == "Taller"
    assert opened["path"][-1] == "Nivel 20"

    preview = client.get(f"/api/folders/{root['id']}/deletion-preview")
    assert preview.status_code == 200
    assert preview.get_json()["counts"]["folders"] == 19

    refused = client.delete(f"/api/folders/{root['id']}")
    assert refused.status_code == 409
    assert refused.get_json()["counts"]["folders"] == 19
    assert client.get(f"/api/folders/{root['id']}").status_code == 200

    deleted = client.delete(f"/api/folders/{root['id']}?confirm=true")
    assert deleted.status_code == 200
    assert deleted.get_json() == {"deleted": True}
    assert client.get(f"/api/folders/{root['id']}").status_code == 404
    assert open_brand(client, brand["id"])["subfolders"] == []


def test_delete_empty_folder_asks_for_confirmation(client):
    brand = create_brand(client)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])

    preview = client.get(f"/api/folders/{folder['id']}/deletion-preview")
    assert preview.status_code == 200
    assert preview.get_json()["counts"] == EMPTY_COUNTS

    refused = client.delete(f"/api/folders/{folder['id']}")
    assert refused.status_code == 409
    assert refused.get_json()["error"]["code"] == "CONFIRMATION_REQUIRED"
    assert refused.get_json()["counts"] == EMPTY_COUNTS
    assert client.get(f"/api/folders/{folder['id']}").status_code == 200

    deleted = client.delete(f"/api/folders/{folder['id']}?confirm=true")
    assert deleted.status_code == 200
    assert client.get(f"/api/folders/{folder['id']}").status_code == 404


def test_delete_brand_with_three_levels_reports_all_counts_and_waits(client):
    brand = create_brand(client)
    root = create_folder(client, "Vestidos", brand_id=brand["id"])
    child = create_folder(client, "Largos", parent_id=root["id"])
    create_folder(client, "Verano", parent_id=child["id"])

    preview = client.get(f"/api/brands/{brand['id']}/deletion-preview")
    assert preview.status_code == 200
    assert preview.get_json()["counts"] == {
        "folders": 3,
        "garments": 0,
        "variants": 0,
        "photos": 0,
        "stock": 0,
    }

    refused = client.delete(f"/api/brands/{brand['id']}")
    assert refused.status_code == 409
    assert refused.get_json()["counts"]["folders"] == 3
    assert len(client.get("/api/brands").get_json()["brands"]) == 1
    assert client.get(f"/api/folders/{root['id']}").status_code == 200

    deleted = client.delete(f"/api/brands/{brand['id']}?confirm=true")
    assert deleted.status_code == 200
    assert client.get("/api/brands").get_json()["brands"] == []
    assert client.get(f"/api/folders/{root['id']}").status_code == 404


def test_unknown_folder_returns_404(client):
    assert client.get("/api/folders/99").status_code == 404
    assert client.get("/api/folders/99/deletion-preview").status_code == 404
    assert client.delete("/api/folders/99?confirm=true").status_code == 404
    assert (
        client.patch("/api/folders/99", json={"name": "Nueva"}).status_code == 404
    )


def test_folder_deletion_counts_stock_of_the_subtree_including_archived(
    client, app
):
    brand = create_brand(client)
    root = create_folder(client, "Vestidos", brand_id=brand["id"])
    child = create_folder(client, "Largos", parent_id=root["id"])
    active = create_garment(client, "Blusa", root["id"], talles=(90,))
    save_stock(client, active["id"], talle=90, cantidad=3)
    archived = create_garment(client, "Vestido", child["id"], talles=(90,))
    save_stock(client, archived["id"], talle=90, cantidad=4)
    assert client.post(f"/api/garments/{archived['id']}/archive").status_code == 200
    conjunto = client.post(
        "/api/sets",
        json={
            "name": "Look",
            "folder_id": root["id"],
            "piece_ids": [active["id"]],
        },
    )
    assert conjunto.status_code == 201, conjunto.get_json()

    preview = client.get(f"/api/folders/{root['id']}/deletion-preview")
    refused = client.delete(f"/api/folders/{root['id']}")

    assert preview.get_json()["counts"] == {
        "folders": 1,
        "garments": 3,
        "variants": 0,
        "photos": 0,
        "stock": 7,
    }
    assert refused.status_code == 409
    assert refused.get_json()["counts"]["stock"] == 7
    assert open_folder(client, root["id"])["path"] == ["Taller", "Vestidos"]

    deleted = client.delete(f"/api/folders/{root['id']}?confirm=true")

    assert deleted.status_code == 200
    assert client.get(f"/api/folders/{root['id']}").status_code == 404
    with app.app_context():
        assert Stock.query.count() == 0


def test_move_folder_to_another_brand_is_rejected_with_stock_in_its_subtree(
    client,
):
    brand = create_brand(client)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])
    garment = create_garment(client, "Blusa", folder["id"], talles=(90,))
    save_stock(client, garment["id"], talle=90, cantidad=5)
    other_brand = create_brand(client, "Otra", "terceros")
    destination = create_folder(client, "Ajena", brand_id=other_brand["id"])

    response = client.patch(
        f"/api/folders/{folder['id']}", json={"parent_id": destination["id"]}
    )

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "FOLDER_OTHER_BRAND"
    assert open_folder(client, folder["id"])["path"] == ["Taller", "Vestidos"]


def test_move_folder_to_another_brand_is_rejected_with_all_stock_zero(client):
    brand = create_brand(client)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])
    garment = create_garment(client, "Blusa", folder["id"], talles=(90,))
    save_stock(client, garment["id"], talle=90, cantidad=5)
    save_stock(client, garment["id"], talle=90, cantidad=0)
    other_brand = create_brand(client, "Otra", "terceros")
    destination = create_folder(client, "Ajena", brand_id=other_brand["id"])

    response = client.patch(
        f"/api/folders/{folder['id']}", json={"parent_id": destination["id"]}
    )

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "FOLDER_OTHER_BRAND"
    assert open_folder(client, folder["id"])["path"] == ["Taller", "Vestidos"]


def test_folder_deletion_counts_ignored_variants_as_photos_only(client, app):
    brand = create_brand(client, "Terceros", "terceros")
    folder = create_folder(client, "Ajenos", brand_id=brand["id"])
    garment = create_garment(client, "Blusa", folder["id"])
    seed_variant(app, garment["id"], "Rojo", filename="rojo.jpg")
    seed_variant(app, garment["id"], "Azul")
    seed_garment_photo(app, garment["id"], "una.jpg")
    seed_garment_photo(app, garment["id"], "dos.jpg")

    preview = client.get(f"/api/folders/{folder['id']}/deletion-preview")
    refused = client.delete(f"/api/folders/{folder['id']}")

    expected = {
        "folders": 0,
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

    deleted = client.delete(f"/api/folders/{folder['id']}?confirm=true")

    assert deleted.status_code == 200
    with app.app_context():
        assert Variant.query.count() == 0
        assert Photo.query.count() == 0
    assert set(Path(app.config["UPLOAD_FOLDER"]).iterdir()) == set()
    assert client.get(f"/api/folders/{folder['id']}").status_code == 404
