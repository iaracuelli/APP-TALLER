"""Tests del archivo de prendas y conjuntos (RF-7, RF-43, RF-50, RF-51, RF-52)."""

from backend.models import Garment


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


def create_garment(client, name, folder_id, **fields):
    response = client.post(
        "/api/garments", json={"name": name, "folder_id": folder_id, **fields}
    )
    assert response.status_code == 201, response.get_json()
    return response.get_json()["garment"]


def create_set(client, name, folder_id, piece_ids):
    response = client.post(
        "/api/sets",
        json={
            "name": name,
            "folder_id": folder_id,
            "piece_ids": piece_ids,
        },
    )
    assert response.status_code == 201, response.get_json()
    return response.get_json()["set"]


def folder_garments(client, folder_id):
    response = client.get(f"/api/folders/{folder_id}")
    assert response.status_code == 200, response.get_json()
    return response.get_json()["garments"]


def archived_garments(client):
    response = client.get("/api/archived")
    assert response.status_code == 200, response.get_json()
    return response.get_json()["garments"]


def open_garment(client, garment_id):
    response = client.get(f"/api/garments/{garment_id}")
    assert response.status_code == 200, response.get_json()
    return response.get_json()["garment"]


def archive(client, garment_id):
    response = client.post(f"/api/garments/{garment_id}/archive")
    assert response.status_code == 200, response.get_json()
    return response.get_json()


def unarchive(client, garment_id):
    response = client.post(f"/api/garments/{garment_id}/unarchive")
    assert response.status_code == 200, response.get_json()
    return response.get_json()


def test_archive_hides_the_garment_from_its_folder_and_lists_it_as_archived(client):
    brand = create_brand(client)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])
    garment = create_garment(client, "Blusa", folder["id"])

    assert [item["id"] for item in folder_garments(client, folder["id"])] == [
        garment["id"]
    ]
    assert archived_garments(client) == []

    body = archive(client, garment["id"])

    assert body["garment"]["id"] == garment["id"]
    assert body["garment"]["archived"] is True
    assert folder_garments(client, folder["id"]) == []
    archived = archived_garments(client)
    assert [item["id"] for item in archived] == [garment["id"]]
    assert archived[0]["name"] == "Blusa"
    assert archived[0]["kind"] == "prenda"
    assert archived[0]["path"] == ["Taller", "Vestidos"]

    opened = open_garment(client, garment["id"])
    assert opened["archived"] is True


def test_unarchive_returns_the_garment_to_its_folder(client):
    brand = create_brand(client)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])
    garment = create_garment(client, "Blusa", folder["id"])
    archive(client, garment["id"])

    body = unarchive(client, garment["id"])

    assert body["garment"]["archived"] is False
    assert [item["id"] for item in folder_garments(client, folder["id"])] == [
        garment["id"]
    ]
    assert archived_garments(client) == []
    assert open_garment(client, garment["id"])["archived"] is False


def test_archiving_a_set_does_not_archive_its_pieces(client):
    brand = create_brand(client)
    folder = create_folder(client, "Looks", brand_id=brand["id"])
    blusa = create_garment(client, "Blusa", folder["id"])
    pollera = create_garment(client, "Pollera", folder["id"])
    conjunto = create_set(client, "Look", folder["id"], [blusa["id"], pollera["id"]])

    archive(client, conjunto["id"])

    assert open_garment(client, conjunto["id"])["archived"] is True
    for piece in (blusa, pollera):
        assert open_garment(client, piece["id"])["archived"] is False
    assert [item["id"] for item in folder_garments(client, folder["id"])] == [
        blusa["id"],
        pollera["id"],
    ]
    assert [item["id"] for item in archived_garments(client)] == [conjunto["id"]]
    assert [piece["id"] for piece in open_garment(client, conjunto["id"])["pieces"]] == [
        blusa["id"],
        pollera["id"],
    ]


