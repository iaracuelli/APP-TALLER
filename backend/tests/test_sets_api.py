"""Tests de las rutas de conjuntos y piezas (RF-34, RF-37 a RF-49)."""

from io import BytesIO
from pathlib import Path

from PIL import Image

from backend.db import db
from backend.models import Garment, SetPiece


def make_image(width=800, height=600, color=(120, 80, 40)):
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


def create_garment(client, name, folder_id, **fields):
    response = client.post(
        "/api/garments", json={"name": name, "folder_id": folder_id, **fields}
    )
    assert response.status_code == 201, response.get_json()
    return response.get_json()["garment"]


def upload_photo(client, garment_id, data=None, filename="foto.jpg"):
    payload = make_image() if data is None else data
    return client.post(
        f"/api/garments/{garment_id}/photos",
        data={"file": (BytesIO(payload), filename)},
        content_type="multipart/form-data",
    )


def create_variant(client, garment_id, name):
    response = client.post(
        f"/api/garments/{garment_id}/variants", json={"name": name}
    )
    assert response.status_code == 201, response.get_json()
    return response.get_json()["variant"]


def create_set(
    client,
    name,
    folder_id,
    piece_ids,
    *,
    description="",
    photos=(),
):
    if photos:
        data = {
            "name": name,
            "folder_id": str(folder_id),
            "description": description,
            "piece_ids": [str(piece_id) for piece_id in piece_ids],
            "file": [
                (BytesIO(payload), f"conjunto-{index}.jpg")
                for index, payload in enumerate(photos)
            ],
        }
        response = client.post(
            "/api/sets", data=data, content_type="multipart/form-data"
        )
    else:
        response = client.post(
            "/api/sets",
            json={
                "name": name,
                "folder_id": folder_id,
                "description": description,
                "piece_ids": piece_ids,
            },
        )
    assert response.status_code == 201, response.get_json()
    return response.get_json()["set"]


def open_garment(client, garment_id):
    response = client.get(f"/api/garments/{garment_id}")
    assert response.status_code == 200, response.get_json()
    return response.get_json()["garment"]


def open_folder(client, folder_id):
    response = client.get(f"/api/folders/{folder_id}")
    assert response.status_code == 200, response.get_json()
    return response.get_json()


def garment_sets(client, garment_id):
    response = client.get(f"/api/garments/{garment_id}/sets")
    assert response.status_code == 200, response.get_json()
    return response.get_json()["sets"]


def archive_garment(app, garment_id):
    with app.app_context():
        garment = db.session.get(Garment, garment_id)
        garment.archived = True
        db.session.commit()


def seed_set_pieces(app, set_id, piece_ids):
    """Reemplaza los enlaces de un conjunto directo en la base (datos heredados, RF-68)."""
    with app.app_context():
        SetPiece.query.filter_by(conjunto_id=set_id).delete(synchronize_session=False)
        for position, piece_id in enumerate(piece_ids, start=1):
            db.session.add(
                SetPiece(conjunto_id=set_id, pieza_id=piece_id, position=position)
            )
        db.session.commit()


def uploaded_files(app):
    return {
        path.name
        for path in Path(app.config["UPLOAD_FOLDER"]).iterdir()
        if path.is_file()
    }


def test_create_set_with_name_folder_description_photos_and_a_piece(client, app):
    brand = create_brand(client)
    folder = create_folder(client, "Looks", brand_id=brand["id"])
    piece = create_garment(client, "Blusa", folder["id"])
    upload_photo(client, piece["id"])

    conjunto = create_set(
        client,
        "  Look verano  ",
        folder["id"],
        [piece["id"]],
        description="Para la feria.",
        photos=(make_image(), make_image(700, 500, (20, 90, 160))),
    )

    assert conjunto["name"] == "Look verano"
    assert conjunto["kind"] == "conjunto"
    assert conjunto["description"] == "Para la feria."
    assert conjunto["folder_id"] == folder["id"]
    assert conjunto["talles"] == []
    assert conjunto["variants"] == []
    assert len(conjunto["photos"]) == 2
    assert {photo["filename"] for photo in conjunto["photos"]} <= uploaded_files(app)
    assert [item["id"] for item in conjunto["pieces"]] == [piece["id"]]
    assert conjunto["pieces"][0]["photo"] is not None

    opened = open_garment(client, conjunto["id"])
    assert opened["kind"] == "conjunto"
    assert opened["description"] == "Para la feria."
    assert [item["name"] for item in opened["pieces"]] == ["Blusa"]

    names = [item["name"] for item in open_folder(client, folder["id"])["garments"]]
    assert "Look verano" in names


