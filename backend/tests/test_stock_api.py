"""Tests de la API de stock en la ficha, listas y conjuntos (RF-1, 2, 6-14, 19-23, 25, 26, 32)."""

import pytest

from backend.db import db
from backend.models import SetPiece, Stock


def create_brand(client, name="Taller", brand_type="propia"):
    response = client.post("/api/brands", json={"name": name, "type": brand_type})
    assert response.status_code == 201, response.get_json()
    return response.get_json()["brand"]


def create_folder(client, name, *, brand_id):
    response = client.post(
        "/api/folders", json={"name": name, "brand_id": brand_id}
    )
    assert response.status_code == 201, response.get_json()
    return response.get_json()["folder"]


def create_garment(client, name, folder_id, **fields):
    payload = {"name": name, "folder_id": folder_id, **fields}
    response = client.post("/api/garments", json=payload)
    assert response.status_code == 201, response.get_json()
    return response.get_json()["garment"]


def create_variant(client, garment_id, name):
    response = client.post(
        f"/api/garments/{garment_id}/variants", json={"name": name}
    )
    assert response.status_code == 201, response.get_json()
    return response.get_json()["variant"]


def open_garment(client, garment_id):
    response = client.get(f"/api/garments/{garment_id}")
    assert response.status_code == 200, response.get_json()
    return response.get_json()


def save_stock(client, garment_id, *, talle, cantidad, variant_id=None):
    return client.put(
        f"/api/garments/{garment_id}/stock",
        json={"variant_id": variant_id, "talle": talle, "cantidad": cantidad},
    )


def create_set(client, name, *, folder_id, piece_ids):
    response = client.post(
        "/api/sets",
        json={"name": name, "folder_id": folder_id, "piece_ids": piece_ids},
    )
    assert response.status_code == 201, response.get_json()
    return response.get_json()["set"]


def seed_set_pieces(app, set_id, piece_ids):
    """Enlaza piezas directo en la base para los mixtos heredados (RF-68)."""
    with app.app_context():
        SetPiece.query.filter_by(conjunto_id=set_id).delete(synchronize_session=False)
        for position, piece_id in enumerate(piece_ids, start=1):
            db.session.add(
                SetPiece(conjunto_id=set_id, pieza_id=piece_id, position=position)
            )
        db.session.commit()


def stored_stock_rows(app, garment_id):
    with app.app_context():
        return Stock.query.filter_by(prenda_id=garment_id).count()


def folder_garments(client, folder_id):
    response = client.get(f"/api/folders/{folder_id}")
    assert response.status_code == 200, response.get_json()
    return response.get_json()["garments"]


def archived_garments(client):
    response = client.get("/api/archived")
    assert response.status_code == 200, response.get_json()
    return response.get_json()["garments"]


def summary_of(stock):
    """Las tres claves del resumen, para comparar ficha y listas (RF-21, RF-25)."""
    return {key: stock[key] for key in ("total", "state", "label")}


def stock_cell(stock, *, talle, variant_id=None):
    """Una celda sin fila guardada se lee como 0 (el backend no materializa la grilla)."""
    for row in stock["rows"]:
        if row["variant_id"] == variant_id and row["talle"] == talle:
            return row["cantidad"]
    return 0


def make_garment(client, *, talles=(90,), brand_type="propia"):
    brand = create_brand(client, brand_type=brand_type)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])
    return create_garment(client, "Blusa", folder["id"], talles=list(talles))


def test_open_own_garment_returns_an_empty_editable_stock(client):
    garment = make_garment(client, talles=(85, 90, 95))

    stock = open_garment(client, garment["id"])["stock"]

    assert stock == {
        "rows": [],
        "total": 0,
        "state": "sin_stock",
        "label": "Sin stock",
        "editable": True,
    }


def test_save_quantity_returns_the_cell_and_summary_and_reopening_keeps_it(client):
    garment = make_garment(client)

    response = save_stock(client, garment["id"], talle=90, cantidad=5)

    assert response.status_code == 200, response.get_json()
    body = response.get_json()
    assert body["cell"] == {"variant_id": None, "talle": 90, "cantidad": 5}
    assert body["stock"] == {
        "total": 5,
        "state": "poco_stock",
        "label": "Poco stock",
    }

    stock = open_garment(client, garment["id"])["stock"]
    assert stock["total"] == 5
    assert stock["state"] == "poco_stock"
    assert stock["label"] == "Poco stock"
    assert stock["rows"] == [{"variant_id": None, "talle": 90, "cantidad": 5}]