def test_the_ficha_of_an_archived_piece_keeps_showing_its_sets(client):
    brand = create_brand(client)
    folder = create_folder(client, "Looks", brand_id=brand["id"])
    blusa = create_garment(client, "Blusa", folder["id"])
    conjunto = create_set(client, "Look", folder["id"], [blusa["id"]])

    archive(client, blusa["id"])

    opened = open_garment(client, blusa["id"])
    assert opened["archived"] is True
    assert opened["name"] == "Blusa"

    response = client.get(f"/api/garments/{blusa['id']}/sets")
    assert response.status_code == 200, response.get_json()
    assert [item["id"] for item in response.get_json()["sets"]] == [conjunto["id"]]

    pieces = open_garment(client, conjunto["id"])["pieces"]
    assert [piece["id"] for piece in pieces] == [blusa["id"]]


def test_a_set_shows_an_archived_piece_marked_in_place(client):
    brand = create_brand(client)
    folder = create_folder(client, "Looks", brand_id=brand["id"])
    blusa = create_garment(client, "Blusa", folder["id"])
    pollera = create_garment(client, "Pollera", folder["id"])
    conjunto = create_set(client, "Look", folder["id"], [blusa["id"], pollera["id"]])

    archive(client, blusa["id"])

    pieces = open_garment(client, conjunto["id"])["pieces"]
    assert [piece["id"] for piece in pieces] == [blusa["id"], pollera["id"]]
    assert [piece["archived"] for piece in pieces] == [True, False]
    assert pieces[0]["name"] == "Blusa"


def test_the_archive_endpoint_does_not_exist_for_brands_or_folders(client):
    brand = create_brand(client)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])
    garment = create_garment(client, "Blusa", folder["id"])

    for path in (
        f"/api/brands/{brand['id']}/archive",
        f"/api/folders/{folder['id']}/archive",
    ):
        response = client.post(path)
        assert response.status_code == 404

    assert archived_garments(client) == []
    assert [item["id"] for item in folder_garments(client, folder["id"])] == [
        garment["id"]
    ]
    assert client.get("/api/brands").get_json()["brands"][0]["name"] == "Taller"


def test_an_archived_garment_cannot_be_linked_until_it_is_unarchived(client):
    brand = create_brand(client)
    folder = create_folder(client, "Looks", brand_id=brand["id"])
    blusa = create_garment(client, "Blusa", folder["id"])
    pollera = create_garment(client, "Pollera", folder["id"])
    archive(client, blusa["id"])

    created = client.post(
        "/api/sets",
        json={"name": "Look", "folder_id": folder["id"], "piece_ids": [blusa["id"]]},
    )
    assert created.status_code == 400
    assert created.get_json()["error"] == {
        "code": "SET_PIECE_ARCHIVED",
        "message": "la prenda está archivada; primero hay que desarchivarla",
    }

    conjunto = create_set(client, "Look válido", folder["id"], [pollera["id"]])
    added = client.post(
        f"/api/sets/{conjunto['id']}/pieces", json={"garment_id": blusa["id"]}
    )
    assert added.status_code == 400
    assert added.get_json()["error"]["code"] == "SET_PIECE_ARCHIVED"

    unarchive(client, blusa["id"])
    created_after = client.post(
        "/api/sets",
        json={"name": "Look", "folder_id": folder["id"], "piece_ids": [blusa["id"]]},
    )
    assert created_after.status_code == 201, created_after.get_json()


def test_archive_and_unarchive_reject_unknown_garments(client):
    archived = client.post("/api/garments/999/archive")
    unarchived = client.post("/api/garments/999/unarchive")

    for response in (archived, unarchived):
        assert response.status_code == 404
        assert response.get_json()["error"]["code"] == "GARMENT_NOT_FOUND"


def test_archiving_twice_keeps_the_garment_archived(client):
    brand = create_brand(client)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])
    garment = create_garment(client, "Blusa", folder["id"])

    archive(client, garment["id"])
    archive(client, garment["id"])

    assert [item["id"] for item in archived_garments(client)] == [garment["id"]]
    assert folder_garments(client, folder["id"]) == []


def test_archiving_a_garment_keeps_its_data(client, app):
    brand = create_brand(client)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])
    garment = create_garment(
        client,
        "Blusa",
        folder["id"],
        description="Con botones.",
        fabric="Lino",
        talles=[90, 95],
    )

    archive(client, garment["id"])

    with app.app_context():
        row = Garment.query.filter_by(id=garment["id"]).one()
        assert row.description == "Con botones."
        assert row.fabric == "Lino"
        assert row.archived is True