def test_create_set_without_pieces_in_an_own_brand_is_rejected(client):
    brand = create_brand(client)
    folder = create_folder(client, "Looks", brand_id=brand["id"])

    response = client.post(
        "/api/sets",
        json={"name": "Look", "folder_id": folder["id"], "piece_ids": []},
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == {
        "code": "SET_PIECE_REQUIRED",
        "message": "Un conjunto de una marca propia necesita al menos una pieza propia.",
    }
    assert open_folder(client, folder["id"])["garments"] == []


def test_create_set_in_an_own_brand_with_an_own_piece_is_accepted(client):
    brand = create_brand(client)
    folder = create_folder(client, "Looks", brand_id=brand["id"])
    piece = create_garment(client, "Blusa", folder["id"])

    conjunto = create_set(client, "Look", folder["id"], [piece["id"]])

    assert conjunto["kind"] == "conjunto"
    assert [item["id"] for item in conjunto["pieces"]] == [piece["id"]]
    assert conjunto["pieces"][0]["brand_type"] == "propia"


def test_create_set_in_an_own_brand_with_a_third_party_piece_is_rejected(client):
    brand = create_brand(client)
    folder = create_folder(client, "Looks", brand_id=brand["id"])
    third = create_brand(client, "Terceros", "terceros")
    other_folder = create_folder(client, "Camperas", brand_id=third["id"])
    other_piece = create_garment(client, "Campera", other_folder["id"])

    response = client.post(
        "/api/sets",
        json={
            "name": "Look",
            "folder_id": folder["id"],
            "piece_ids": [other_piece["id"]],
        },
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == {
        "code": "SET_PIECE_OTHER_TYPE",
        "message": "Un conjunto solo admite piezas de marcas del mismo tipo que su marca.",
    }
    assert open_folder(client, folder["id"])["garments"] == []


def test_create_set_in_a_third_party_brand_can_start_empty_or_with_third_party_pieces(
    client,
):
    third = create_brand(client, "Terceros", "terceros")
    folder = create_folder(client, "Camperas", brand_id=third["id"])

    empty = create_set(client, "Look vacío", folder["id"], [])
    assert empty["pieces"] == []
    opened = open_garment(client, empty["id"])
    assert opened["pieces"] == []
    assert client.get(f"/api/garments/{empty['id']}").get_json()["stock"] is None

    piece = create_garment(client, "Campera", folder["id"])
    with_piece = create_set(client, "Look con pieza", folder["id"], [piece["id"]])
    assert [item["id"] for item in with_piece["pieces"]] == [piece["id"]]
    assert with_piece["pieces"][0]["brand_type"] == "terceros"

    own = create_brand(client, "Taller", "propia")
    own_folder = create_folder(client, "Vestidos", brand_id=own["id"])
    own_piece = create_garment(client, "Blusa", own_folder["id"])
    wrong_type = client.post(
        "/api/sets",
        json={
            "name": "Look mezclado",
            "folder_id": folder["id"],
            "piece_ids": [own_piece["id"]],
        },
    )

    assert wrong_type.status_code == 400
    assert wrong_type.get_json()["error"]["code"] == "SET_PIECE_OTHER_TYPE"
    names = [item["name"] for item in open_folder(client, folder["id"])["garments"]]
    assert names == ["Campera", "Look con pieza", "Look vacío"]


def test_create_set_without_name_is_rejected(client):
    brand = create_brand(client)
    folder = create_folder(client, "Looks", brand_id=brand["id"])
    piece = create_garment(client, "Blusa", folder["id"])

    response = client.post(
        "/api/sets",
        json={"name": "   ", "folder_id": folder["id"], "piece_ids": [piece["id"]]},
    )

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "NAME_REQUIRED"
    assert open_folder(client, folder["id"])["garments"] == [
        {
            "id": piece["id"],
            "name": "Blusa",
            "kind": "prenda",
            "folder_id": folder["id"],
            "stock": {"total": 0, "state": "sin_stock", "label": "Sin stock"},
        }
    ]


def test_create_set_without_a_folder_is_rejected(client):
    brand = create_brand(client)
    folder = create_folder(client, "Looks", brand_id=brand["id"])
    piece = create_garment(client, "Blusa", folder["id"])

    response = client.post(
        "/api/sets", json={"name": "Look", "piece_ids": [piece["id"]]}
    )

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "GARMENT_FOLDER_REQUIRED"


def test_set_does_not_accept_sizes_or_variants(client):
    brand = create_brand(client)
    folder = create_folder(client, "Looks", brand_id=brand["id"])
    piece = create_garment(client, "Blusa", folder["id"])

    with_sizes = client.post(
        "/api/sets",
        json={
            "name": "Look",
            "folder_id": folder["id"],
            "piece_ids": [piece["id"]],
            "talles": [90],
        },
    )
    with_variants = client.post(
        "/api/sets",
        json={
            "name": "Look",
            "folder_id": folder["id"],
            "piece_ids": [piece["id"]],
            "variants": [{"name": "Rojo"}],
        },
    )

    assert with_sizes.status_code == 400
    assert with_sizes.get_json()["error"]["code"] == "SET_TALLES"
    assert with_variants.status_code == 400
    assert with_variants.get_json()["error"]["code"] == "SET_VARIANTS"
    assert open_folder(client, folder["id"])["garments"] == [
        {
            "id": piece["id"],
            "name": "Blusa",
            "kind": "prenda",
            "folder_id": folder["id"],
            "stock": {"total": 0, "state": "sin_stock", "label": "Sin stock"},
        }
    ]

    conjunto = create_set(client, "Look", folder["id"], [piece["id"]])

    edited_sizes = client.patch(
        f"/api/garments/{conjunto['id']}", json={"talles": [90]}
    )
    edited_variants = client.patch(
        f"/api/garments/{conjunto['id']}", json={"variants": [{"name": "Rojo"}]}
    )
    edited_fabric = client.patch(
        f"/api/garments/{conjunto['id']}", json={"fabric": "Algodón"}
    )
    variant_route = client.post(
        f"/api/garments/{conjunto['id']}/variants", json={"name": "Rojo"}
    )

    assert edited_sizes.status_code == 400
    assert edited_sizes.get_json()["error"]["code"] == "SET_TALLES"
    assert edited_variants.status_code == 400
    assert edited_variants.get_json()["error"]["code"] == "SET_VARIANTS"
    assert edited_fabric.status_code == 400
    assert edited_fabric.get_json()["error"] == {
        "code": "SET_FABRIC",
        "message": "un conjunto no admite tela",
    }
    assert variant_route.status_code == 400
    assert variant_route.get_json()["error"]["code"] == "VARIANT_ON_SET"

    opened = open_garment(client, conjunto["id"])
    assert opened["talles"] == []
    assert opened["variants"] == []
    assert opened["fabric"] == ""
    assert [item["id"] for item in opened["pieces"]] == [piece["id"]]


def test_an_inherited_mixed_set_opens_with_both_brand_types(client, app):
    propia = create_brand(client, "Taller")
    propia_folder = create_folder(client, "Vestidos", brand_id=propia["id"])
    own_piece = create_garment(client, "Blusa", propia_folder["id"])

    terceros = create_brand(client, "Terceros", "terceros")
    other_folder = create_folder(client, "Camperas", brand_id=terceros["id"])
    other_piece = create_garment(client, "Campera", other_folder["id"])

    conjunto = create_set(client, "Look completo", propia_folder["id"], [own_piece["id"]])
    seed_set_pieces(app, conjunto["id"], [own_piece["id"], other_piece["id"]])

    pieces = open_garment(client, conjunto["id"])["pieces"]
    assert [piece["id"] for piece in pieces] == [own_piece["id"], other_piece["id"]]
    assert [piece["brand_type"] for piece in pieces] == ["propia", "terceros"]
    assert pieces[0]["path"] == ["Taller", "Vestidos"]
    assert pieces[1]["path"] == ["Terceros", "Camperas"]

    another_third = create_garment(client, "Pollera", other_folder["id"])
    rejected = client.post(
        f"/api/sets/{conjunto['id']}/pieces", json={"garment_id": another_third["id"]}
    )

    assert rejected.status_code == 400
    assert rejected.get_json()["error"] == {
        "code": "SET_PIECE_OTHER_TYPE",
        "message": "Un conjunto solo admite piezas de marcas del mismo tipo que su marca.",
    }
    assert [piece["id"] for piece in open_garment(client, conjunto["id"])["pieces"]] == [
        own_piece["id"],
        other_piece["id"],
    ]

    removed = client.delete(
        f"/api/sets/{conjunto['id']}/pieces/{other_piece['id']}"
    )

    assert removed.status_code == 200, removed.get_json()
    assert removed.get_json()["removed"] is True
    assert client.get(f"/api/garments/{other_piece['id']}").status_code == 200
    assert [piece["id"] for piece in open_garment(client, conjunto["id"])["pieces"]] == [
        own_piece["id"]
    ]


def test_add_piece_accepts_only_the_same_brand_type_in_both_directions(client):
    own = create_brand(client, "Taller")
    own_folder = create_folder(client, "Vestidos", brand_id=own["id"])
    own_piece = create_garment(client, "Blusa", own_folder["id"])
    own_set = create_set(client, "Look propio", own_folder["id"], [own_piece["id"]])
    second_own = create_garment(client, "Pollera", own_folder["id"])

    added = client.post(
        f"/api/sets/{own_set['id']}/pieces", json={"garment_id": second_own["id"]}
    )
    assert added.status_code == 201, added.get_json()
    assert added.get_json()["piece"]["brand_type"] == "propia"

    third = create_brand(client, "Terceros", "terceros")
    other_folder = create_folder(client, "Camperas", brand_id=third["id"])
    other_piece = create_garment(client, "Campera", other_folder["id"])
    rejected = client.post(
        f"/api/sets/{own_set['id']}/pieces", json={"garment_id": other_piece["id"]}
    )
    assert rejected.status_code == 400
    assert rejected.get_json()["error"]["code"] == "SET_PIECE_OTHER_TYPE"

    third_set = create_set(client, "Look ajeno", other_folder["id"], [other_piece["id"]])
    third_piece = create_garment(client, "Camisa", other_folder["id"])
    third_added = client.post(
        f"/api/sets/{third_set['id']}/pieces", json={"garment_id": third_piece["id"]}
    )
    assert third_added.status_code == 201, third_added.get_json()
    assert third_added.get_json()["piece"]["brand_type"] == "terceros"

    own_rejected = client.post(
        f"/api/sets/{third_set['id']}/pieces", json={"garment_id": second_own["id"]}
    )
    assert own_rejected.status_code == 400
    assert own_rejected.get_json()["error"]["code"] == "SET_PIECE_OTHER_TYPE"


def test_removing_a_piece_keeps_the_garment_in_its_folder(client):
    brand = create_brand(client)
    folder = create_folder(client, "Looks", brand_id=brand["id"])
    piece = create_garment(client, "Blusa", folder["id"])
    conjunto = create_set(client, "Look", folder["id"], [piece["id"]])

    removed = client.delete(f"/api/sets/{conjunto['id']}/pieces/{piece['id']}")

    assert removed.status_code == 200
    assert client.get(f"/api/garments/{piece['id']}").status_code == 200
    ids = [item["id"] for item in open_folder(client, folder["id"])["garments"]]
    assert piece["id"] in ids
    assert conjunto["id"] in ids


def test_an_own_set_with_only_third_party_pieces_is_kept_and_can_be_emptied(
    client, app
):
    own = create_brand(client, "Taller")
    own_folder = create_folder(client, "Vestidos", brand_id=own["id"])
    own_piece = create_garment(client, "Blusa", own_folder["id"])
    conjunto = create_set(client, "Look", own_folder["id"], [own_piece["id"]])

    third = create_brand(client, "Terceros", "terceros")
    other_folder = create_folder(client, "Camperas", brand_id=third["id"])
    other_piece = create_garment(client, "Campera", other_folder["id"])
    seed_set_pieces(app, conjunto["id"], [other_piece["id"]])

    opened = open_garment(client, conjunto["id"])
    assert [piece["id"] for piece in opened["pieces"]] == [other_piece["id"]]
    assert opened["pieces"][0]["brand_type"] == "terceros"
    assert client.get(f"/api/garments/{conjunto['id']}").get_json()["stock"] is None

    edited = client.patch(
        f"/api/garments/{conjunto['id']}", json={"name": "Look limpio"}
    )
    assert edited.status_code == 200, edited.get_json()
    assert [piece["id"] for piece in open_garment(client, conjunto["id"])["pieces"]] == [
        other_piece["id"]
    ]

    removed = client.delete(f"/api/sets/{conjunto['id']}/pieces/{other_piece['id']}")

    assert removed.status_code == 200
    assert removed.get_json() == {
        "removed": True,
        "empty": True,
        "remaining": 0,
        "message": "el conjunto quedó vacío",
    }
    kept = open_garment(client, conjunto["id"])
    assert kept["pieces"] == []
    assert client.get(f"/api/garments/{conjunto['id']}").get_json()["stock"] is None
    assert client.get(f"/api/garments/{other_piece['id']}").status_code == 200


def test_a_third_party_set_with_only_own_pieces_is_kept_and_can_be_emptied(
    client, app
):
    third = create_brand(client, "Terceros", "terceros")
    other_folder = create_folder(client, "Camperas", brand_id=third["id"])
    conjunto = create_set(client, "Look vacío", other_folder["id"], [])

    own = create_brand(client, "Taller")
    own_folder = create_folder(client, "Vestidos", brand_id=own["id"])
    own_piece = create_garment(client, "Blusa", own_folder["id"])
    seed_set_pieces(app, conjunto["id"], [own_piece["id"]])

    opened = open_garment(client, conjunto["id"])
    assert [piece["brand_type"] for piece in opened["pieces"]] == ["propia"]
    assert client.get(f"/api/garments/{conjunto['id']}").get_json()["stock"] is None

    removed = client.delete(f"/api/sets/{conjunto['id']}/pieces/{own_piece['id']}")

    assert removed.status_code == 200
    assert removed.get_json()["empty"] is True
    assert open_garment(client, conjunto["id"])["pieces"] == []
    assert client.get(f"/api/garments/{own_piece['id']}").status_code == 200


def test_the_same_garment_belongs_to_two_sets(client):
    brand = create_brand(client)
    folder = create_folder(client, "Looks", brand_id=brand["id"])
    piece = create_garment(client, "Blusa", folder["id"])

    first = create_set(client, "Look uno", folder["id"], [piece["id"]])
    second = create_set(client, "Look dos", folder["id"], [piece["id"]])

    memberships = garment_sets(client, piece["id"])

    assert {item["id"] for item in memberships} == {first["id"], second["id"]}
    assert {item["name"] for item in memberships} == {"Look uno", "Look dos"}
    assert [item["id"] for item in open_garment(client, first["id"])["pieces"]] == [
        piece["id"]
    ]
    assert [item["id"] for item in open_garment(client, second["id"])["pieces"]] == [
        piece["id"]
    ]


def test_open_set_shows_its_ficha_and_pieces_with_photo(client):
    brand = create_brand(client)
    folder = create_folder(client, "Looks", brand_id=brand["id"])
    piece = create_garment(client, "Blusa", folder["id"])
    upload_photo(client, piece["id"])

    conjunto = create_set(
        client,
        "Look",
        folder["id"],
        [piece["id"]],
        description="Con blusa y pollera.",
        photos=(make_image(),),
    )

    opened = open_garment(client, conjunto["id"])

    assert opened["description"] == "Con blusa y pollera."
    assert len(opened["photos"]) == 1
    assert opened["pieces"][0]["photo"] is not None
    assert opened["pieces"][0]["photo"]["url"].startswith("/uploads/")


def test_editing_the_set_keeps_its_pieces_and_photos(client):
    brand = create_brand(client)
    folder = create_folder(client, "Looks", brand_id=brand["id"])
    piece = create_garment(client, "Blusa", folder["id"])
    conjunto = create_set(
        client, "Look", folder["id"], [piece["id"]], photos=(make_image(),)
    )
    original_photo = conjunto["photos"][0]["filename"]

    response = client.patch(
        f"/api/garments/{conjunto['id']}",
        json={"name": "Look nuevo", "description": "Otra descripción."},
    )
    assert response.status_code == 200, response.get_json()

    added = upload_photo(client, conjunto["id"])
    assert added.status_code == 201, added.get_json()

    opened = open_garment(client, conjunto["id"])
    assert opened["name"] == "Look nuevo"
    assert opened["description"] == "Otra descripción."
    assert [item["id"] for item in opened["pieces"]] == [piece["id"]]
    assert {photo["filename"] for photo in opened["photos"]} == {
        original_photo,
        added.get_json()["photo"]["filename"],
    }
    assert opened["talles"] == []
    assert opened["variants"] == []


def test_moving_the_set_keeps_its_pieces(client):
    brand = create_brand(client)
    origin = create_folder(client, "Looks", brand_id=brand["id"])
    destination = create_folder(client, "Feria", brand_id=brand["id"])
    piece = create_garment(client, "Blusa", origin["id"])
    conjunto = create_set(client, "Look", origin["id"], [piece["id"]])

    response = client.patch(
        f"/api/garments/{conjunto['id']}", json={"folder_id": destination["id"]}
    )

    assert response.status_code == 200, response.get_json()
    opened = open_garment(client, conjunto["id"])
    assert opened["folder_id"] == destination["id"]
    assert [item["id"] for item in opened["pieces"]] == [piece["id"]]
    assert [item["name"] for item in open_folder(client, origin["id"])["garments"]] == [
        "Blusa"
    ]
    assert [
        item["name"] for item in open_folder(client, destination["id"])["garments"]
    ] == ["Look"]


def test_moving_a_folder_and_a_garment_keeps_ficha_photos_variants_and_sets(
    client,
):
    brand = create_brand(client)
    root = create_folder(client, "Vestidos", brand_id=brand["id"])
    child = create_folder(client, "Largos", parent_id=root["id"])
    destination = create_folder(client, "Bebés", brand_id=brand["id"])
    looks = create_folder(client, "Looks", brand_id=brand["id"])

    garment = create_garment(
        client,
        "Blusa",
        child["id"],
        description="Manga corta",
        fabric="Algodón",
        talles=[95, 90],
    )
    uploaded = upload_photo(client, garment["id"])
    assert uploaded.status_code == 201, uploaded.get_json()
    create_variant(client, garment["id"], "Rojo")
    conjunto = create_set(client, "Look", looks["id"], [garment["id"]])

    moved_folder = client.patch(
        f"/api/folders/{root['id']}", json={"parent_id": destination["id"]}
    )
    assert moved_folder.status_code == 200, moved_folder.get_json()

    body = open_garment(client, garment["id"])
    assert body["folder_id"] == child["id"]
    assert body["description"] == "Manga corta"
    assert body["fabric"] == "Algodón"
    assert body["talles"] == [90, 95]
    assert len(body["photos"]) == 1
    assert [variant["name"] for variant in body["variants"]] == ["Rojo"]
    assert [item["id"] for item in garment_sets(client, garment["id"])] == [
        conjunto["id"]
    ]
    assert open_folder(client, child["id"])["path"] == [
        "Taller",
        "Bebés",
        "Vestidos",
        "Largos",
    ]

    moved_garment = client.patch(
        f"/api/garments/{garment['id']}", json={"folder_id": destination["id"]}
    )
    assert moved_garment.status_code == 200, moved_garment.get_json()

    moved = open_garment(client, garment["id"])
    assert moved["folder_id"] == destination["id"]
    assert moved["description"] == "Manga corta"
    assert moved["fabric"] == "Algodón"
    assert moved["talles"] == [90, 95]
    assert len(moved["photos"]) == 1
    assert [variant["name"] for variant in moved["variants"]] == ["Rojo"]
    assert [item["id"] for item in garment_sets(client, garment["id"])] == [
        conjunto["id"]
    ]
    assert [item["id"] for item in open_garment(client, conjunto["id"])["pieces"]] == [
        garment["id"]
    ]


def test_deleting_the_set_keeps_its_pieces_in_their_folder(client):
    brand = create_brand(client)
    folder = create_folder(client, "Looks", brand_id=brand["id"])
    piece = create_garment(client, "Blusa", folder["id"])
    conjunto = create_set(client, "Look", folder["id"], [piece["id"]])

    refused = client.delete(f"/api/garments/{conjunto['id']}")
    assert refused.status_code == 409
    assert refused.get_json()["error"]["code"] == "CONFIRMATION_REQUIRED"

    deleted = client.delete(f"/api/garments/{conjunto['id']}?confirm=true")

    assert deleted.status_code == 200
    assert deleted.get_json() == {"deleted": True}
    assert client.get(f"/api/garments/{conjunto['id']}").status_code == 404
    assert client.get(f"/api/garments/{piece['id']}").status_code == 200
    assert [
        item["id"] for item in open_folder(client, folder["id"])["garments"]
    ] == [piece["id"]]
    assert garment_sets(client, piece["id"]) == []


def test_deleting_a_piece_removes_it_from_the_set_and_warns_when_empty(client):
    brand = create_brand(client)
    folder = create_folder(client, "Looks", brand_id=brand["id"])
    first = create_garment(client, "Blusa", folder["id"])
    second = create_garment(client, "Pollera", folder["id"])
    conjunto = create_set(
        client, "Look", folder["id"], [first["id"], second["id"]]
    )

    still_has_pieces = client.delete(f"/api/garments/{first['id']}?confirm=true")

    assert still_has_pieces.status_code == 200
    assert still_has_pieces.get_json() == {"deleted": True}
    assert [item["id"] for item in open_garment(client, conjunto["id"])["pieces"]] == [
        second["id"]
    ]

    emptied = client.delete(f"/api/garments/{second['id']}?confirm=true")

    assert emptied.status_code == 200
    body = emptied.get_json()
    assert body["deleted"] is True
    assert body["emptied_sets"] == [{"id": conjunto["id"], "name": "Look"}]
    opened = open_garment(client, conjunto["id"])
    assert opened["pieces"] == []
    assert client.get(f"/api/garments/{second['id']}").status_code == 404


def test_deleting_a_folder_with_pieces_removes_them_from_their_sets(client, app):
    third_party = create_brand(client, "Terceros", "terceros")
    pieces_folder = create_folder(client, "Camperas", brand_id=third_party["id"])
    piece = create_garment(client, "Campera", pieces_folder["id"])

    own = create_brand(client, "Taller")
    own_folder = create_folder(client, "Looks", brand_id=own["id"])
    helper = create_garment(client, "Blusa", own_folder["id"])
    conjunto = create_set(client, "Look", own_folder["id"], [helper["id"]])
    seed_set_pieces(app, conjunto["id"], [piece["id"]])

    deleted = client.delete(f"/api/folders/{pieces_folder['id']}?confirm=true")

    assert deleted.status_code == 200
    assert deleted.get_json()["emptied_sets"] == [
        {"id": conjunto["id"], "name": "Look"}
    ]
    opened = open_garment(client, conjunto["id"])
    assert opened["pieces"] == []
    assert client.get(f"/api/garments/{piece['id']}").status_code == 404


def test_deleting_a_brand_with_pieces_removes_them_from_their_sets(client, app):
    third_party = create_brand(client, "Terceros", "terceros")
    pieces_folder = create_folder(client, "Camperas", brand_id=third_party["id"])
    piece = create_garment(client, "Campera", pieces_folder["id"])

    own = create_brand(client, "Taller")
    own_folder = create_folder(client, "Looks", brand_id=own["id"])
    other_piece = create_garment(client, "Blusa", own_folder["id"])
    conjunto = create_set(client, "Look", own_folder["id"], [other_piece["id"]])
    seed_set_pieces(app, conjunto["id"], [other_piece["id"], piece["id"]])

    deleted = client.delete(f"/api/brands/{third_party['id']}?confirm=true")

    assert deleted.status_code == 200
    assert "emptied_sets" not in deleted.get_json()
    opened = open_garment(client, conjunto["id"])
    assert [item["id"] for item in opened["pieces"]] == [other_piece["id"]]


def test_a_set_cannot_be_added_as_a_piece(client):
    brand = create_brand(client)
    folder = create_folder(client, "Looks", brand_id=brand["id"])
    piece = create_garment(client, "Blusa", folder["id"])
    first = create_set(client, "Look uno", folder["id"], [piece["id"]])
    second = create_set(client, "Look dos", folder["id"], [piece["id"]])

    created_with_set = client.post(
        "/api/sets",
        json={
            "name": "Look tres",
            "folder_id": folder["id"],
            "piece_ids": [first["id"]],
        },
    )
    added_set = client.post(
        f"/api/sets/{second['id']}/pieces", json={"garment_id": first["id"]}
    )

    for response in (created_with_set, added_set):
        assert response.status_code == 400
        assert response.get_json()["error"] == {
            "code": "SET_PIECE_IS_SET",
            "message": "un conjunto no puede contener otro conjunto",
        }
    assert [item["id"] for item in open_garment(client, second["id"])["pieces"]] == [
        piece["id"]
    ]


def test_an_archived_piece_cannot_be_linked(client, app):
    brand = create_brand(client)
    folder = create_folder(client, "Looks", brand_id=brand["id"])
    piece = create_garment(client, "Blusa", folder["id"])
    archive_garment(app, piece["id"])

    created_with_archived = client.post(
        "/api/sets",
        json={
            "name": "Look",
            "folder_id": folder["id"],
            "piece_ids": [piece["id"]],
        },
    )

    assert created_with_archived.status_code == 400
    assert created_with_archived.get_json()["error"] == {
        "code": "SET_PIECE_ARCHIVED",
        "message": "la prenda está archivada; primero hay que desarchivarla",
    }

    helper = create_garment(client, "Pollera", folder["id"])
    conjunto = create_set(client, "Look válido", folder["id"], [helper["id"]])
    added = client.post(
        f"/api/sets/{conjunto['id']}/pieces", json={"garment_id": piece["id"]}
    )

    assert added.status_code == 400
    assert added.get_json()["error"]["code"] == "SET_PIECE_ARCHIVED"
    assert [item["id"] for item in open_garment(client, conjunto["id"])["pieces"]] == [
        helper["id"]
    ]


def test_add_and_remove_piece_validate_the_ids_and_duplicates(client):
    brand = create_brand(client)
    folder = create_folder(client, "Looks", brand_id=brand["id"])
    first = create_garment(client, "Blusa", folder["id"])
    second = create_garment(client, "Pollera", folder["id"])
    conjunto = create_set(client, "Look", folder["id"], [first["id"]])

    added = client.post(
        f"/api/sets/{conjunto['id']}/pieces", json={"garment_id": second["id"]}
    )
    duplicate = client.post(
        f"/api/sets/{conjunto['id']}/pieces", json={"garment_id": second["id"]}
    )
    unknown_set = client.post(
        "/api/sets/999/pieces", json={"garment_id": second["id"]}
    )
    unknown_piece = client.post(
        f"/api/sets/{conjunto['id']}/pieces", json={"garment_id": 999}
    )

    assert added.status_code == 201, added.get_json()
    assert added.get_json()["piece"]["id"] == second["id"]
    assert duplicate.status_code == 409
    assert duplicate.get_json()["error"]["code"] == "SET_PIECE_DUPLICATE"
    assert unknown_set.status_code == 404
    assert unknown_set.get_json()["error"]["code"] == "SET_NOT_FOUND"
    assert unknown_piece.status_code == 404
    assert unknown_piece.get_json()["error"]["code"] == "GARMENT_NOT_FOUND"

    removed = client.delete(f"/api/sets/{conjunto['id']}/pieces/{first['id']}")
    missing = client.delete(f"/api/sets/{conjunto['id']}/pieces/{first['id']}")

    assert removed.status_code == 200
    assert removed.get_json() == {
        "removed": True,
        "empty": False,
        "remaining": 1,
    }
    assert missing.status_code == 404
    assert missing.get_json()["error"]["code"] == "SET_PIECE_NOT_FOUND"


def test_removing_the_last_piece_returns_the_empty_warning(client):
    brand = create_brand(client)
    folder = create_folder(client, "Looks", brand_id=brand["id"])
    piece = create_garment(client, "Blusa", folder["id"])
    conjunto = create_set(client, "Look", folder["id"], [piece["id"]])

    removed = client.delete(f"/api/sets/{conjunto['id']}/pieces/{piece['id']}")

    assert removed.status_code == 200
    assert removed.get_json() == {
        "removed": True,
        "empty": True,
        "remaining": 0,
        "message": "el conjunto quedó vacío",
    }
    assert open_garment(client, conjunto["id"])["pieces"] == []


def test_creating_a_set_with_more_than_five_photos_is_rejected(client, app):
    brand = create_brand(client)
    folder = create_folder(client, "Looks", brand_id=brand["id"])
    piece = create_garment(client, "Blusa", folder["id"])

    response = client.post(
        "/api/sets",
        data={
            "name": "Look",
            "folder_id": str(folder["id"]),
            "piece_ids": [str(piece["id"])],
            "file": [
                (BytesIO(make_image()), f"foto-{index}.jpg") for index in range(6)
            ],
        },
        content_type="multipart/form-data",
    )

    assert response.status_code == 409
    assert response.get_json()["error"]["code"] == "PHOTO_LIMIT"
    assert response.get_json()["error"]["message"] == "el máximo es cinco"
    assert uploaded_files(app) == set()
    assert [
        item["id"] for item in open_folder(client, folder["id"])["garments"]
    ] == [piece["id"]]


def test_creating_a_set_with_an_invalid_photo_leaves_nothing(client, app):
    brand = create_brand(client)
    folder = create_folder(client, "Looks", brand_id=brand["id"])
    piece = create_garment(client, "Blusa", folder["id"])

    response = client.post(
        "/api/sets",
        data={
            "name": "Look",
            "folder_id": str(folder["id"]),
            "piece_ids": [str(piece["id"])],
            "file": (BytesIO(b"%PDF-1.4\n"), "ficha.pdf"),
        },
        content_type="multipart/form-data",
    )

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "INVALID_IMAGE"
    assert uploaded_files(app) == set()
    assert [
        item["id"] for item in open_folder(client, folder["id"])["garments"]
    ] == [piece["id"]]


def test_garments_sets_endpoint_rejects_unknown_garments(client):
    response = client.get("/api/garments/999/sets")

    assert response.status_code == 404
    assert response.get_json()["error"]["code"] == "GARMENT_NOT_FOUND"
