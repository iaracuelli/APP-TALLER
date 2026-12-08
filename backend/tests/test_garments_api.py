"""Tests de las rutas de prendas (RF-15 a RF-17, RF-31 a RF-36, RF-53 a RF-59)."""

import pytest

GARMENT_EMPTY_COUNTS = {"variants": 0, "photos": 0, "stock": 0}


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
    payload = {"name": name, "folder_id": folder_id, **fields}
    response = client.post("/api/garments", json=payload)
    assert response.status_code == 201, response.get_json()
    return response.get_json()["garment"]


def open_garment(client, garment_id):
    response = client.get(f"/api/garments/{garment_id}")
    assert response.status_code == 200, response.get_json()
    return response.get_json()


def open_folder(client, folder_id):
    response = client.get(f"/api/folders/{folder_id}")
    assert response.status_code == 200, response.get_json()
    return response.get_json()


def save_stock(client, garment_id, *, talle, cantidad, variant_id=None):
    response = client.put(
        f"/api/garments/{garment_id}/stock",
        json={"variant_id": variant_id, "talle": talle, "cantidad": cantidad},
    )
    assert response.status_code == 200, response.get_json()
    return response.get_json()


def create_set(client, name, folder_id, piece_ids):
    response = client.post(
        "/api/sets",
        json={"name": name, "folder_id": folder_id, "piece_ids": piece_ids},
    )
    assert response.status_code == 201, response.get_json()
    return response.get_json()["set"]


def folder_garment_names(client, folder_id):
    return [garment["name"] for garment in open_folder(client, folder_id)["garments"]]


def setup_folder(client):
    brand = create_brand(client)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])
    return brand, folder


@pytest.mark.parametrize("name", [None, "", "   "])
def test_create_garment_without_name_is_rejected(client, name):
    _, folder = setup_folder(client)
    payload = {"folder_id": folder["id"]}
    if name is not None:
        payload["name"] = name

    response = client.post("/api/garments", json=payload)

    assert response.status_code == 400
    assert response.get_json()["error"] == {
        "code": "NAME_REQUIRED",
        "message": "el nombre es obligatorio",
    }


@pytest.mark.parametrize("folder_id", [None, "4", 999])
def test_create_garment_without_a_valid_folder_is_rejected(client, folder_id):
    setup_folder(client)
    payload = {"name": "Blusa"}
    if folder_id is not None:
        payload["folder_id"] = folder_id

    response = client.post("/api/garments", json=payload)

    if folder_id == 999:
        assert response.status_code == 404
        assert response.get_json()["error"]["code"] == "FOLDER_NOT_FOUND"
    else:
        assert response.status_code == 400
        assert response.get_json()["error"]["code"] == "GARMENT_FOLDER_REQUIRED"


def test_create_garment_with_empty_name_and_eighty_one_characters_is_rejected(client):
    _, folder = setup_folder(client)

    empty = client.post("/api/garments", json={"name": "   ", "folder_id": folder["id"]})
    too_long = client.post(
        "/api/garments",
        json={"name": "a" * 81, "folder_id": folder["id"]},
    )

    assert empty.status_code == 400
    assert empty.get_json()["error"]["message"] == "el nombre es obligatorio"
    assert too_long.status_code == 400
    assert too_long.get_json()["error"]["message"] == (
        "el nombre supera el máximo de 80 caracteres"
    )


def test_create_garment_with_eighty_characters_is_accepted(client):
    _, folder = setup_folder(client)

    garment = create_garment(client, "a" * 80, folder["id"])

    assert garment["name"] == "a" * 80


def test_two_garments_with_the_same_name_are_accepted_in_the_same_folder(client):
    _, folder = setup_folder(client)

    first = create_garment(client, "Blusa", folder["id"])
    second = create_garment(client, "Blusa", folder["id"])

    assert first["id"] != second["id"]
    assert folder_garment_names(client, folder["id"]) == ["Blusa", "Blusa"]


def test_create_garment_trims_the_name_and_keeps_symbols(client):
    _, folder = setup_folder(client)

    garment = create_garment(client, "  Ñandú Béis 100 %  ", folder["id"])

    assert garment["name"] == "Ñandú Béis 100 %"