def test_save_zero_is_accepted_and_updates_an_existing_row(client):
    garment = make_garment(client)
    save_stock(client, garment["id"], talle=90, cantidad=5)

    response = save_stock(client, garment["id"], talle=90, cantidad=0)

    assert response.status_code == 200, response.get_json()
    assert response.get_json()["cell"]["cantidad"] == 0
    stock = open_garment(client, garment["id"])["stock"]
    assert stock_cell(stock, talle=90) == 0
    assert stock["total"] == 0
    assert stock["state"] == "sin_stock"


@pytest.mark.parametrize(
    ("cantidad", "code"),
    [
        (-1, "STOCK_NEGATIVE"),
        ("-3", "STOCK_NEGATIVE"),
        (2.5, "STOCK_DECIMAL"),
        ("2,5", "STOCK_DECIMAL"),
        ("2.5", "STOCK_DECIMAL"),
        ("dos", "STOCK_NOT_A_NUMBER"),
        (None, "STOCK_NOT_A_NUMBER"),
        ("", "STOCK_EMPTY"),
        ("   ", "STOCK_EMPTY"),
    ],
)
def test_invalid_quantities_are_rejected_and_keep_the_previous_value(
    client, cantidad, code
):
    garment = make_garment(client)
    save_stock(client, garment["id"], talle=90, cantidad=5)

    response = save_stock(client, garment["id"], talle=90, cantidad=cantidad)

    assert response.status_code == 400
    error = response.get_json()["error"]
    assert error["code"] == code
    assert error["message"]
    stock = open_garment(client, garment["id"])["stock"]
    assert stock_cell(stock, talle=90) == 5
    assert stock["total"] == 5


def test_large_quantities_are_accepted_without_a_maximum(client):
    garment = make_garment(client)

    response = save_stock(client, garment["id"], talle=90, cantidad=9999)

    assert response.status_code == 200, response.get_json()
    assert response.get_json()["cell"]["cantidad"] == 9999
    stock = open_garment(client, garment["id"])["stock"]
    assert stock_cell(stock, talle=90) == 9999
    assert stock["total"] == 9999
    assert stock["state"] == "con_stock"


def test_unvariant_row_is_created_once_and_zero_does_not_create_it(client):
    garment = make_garment(client)

    zero = save_stock(client, garment["id"], talle=90, cantidad=0)
    assert zero.status_code == 200, zero.get_json()
    assert open_garment(client, garment["id"])["stock"]["rows"] == []

    save_stock(client, garment["id"], talle=90, cantidad=0)
    assert open_garment(client, garment["id"])["stock"]["rows"] == []

    first = save_stock(client, garment["id"], talle=90, cantidad=3)
    second = save_stock(client, garment["id"], talle=90, cantidad=4)

    assert first.status_code == 200, first.get_json()
    assert second.status_code == 200, second.get_json()
    stock = open_garment(client, garment["id"])["stock"]
    assert stock["rows"] == [{"variant_id": None, "talle": 90, "cantidad": 4}]
    assert stock["total"] == 4


def test_adding_the_first_variant_keeps_the_unvariant_stock(client):
    garment = make_garment(client)
    save_stock(client, garment["id"], talle=90, cantidad=3)

    rojo = create_variant(client, garment["id"], "Rojo")

    stock = open_garment(client, garment["id"])["stock"]
    assert stock_cell(stock, talle=90) == 3
    assert stock_cell(stock, talle=90, variant_id=rojo["id"]) == 0
    assert stock["total"] == 3

    save_stock(client, garment["id"], variant_id=rojo["id"], talle=90, cantidad=2)

    stock = open_garment(client, garment["id"])["stock"]
    assert stock_cell(stock, talle=90) == 3
    assert stock_cell(stock, talle=90, variant_id=rojo["id"]) == 2
    assert stock["total"] == 5


def test_unvariant_row_cannot_be_created_after_variants_exist(client):
    garment = make_garment(client)
    create_variant(client, garment["id"], "Rojo")

    response = save_stock(client, garment["id"], talle=90, cantidad=1)

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "STOCK_NO_UNVARIANT_ROW"
    assert open_garment(client, garment["id"])["stock"]["rows"] == []