def test_create_garment_with_all_the_ficha_fields_and_sorted_sizes(client):
    _, folder = setup_folder(client)

    garment = create_garment(
        client,
        "Blusa",
        folder["id"],
        description="Manga corta",
        fabric="Algodón",
        talles=[90, 85, 95, 85],
    )

    assert garment["kind"] == "prenda"
    assert garment["description"] == "Manga corta"
    assert garment["fabric"] == "Algodón"
    assert garment["talles"] == [85, 90, 95]
    assert garment["folder_id"] == folder["id"]
    assert garment["archived"] is False


def test_description_with_line_breaks_is_saved_complete(client):
    _, folder = setup_folder(client)
    description = "Primera línea\nSegunda línea\n\nCuarta línea"

    garment = create_garment(client, "Blusa", folder["id"], description=description)

    assert garment["description"] == description
    assert open_garment(client, garment["id"])["garment"]["description"] == description


def test_invalid_sizes_are_rejected_on_create(client):
    _, folder = setup_folder(client)

    response = client.post(
        "/api/garments",
        json={"name": "Blusa", "folder_id": folder["id"], "talles": [90, 0]},
    )

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "INVALID_SIZE"
    assert folder_garment_names(client, folder["id"]) == []


def test_edit_keeps_the_fields_that_were_not_touched(client):
    _, folder = setup_folder(client)
    garment = create_garment(
        client,
        "Blusa",
        folder["id"],
        description="Manga corta",
        fabric="Algodón",
        talles=[85, 90, 95],
    )

    renamed = client.patch(
        f"/api/garments/{garment['id']}", json={"name": "  Blusa nueva  "}
    )
    edited = client.patch(
        f"/api/garments/{garment['id']}", json={"description": "Manga larga"}
    )

    assert renamed.status_code == 200
    assert renamed.get_json()["garment"]["name"] == "Blusa nueva"
    body = open_garment(client, garment["id"])["garment"]
    assert body["name"] == "Blusa nueva"
    assert body["description"] == "Manga larga"
    assert body["fabric"] == "Algodón"
    assert body["talles"] == [85, 90, 95]
    assert edited.status_code == 200


def test_edit_replaces_sizes_sorted_and_without_duplicates(client):
    _, folder = setup_folder(client)
    garment = create_garment(client, "Blusa", folder["id"], talles=[85])

    response = client.patch(
        f"/api/garments/{garment['id']}", json={"talles": [95, 90, 95]}
    )

    assert response.status_code == 200
    assert open_garment(client, garment["id"])["garment"]["talles"] == [90, 95]


def test_clearing_optional_fields_keeps_the_garment(client):
    _, folder = setup_folder(client)
    garment = create_garment(
        client,
        "Blusa",
        folder["id"],
        description="Manga corta",
        fabric="Algodón",
        talles=[85, 90, 95],
    )

    response = client.patch(
        f"/api/garments/{garment['id']}",
        json={"description": "", "fabric": "", "talles": []},
    )

    assert response.status_code == 200
    body = open_garment(client, garment["id"])["garment"]
    assert body["name"] == "Blusa"
    assert body["description"] == ""
    assert body["fabric"] == ""
    assert body["talles"] == []
    assert folder_garment_names(client, folder["id"]) == ["Blusa"]


def test_move_garment_to_another_folder_keeps_the_ficha(client):
    brand, origin = setup_folder(client)
    destination = create_folder(client, "Bebés", brand_id=brand["id"])
    garment = create_garment(
        client,
        "Blusa",
        origin["id"],
        description="Manga corta",
        fabric="Algodón",
        talles=[85, 90],
    )

    response = client.patch(
        f"/api/garments/{garment['id']}", json={"folder_id": destination["id"]}
    )

    assert response.status_code == 200
    assert response.get_json()["garment"]["folder_id"] == destination["id"]
    assert folder_garment_names(client, origin["id"]) == []
    assert folder_garment_names(client, destination["id"]) == ["Blusa"]
    body = open_garment(client, garment["id"])["garment"]
    assert body["description"] == "Manga corta"
    assert body["fabric"] == "Algodón"
    assert body["talles"] == [85, 90]