def test_adding_a_size_reads_zero_in_every_variant_and_the_unvariant_row(client):
    garment = make_garment(client, talles=(90,))
    save_stock(client, garment["id"], talle=90, cantidad=3)
    rojo = create_variant(client, garment["id"], "Rojo")
    save_stock(client, garment["id"], variant_id=rojo["id"], talle=90, cantidad=2)

    response = client.patch(
        f"/api/garments/{garment['id']}", json={"talles": [90, 95]}
    )
    assert response.status_code == 200, response.get_json()

    stock = open_garment(client, garment["id"])["stock"]
    assert stock_cell(stock, talle=90) == 3
    assert stock_cell(stock, talle=90, variant_id=rojo["id"]) == 2
    assert stock_cell(stock, talle=95) == 0
    assert stock_cell(stock, talle=95, variant_id=rojo["id"]) == 0
    assert stock["total"] == 5


def test_adding_a_second_variant_reads_zero_without_changing_stock(client):
    garment = make_garment(client)
    rojo = create_variant(client, garment["id"], "Rojo")
    save_stock(client, garment["id"], variant_id=rojo["id"], talle=90, cantidad=4)

    azul = create_variant(client, garment["id"], "Azul")

    stock = open_garment(client, garment["id"])["stock"]
    assert stock_cell(stock, talle=90, variant_id=azul["id"]) == 0
    assert stock_cell(stock, talle=90, variant_id=rojo["id"]) == 4
    assert stock["total"] == 4


def test_renaming_a_variant_keeps_its_stock(client):
    garment = make_garment(client)
    rojo = create_variant(client, garment["id"], "Rojo")
    save_stock(client, garment["id"], variant_id=rojo["id"], talle=90, cantidad=4)

    response = client.patch(
        f"/api/variants/{rojo['id']}", json={"name": "Rojo coral"}
    )
    assert response.status_code == 200, response.get_json()

    stock = open_garment(client, garment["id"])["stock"]
    assert stock_cell(stock, talle=90, variant_id=rojo["id"]) == 4
    assert stock["total"] == 4


def test_archiving_and_unarchiving_keeps_the_quantities_and_label(client):
    garment = make_garment(client)
    save_stock(client, garment["id"], talle=90, cantidad=7)

    archived = client.post(f"/api/garments/{garment['id']}/archive")
    assert archived.status_code == 200, archived.get_json()
    stock = open_garment(client, garment["id"])["stock"]
    assert stock_cell(stock, talle=90) == 7
    assert stock["total"] == 7
    assert stock["label"] == "Con stock"

    unarchived = client.post(f"/api/garments/{garment['id']}/unarchive")
    assert unarchived.status_code == 200, unarchived.get_json()
    stock = open_garment(client, garment["id"])["stock"]
    assert stock_cell(stock, talle=90) == 7
    assert stock["label"] == "Con stock"


def test_size_outside_the_ficha_is_rejected(client):
    garment = make_garment(client, talles=(90,))

    response = save_stock(client, garment["id"], talle=95, cantidad=2)

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "STOCK_UNKNOWN_SIZE"
    assert open_garment(client, garment["id"])["stock"]["rows"] == []


def test_variant_from_another_garment_is_rejected(client):
    garment = make_garment(client)
    other = create_garment(
        client, "Otra", garment["folder_id"], talles=[90]
    )
    other_variant = create_variant(client, other["id"], "Rojo")

    response = save_stock(
        client,
        garment["id"],
        variant_id=other_variant["id"],
        talle=90,
        cantidad=2,
    )

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "STOCK_UNKNOWN_VARIANT"
    assert open_garment(client, garment["id"])["stock"]["rows"] == []


def test_set_has_no_stock_and_rejects_editing(client):
    brand = create_brand(client)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])
    piece = create_garment(client, "Blusa", folder["id"], talles=[90])
    response = client.post(
        "/api/sets",
        json={
            "name": "Conjunto",
            "folder_id": folder["id"],
            "piece_ids": [piece["id"]],
        },
    )
    assert response.status_code == 201, response.get_json()
    conjunto = response.get_json()["set"]

    assert open_garment(client, conjunto["id"])["stock"] == {
        "total": 0,
        "state": "sin_stock",
        "label": "Sin stock",
        "rows": [],
        "editable": False,
    }

    response = save_stock(client, conjunto["id"], talle=90, cantidad=2)

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "STOCK_ON_SET"


def test_third_party_garment_shows_ficha_tecnica_and_rejects_stock(client):
    garment = make_garment(client, talles=(90,), brand_type="terceros")

    stock = open_garment(client, garment["id"])["stock"]

    assert stock == {
        "rows": [],
        "total": 0,
        "state": "ficha_tecnica",
        "label": "Ficha técnica",
        "editable": False,
    }

    response = save_stock(client, garment["id"], talle=90, cantidad=1)

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "STOCK_ON_THIRD_PARTY"


def test_responses_do_not_expose_author_or_history(client):
    garment = make_garment(client)

    opened = open_garment(client, garment["id"])
    saved = save_stock(client, garment["id"], talle=90, cantidad=1).get_json()

    assert "author" not in opened
    assert "history" not in opened
    assert "author" not in opened["stock"]
    assert "history" not in opened["stock"]
    assert "author" not in saved["cell"]
    assert "history" not in saved["cell"]
    assert "author" not in saved["stock"]
    assert "history" not in saved["stock"]


def test_unknown_garment_rejects_stock(client):
    response = save_stock(client, 999, talle=90, cantidad=1)

    assert response.status_code == 404
    assert response.get_json()["error"]["code"] == "GARMENT_NOT_FOUND"


def test_set_total_is_the_minimum_of_its_own_pieces(client):
    brand = create_brand(client)
    folder = create_folder(client, "Looks", brand_id=brand["id"])
    eight = create_garment(client, "Blusa", folder["id"], talles=[90])
    three = create_garment(client, "Pollera", folder["id"], talles=[90])
    save_stock(client, eight["id"], talle=90, cantidad=8)
    save_stock(client, three["id"], talle=90, cantidad=3)
    conjunto = create_set(
        client, "Look", folder_id=folder["id"], piece_ids=[eight["id"], three["id"]]
    )

    stock = open_garment(client, conjunto["id"])["stock"]

    assert stock == {
        "total": 3,
        "state": "poco_stock",
        "label": "Poco stock",
        "rows": [],
        "editable": False,
    }


def test_set_ignores_third_party_pieces(client, app):
    own_brand = create_brand(client)
    own_folder = create_folder(client, "Looks", brand_id=own_brand["id"])
    own_piece = create_garment(client, "Blusa", own_folder["id"], talles=[90])
    save_stock(client, own_piece["id"], talle=90, cantidad=8)

    other_brand = create_brand(client, "Terceros", brand_type="terceros")
    other_folder = create_folder(client, "Ajena", brand_id=other_brand["id"])
    other_piece = create_garment(client, "Prestada", other_folder["id"])
    conjunto = create_set(
        client,
        "Look",
        folder_id=own_folder["id"],
        piece_ids=[own_piece["id"]],
    )
    seed_set_pieces(app, conjunto["id"], [own_piece["id"], other_piece["id"]])

    stock = open_garment(client, conjunto["id"])["stock"]

    assert stock["total"] == 8
    assert stock["label"] == "Con stock"
    assert stored_stock_rows(app, conjunto["id"]) == 0


def test_set_with_a_single_own_piece_uses_its_total(client):
    brand = create_brand(client)
    folder = create_folder(client, "Looks", brand_id=brand["id"])
    piece = create_garment(client, "Blusa", folder["id"], talles=[90])
    save_stock(client, piece["id"], talle=90, cantidad=4)
    conjunto = create_set(
        client, "Look", folder_id=folder["id"], piece_ids=[piece["id"]]
    )

    stock = open_garment(client, conjunto["id"])["stock"]

    assert stock["total"] == 4
    assert stock["state"] == "poco_stock"
    assert stock["label"] == "Poco stock"


def test_set_counts_an_archived_piece(client):
    brand = create_brand(client)
    folder = create_folder(client, "Looks", brand_id=brand["id"])
    five = create_garment(client, "Blusa", folder["id"], talles=[90])
    eight = create_garment(client, "Pollera", folder["id"], talles=[90])
    save_stock(client, five["id"], talle=90, cantidad=5)
    save_stock(client, eight["id"], talle=90, cantidad=8)
    conjunto = create_set(
        client, "Look", folder_id=folder["id"], piece_ids=[five["id"], eight["id"]]
    )

    archived = client.post(f"/api/garments/{five['id']}/archive")
    assert archived.status_code == 200, archived.get_json()

    opened = open_garment(client, conjunto["id"])
    assert opened["stock"]["total"] == 5
    assert opened["stock"]["label"] == "Poco stock"
    pieces = {piece["id"]: piece for piece in opened["garment"]["pieces"]}
    assert pieces[five["id"]]["archived"] is True