def test_move_garment_to_an_unknown_folder_is_rejected(client):
    _, folder = setup_folder(client)
    garment = create_garment(client, "Blusa", folder["id"])

    response = client.patch(
        f"/api/garments/{garment['id']}", json={"folder_id": 999}
    )

    assert response.status_code == 404
    assert response.get_json()["error"]["code"] == "FOLDER_NOT_FOUND"
    assert open_garment(client, garment["id"])["garment"]["folder_id"] == folder["id"]


def test_edit_with_empty_or_too_long_name_is_rejected(client):
    _, folder = setup_folder(client)
    garment = create_garment(client, "Blusa", folder["id"])

    empty = client.patch(f"/api/garments/{garment['id']}", json={"name": "  "})
    too_long = client.patch(
        f"/api/garments/{garment['id']}", json={"name": "a" * 81}
    )

    assert empty.status_code == 400
    assert empty.get_json()["error"]["code"] == "NAME_REQUIRED"
    assert too_long.status_code == 400
    assert too_long.get_json()["error"]["code"] == "NAME_TOO_LONG"
    assert open_garment(client, garment["id"])["garment"]["name"] == "Blusa"


def test_open_empty_folder_returns_an_empty_garment_list(client):
    _, folder = setup_folder(client)

    assert open_folder(client, folder["id"])["garments"] == []


def test_delete_garment_asks_for_confirmation_with_counts(client):
    _, folder = setup_folder(client)
    garment = create_garment(client, "Blusa", folder["id"], talles=[85, 90])

    preview = client.get(f"/api/garments/{garment['id']}/deletion-preview")
    refused = client.delete(f"/api/garments/{garment['id']}")
    still_there = client.get(f"/api/garments/{garment['id']}")

    assert preview.status_code == 200
    assert preview.get_json()["counts"] == GARMENT_EMPTY_COUNTS
    assert refused.status_code == 409
    assert refused.get_json()["error"]["code"] == "CONFIRMATION_REQUIRED"
    assert refused.get_json()["counts"] == GARMENT_EMPTY_COUNTS
    assert still_there.status_code == 200

    deleted = client.delete(f"/api/garments/{garment['id']}?confirm=true")

    assert deleted.status_code == 200
    assert deleted.get_json() == {"deleted": True}
    assert client.get(f"/api/garments/{garment['id']}").status_code == 404
    assert folder_garment_names(client, folder["id"]) == []


def test_delete_folder_counts_the_garments_it_contains(client):
    brand, root = setup_folder(client)
    child = create_folder(client, "Largos", parent_id=root["id"])
    create_garment(client, "Blusa", root["id"])
    create_garment(client, "Vestido", child["id"])

    preview = client.get(f"/api/folders/{root['id']}/deletion-preview")

    assert preview.status_code == 200
    assert preview.get_json()["counts"] == {
        "folders": 1,
        "garments": 2,
        "variants": 0,
        "photos": 0,
        "stock": 0,
    }

    refused = client.delete(f"/api/folders/{root['id']}")
    assert refused.status_code == 409
    assert refused.get_json()["counts"]["garments"] == 2

    deleted = client.delete(f"/api/folders/{root['id']}?confirm=true")
    assert deleted.status_code == 200
    assert client.get(f"/api/folders/{root['id']}").status_code == 404
    assert client.get(f"/api/brands/{brand['id']}/folders").status_code == 200


def test_delete_brand_counts_the_garments_of_its_whole_tree(client):
    brand, root = setup_folder(client)
    child = create_folder(client, "Largos", parent_id=root["id"])
    create_garment(client, "Blusa", root["id"])
    create_garment(client, "Vestido", child["id"])

    preview = client.get(f"/api/brands/{brand['id']}/deletion-preview")

    assert preview.status_code == 200
    assert preview.get_json()["counts"] == {
        "folders": 2,
        "garments": 2,
        "variants": 0,
        "photos": 0,
        "stock": 0,
    }

    refused = client.delete(f"/api/brands/{brand['id']}")
    assert refused.status_code == 409
    assert refused.get_json()["counts"]["garments"] == 2

    deleted = client.delete(f"/api/brands/{brand['id']}?confirm=true")
    assert deleted.status_code == 200
    assert client.get(f"/api/garments/{child['id']}").status_code == 404


def test_unknown_garment_returns_404(client):
    assert client.get("/api/garments/99").status_code == 404
    assert client.patch("/api/garments/99", json={"name": "Nueva"}).status_code == 404
    assert client.get("/api/garments/99/deletion-preview").status_code == 404
    assert client.delete("/api/garments/99?confirm=true").status_code == 404