def test_set_with_only_third_party_pieces_has_no_stock(client, app):
    own_brand = create_brand(client)
    own_folder = create_folder(client, "Looks", brand_id=own_brand["id"])
    own_piece = create_garment(client, "Blusa", own_folder["id"], talles=[90])
    save_stock(client, own_piece["id"], talle=90, cantidad=8)
    other_brand = create_brand(client, "Terceros", brand_type="terceros")
    other_folder = create_folder(client, "Ajena", brand_id=other_brand["id"])
    other_piece = create_garment(client, "Prestada", other_folder["id"])
    conjunto = create_set(
        client,
        "Look",
        folder_id=own_folder["id"],
        piece_ids=[own_piece["id"]],
    )
    seed_set_pieces(app, conjunto["id"], [other_piece["id"]])

    assert open_garment(client, conjunto["id"])["stock"] is None
    assert stored_stock_rows(app, conjunto["id"]) == 0


def test_set_in_a_third_party_brand_has_no_stock(client, app):
    own_brand = create_brand(client)
    own_folder = create_folder(client, "Vestidos", brand_id=own_brand["id"])
    piece = create_garment(client, "Blusa", own_folder["id"], talles=[90])
    save_stock(client, piece["id"], talle=90, cantidad=8)

    other_brand = create_brand(client, "Terceros", brand_type="terceros")
    other_folder = create_folder(client, "Ajenas", brand_id=other_brand["id"])
    conjunto = create_set(
        client, "Look", folder_id=other_folder["id"], piece_ids=[]
    )
    seed_set_pieces(app, conjunto["id"], [piece["id"]])

    assert open_garment(client, conjunto["id"])["stock"] is None
    assert stored_stock_rows(app, conjunto["id"]) == 0


def test_empty_third_party_set_has_no_stock_and_creates_no_rows(client, app):
    other_brand = create_brand(client, "Terceros", brand_type="terceros")
    other_folder = create_folder(client, "Ajenas", brand_id=other_brand["id"])
    conjunto = create_set(client, "Look vacío", folder_id=other_folder["id"], piece_ids=[])

    opened = open_garment(client, conjunto["id"])
    assert opened["garment"]["pieces"] == []
    assert opened["stock"] is None
    assert stored_stock_rows(app, conjunto["id"]) == 0


def test_empty_set_has_no_stock(client):
    brand = create_brand(client)
    folder = create_folder(client, "Looks", brand_id=brand["id"])
    piece = create_garment(client, "Blusa", folder["id"], talles=[90])
    save_stock(client, piece["id"], talle=90, cantidad=8)
    conjunto = create_set(
        client, "Look", folder_id=folder["id"], piece_ids=[piece["id"]]
    )

    removed = client.delete(f"/api/sets/{conjunto['id']}/pieces/{piece['id']}")
    assert removed.status_code == 200, removed.get_json()
    assert removed.get_json()["empty"] is True

    assert open_garment(client, conjunto["id"])["stock"] is None


@pytest.mark.parametrize(
    ("cantidad", "state", "label"),
    [
        (0, "sin_stock", "Sin stock"),
        (1, "poco_stock", "Poco stock"),
        (6, "poco_stock", "Poco stock"),
        (7, "con_stock", "Con stock"),
    ],
)
def test_stock_thresholds_apply_to_a_garment_and_a_set(
    client, cantidad, state, label
):
    brand = create_brand(client)
    folder = create_folder(client, "Looks", brand_id=brand["id"])
    piece = create_garment(client, "Blusa", folder["id"], talles=[90])
    conjunto = create_set(
        client, "Look", folder_id=folder["id"], piece_ids=[piece["id"]]
    )

    save_stock(client, piece["id"], talle=90, cantidad=cantidad)

    prenda_stock = open_garment(client, piece["id"])["stock"]
    set_stock = open_garment(client, conjunto["id"])["stock"]
    assert (prenda_stock["total"], prenda_stock["state"], prenda_stock["label"]) == (
        cantidad,
        state,
        label,
    )
    assert (set_stock["total"], set_stock["state"], set_stock["label"]) == (
        cantidad,
        state,
        label,
    )


def test_same_summary_in_ficha_folder_and_archived(client):
    brand = create_brand(client)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])
    garment = create_garment(client, "Blusa", folder["id"], talles=[90])
    save_stock(client, garment["id"], talle=90, cantidad=5)
    expected = {"total": 5, "state": "poco_stock", "label": "Poco stock"}

    ficha = open_garment(client, garment["id"])["stock"]
    assert summary_of(ficha) == expected

    in_folder = next(
        item for item in folder_garments(client, folder["id"]) if item["id"] == garment["id"]
    )
    assert in_folder["stock"] == expected

    archived = client.post(f"/api/garments/{garment['id']}/archive")
    assert archived.status_code == 200, archived.get_json()
    in_archived = next(
        item for item in archived_garments(client) if item["id"] == garment["id"]
    )
    assert in_archived["stock"] == expected


def test_folder_list_shows_the_state_of_garments_and_sets(client, app):
    brand = create_brand(client)
    folder = create_folder(client, "Looks", brand_id=brand["id"])
    own = create_garment(client, "Blusa", folder["id"], talles=[90])
    save_stock(client, own["id"], talle=90, cantidad=8)
    conjunto = create_set(
        client, "Look", folder_id=folder["id"], piece_ids=[own["id"]]
    )

    other_brand = create_brand(client, "Terceros", brand_type="terceros")
    other_folder = create_folder(client, "Ajena", brand_id=other_brand["id"])
    other_piece = create_garment(client, "Prestada", other_folder["id"])
    set_without_own = create_set(
        client,
        "Look prestado",
        folder_id=folder["id"],
        piece_ids=[own["id"]],
    )
    seed_set_pieces(app, set_without_own["id"], [other_piece["id"]])

    listed = {item["id"]: item for item in folder_garments(client, folder["id"])}

    assert listed[own["id"]]["stock"] == {
        "total": 8,
        "state": "con_stock",
        "label": "Con stock",
    }
    assert listed[conjunto["id"]]["stock"] == {
        "total": 8,
        "state": "con_stock",
        "label": "Con stock",
    }
    assert listed[set_without_own["id"]]["stock"] is None


def test_third_party_garment_list_shows_ficha_tecnica(client):
    brand = create_brand(client, brand_type="terceros")
    folder = create_folder(client, "Ajena", brand_id=brand["id"])
    create_garment(client, "Prestada", folder["id"])

    item = folder_garments(client, folder["id"])[0]

    assert item["stock"] == {
        "total": 0,
        "state": "ficha_tecnica",
        "label": "Ficha técnica",
    }


def test_garment_deletion_counts_stock_and_deletes_its_rows(client, app):
    garment = make_garment(client)
    save_stock(client, garment["id"], talle=90, cantidad=3)
    rojo = create_variant(client, garment["id"], "Rojo")
    save_stock(client, garment["id"], variant_id=rojo["id"], talle=90, cantidad=4)

    preview = client.get(f"/api/garments/{garment['id']}/deletion-preview")
    refused = client.delete(f"/api/garments/{garment['id']}")

    assert preview.status_code == 200
    assert preview.get_json()["counts"] == {
        "variants": 1,
        "photos": 0,
        "stock": 7,
    }
    assert refused.status_code == 409
    assert refused.get_json()["error"]["code"] == "CONFIRMATION_REQUIRED"
    assert refused.get_json()["counts"]["stock"] == 7
    assert open_garment(client, garment["id"])["stock"]["total"] == 7

    deleted = client.delete(f"/api/garments/{garment['id']}?confirm=true")

    assert deleted.status_code == 200
    with app.app_context():
        assert Stock.query.filter_by(prenda_id=garment["id"]).count() == 0