def test_move_garment_to_another_own_brand_keeps_stock(client):
    _, origin = setup_folder(client)
    other = create_brand(client, "Otra propia")
    destination = create_folder(client, "Bebés", brand_id=other["id"])
    garment = create_garment(client, "Blusa", origin["id"], talles=[90])
    save_stock(client, garment["id"], talle=90, cantidad=5)

    response = client.patch(
        f"/api/garments/{garment['id']}", json={"folder_id": destination["id"]}
    )

    assert response.status_code == 200, response.get_json()
    body = open_garment(client, garment["id"])
    assert body["garment"]["folder_id"] == destination["id"]
    assert body["stock"]["total"] == 5
    assert body["stock"]["rows"] == [
        {"variant_id": None, "talle": 90, "cantidad": 5}
    ]


def test_move_garment_with_stock_to_a_third_party_brand_is_rejected(client):
    _, origin = setup_folder(client)
    third = create_brand(client, "Terceros", "terceros")
    destination = create_folder(client, "Ajena", brand_id=third["id"])
    garment = create_garment(client, "Blusa", origin["id"], talles=[90])
    save_stock(client, garment["id"], talle=90, cantidad=2)

    response = client.patch(
        f"/api/garments/{garment['id']}", json={"folder_id": destination["id"]}
    )

    assert response.status_code == 400
    error = response.get_json()["error"]
    assert error["code"] == "STOCK_TO_THIRD_PARTY"
    assert "stock en 0" in error["message"]
    body = open_garment(client, garment["id"])
    assert body["garment"]["folder_id"] == origin["id"]
    assert body["stock"]["total"] == 2


def test_move_garment_with_zero_stock_to_third_party_is_allowed_and_keeps_rows(
    client,
):
    _, origin = setup_folder(client)
    third = create_brand(client, "Terceros", "terceros")
    destination = create_folder(client, "Ajena", brand_id=third["id"])
    garment = create_garment(client, "Blusa", origin["id"], talles=[90])
    save_stock(client, garment["id"], talle=90, cantidad=2)
    save_stock(client, garment["id"], talle=90, cantidad=0)

    moved = client.patch(
        f"/api/garments/{garment['id']}", json={"folder_id": destination["id"]}
    )

    assert moved.status_code == 200, moved.get_json()
    assert open_garment(client, garment["id"])["stock"] == {
        "rows": [],
        "total": 0,
        "state": "ficha_tecnica",
        "label": "Ficha técnica",
        "editable": False,
    }

    back = client.patch(
        f"/api/garments/{garment['id']}", json={"folder_id": origin["id"]}
    )

    assert back.status_code == 200, back.get_json()
    stock = open_garment(client, garment["id"])["stock"]
    assert stock["rows"] == [{"variant_id": None, "talle": 90, "cantidad": 0}]
    assert stock["total"] == 0


def test_set_can_move_to_a_third_party_brand_even_with_piece_stock(client):
    brand, folder = setup_folder(client)
    piece = create_garment(client, "Blusa", folder["id"], talles=[90])
    save_stock(client, piece["id"], talle=90, cantidad=5)
    conjunto = create_set(client, "Look", folder["id"], [piece["id"]])
    third = create_brand(client, "Terceros", "terceros")
    destination = create_folder(client, "Ajena", brand_id=third["id"])

    response = client.patch(
        f"/api/garments/{conjunto['id']}", json={"folder_id": destination["id"]}
    )

    assert response.status_code == 200, response.get_json()
    body = open_garment(client, conjunto["id"])
    assert body["garment"]["folder_id"] == destination["id"]
    assert body["stock"] is None


def test_open_garment_returns_its_ficha_without_author_or_history(client):
    brand, folder = setup_folder(client)
    garment = create_garment(client, "Blusa", folder["id"], talles=[85])

    body = open_garment(client, garment["id"])

    assert body["garment"]["name"] == "Blusa"
    assert body["garment"]["talles"] == [85]
    assert body["brand"]["id"] == brand["id"]
    assert body["folder"]["id"] == folder["id"]
    assert body["path"] == ["Taller", "Vestidos"]
    assert "author" not in body["garment"]
    assert "history" not in body["garment"]