def test_removing_two_sizes_with_stock_asks_once_and_removes_them_after_confirming(
    client,
):
    garment = make_garment(client, talles=(85, 90, 95))
    save_stock(client, garment["id"], talle=90, cantidad=3)
    save_stock(client, garment["id"], talle=95, cantidad=5)

    refused = client.patch(
        f"/api/garments/{garment['id']}", json={"talles": [85]}
    )

    assert refused.status_code == 409
    body = refused.get_json()
    assert body["error"]["code"] == "CONFIRMATION_REQUIRED"
    assert body["counts"] == {"stock": 8}
    opened = open_garment(client, garment["id"])
    assert opened["garment"]["talles"] == [85, 90, 95]
    assert opened["stock"]["total"] == 8
    assert stock_cell(opened["stock"], talle=90) == 3
    assert stock_cell(opened["stock"], talle=95) == 5

    confirmed = client.patch(
        f"/api/garments/{garment['id']}?confirm=true", json={"talles": [85]}
    )

    assert confirmed.status_code == 200, confirmed.get_json()
    opened = open_garment(client, garment["id"])
    assert opened["garment"]["talles"] == [85]
    assert opened["stock"]["rows"] == []
    assert opened["stock"]["total"] == 0

    readded = client.patch(
        f"/api/garments/{garment['id']}", json={"talles": [85, 90]}
    )
    assert readded.status_code == 200, readded.get_json()
    assert (
        stock_cell(open_garment(client, garment["id"])["stock"], talle=90) == 0
    )


def test_removing_sizes_counts_every_variant_and_the_unvariant_row(client):
    garment = make_garment(client, talles=(90, 95))
    save_stock(client, garment["id"], talle=90, cantidad=3)
    save_stock(client, garment["id"], talle=95, cantidad=5)
    rojo = create_variant(client, garment["id"], "Rojo")
    save_stock(client, garment["id"], variant_id=rojo["id"], talle=90, cantidad=2)

    refused = client.patch(
        f"/api/garments/{garment['id']}", json={"talles": [85]}
    )

    assert refused.status_code == 409
    assert refused.get_json()["counts"] == {"stock": 10}

    confirmed = client.patch(
        f"/api/garments/{garment['id']}?confirm=true", json={"talles": [85]}
    )

    assert confirmed.status_code == 200, confirmed.get_json()
    opened = open_garment(client, garment["id"])
    assert opened["garment"]["talles"] == [85]
    assert opened["stock"]["rows"] == []
    assert opened["stock"]["total"] == 0


def test_removing_a_size_without_stock_needs_no_confirmation(client):
    garment = make_garment(client, talles=(85, 90, 95))
    save_stock(client, garment["id"], talle=90, cantidad=3)

    response = client.patch(
        f"/api/garments/{garment['id']}", json={"talles": [85, 90]}
    )

    assert response.status_code == 200, response.get_json()
    opened = open_garment(client, garment["id"])
    assert opened["garment"]["talles"] == [85, 90]
    assert stock_cell(opened["stock"], talle=90) == 3


def test_removing_a_size_with_rows_at_zero_needs_no_confirmation(client):
    garment = make_garment(client, talles=(90, 95))
    rojo = create_variant(client, garment["id"], "Rojo")
    save_stock(client, garment["id"], variant_id=rojo["id"], talle=95, cantidad=0)

    response = client.patch(
        f"/api/garments/{garment['id']}", json={"talles": [90]}
    )

    assert response.status_code == 200, response.get_json()
    opened = open_garment(client, garment["id"])
    assert opened["garment"]["talles"] == [90]
    assert all(row["talle"] != 95 for row in opened["stock"]["rows"])


def test_seeded_stock_rows_of_a_third_party_garment_are_ignored_everywhere(
    client, app
):
    brand = create_brand(client, "Terceros", "terceros")
    folder = create_folder(client, "Ajenos", brand_id=brand["id"])
    garment = create_garment(client, "Blusa", folder["id"], talles=[90])
    with app.app_context():
        db.session.add(
            Stock(
                prenda_id=garment["id"],
                variante_id=None,
                variante_key=0,
                talle=90,
                cantidad=8,
            )
        )
        db.session.commit()

    ficha = open_garment(client, garment["id"])["stock"]
    folder_body = client.get(f"/api/folders/{folder['id']}").get_json()
    searched = client.get("/api/search", query_string={"q": "Blusa"}).get_json()
    client.post(f"/api/garments/{garment['id']}/archive")
    archived = archived_garments(client)
    garment_counts = client.get(
        f"/api/garments/{garment['id']}/deletion-preview"
    ).get_json()["counts"]
    brand_counts = client.get(
        f"/api/brands/{brand['id']}/deletion-preview"
    ).get_json()["counts"]
    folder_counts = client.get(
        f"/api/folders/{folder['id']}/deletion-preview"
    ).get_json()["counts"]

    ficha_tecnica = {
        "rows": [],
        "total": 0,
        "state": "ficha_tecnica",
        "label": "Ficha técnica",
        "editable": False,
    }
    assert ficha == ficha_tecnica
    assert folder_body["garments"][0]["stock"] == summary_of(ficha_tecnica)
    assert archived[0]["stock"] == summary_of(ficha_tecnica)
    assert searched["results"][0]["stock"] == summary_of(ficha_tecnica)
    assert garment_counts["stock"] == 0
    assert brand_counts["stock"] == 0
    assert folder_counts["stock"] == 0
    with app.app_context():
        assert Stock.query.count() == 1


def make_unique_garment(client, *, brand_type="propia"):
    brand = create_brand(client, brand_type=brand_type)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])
    return create_garment(client, "Blusa", folder["id"], size_mode="unique")


def test_a_unique_garment_saves_and_reads_the_unique_column(client):
    garment = make_unique_garment(client)

    response = save_stock(client, garment["id"], talle=0, cantidad=5)

    assert response.status_code == 200, response.get_json()
    assert response.get_json()["cell"] == {
        "variant_id": None,
        "talle": 0,
        "cantidad": 5,
    }
    assert response.get_json()["stock"] == {
        "total": 5,
        "state": "poco_stock",
        "label": "Poco stock",
    }
    opened = open_garment(client, garment["id"])
    assert opened["garment"]["size_mode"] == "unique"
    assert opened["stock"]["rows"] == [
        {"variant_id": None, "talle": 0, "cantidad": 5}
    ]


def test_a_unique_garment_rejects_a_numeric_size(client):
    garment = make_unique_garment(client)

    response = save_stock(client, garment["id"], talle=90, cantidad=2)

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "STOCK_UNKNOWN_SIZE"
    assert open_garment(client, garment["id"])["stock"]["rows"] == []


def test_a_numeric_garment_rejects_the_unique_column(client):
    garment = make_garment(client, talles=(90,))

    response = save_stock(client, garment["id"], talle=0, cantidad=2)

    assert response.status_code == 400
    assert response.get_json()["error"]["code"] == "STOCK_UNKNOWN_SIZE"
    assert open_garment(client, garment["id"])["stock"]["rows"] == []


@pytest.mark.parametrize(
    ("cantidad", "state", "label"),
    [
        (0, "sin_stock", "Sin stock"),
        (1, "poco_stock", "Poco stock"),
        (6, "poco_stock", "Poco stock"),
        (7, "con_stock", "Con stock"),
    ],
)
def test_the_unique_column_uses_the_same_thresholds(
    client, cantidad, state, label
):
    garment = make_unique_garment(client)

    save_stock(client, garment["id"], talle=0, cantidad=cantidad)

    stock = open_garment(client, garment["id"])["stock"]
    assert (stock["total"], stock["state"], stock["label"]) == (
        cantidad,
        state,
        label,
    )


def test_a_unique_garment_keeps_the_unvariant_row_and_its_variants(client):
    garment = make_unique_garment(client)

    zero = save_stock(client, garment["id"], talle=0, cantidad=0)
    assert zero.status_code == 200, zero.get_json()
    assert open_garment(client, garment["id"])["stock"]["rows"] == []

    save_stock(client, garment["id"], talle=0, cantidad=3)
    rojo = create_variant(client, garment["id"], "Rojo")
    save_stock(client, garment["id"], variant_id=rojo["id"], talle=0, cantidad=2)

    stock = open_garment(client, garment["id"])["stock"]
    assert stock["rows"] == [
        {"variant_id": rojo["id"], "talle": 0, "cantidad": 2},
        {"variant_id": None, "talle": 0, "cantidad": 3},
    ]
    assert stock["total"] == 5


def test_a_unique_third_party_garment_still_shows_ficha_tecnica(client):
    garment = make_unique_garment(client, brand_type="terceros")

    stock = open_garment(client, garment["id"])["stock"]

    assert stock == {
        "rows": [],
        "total": 0,
        "state": "ficha_tecnica",
        "label": "Ficha técnica",
        "editable": False,
    }
    assert open_garment(client, garment["id"])["garment"]["size_mode"] == "unique"
