"""Tests del endpoint global `GET /api/search` (RF-1 a RF-28, RNF-2, RF-24).

Cada test crea sus datos por la API, igual que lo haría el celular, y comprueba
el contrato de la respuesta y que el snapshot se arme de nuevo en cada pedido.
"""

from backend.db import db
from backend.models import Photo, Variant
from backend.services import errors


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
        json={"name": name, "folder_id": folder_id, "piece_ids": piece_ids},
    )
    assert response.status_code == 201, response.get_json()
    return response.get_json()["set"]


def create_variant(client, garment_id, name):
    response = client.post(
        f"/api/garments/{garment_id}/variants", json={"name": name}
    )
    assert response.status_code == 201, response.get_json()
    return response.get_json()["variant"]


def save_stock(client, garment_id, *, talle, cantidad, variant_id=None):
    response = client.put(
        f"/api/garments/{garment_id}/stock",
        json={"variant_id": variant_id, "talle": talle, "cantidad": cantidad},
    )
    assert response.status_code == 200, response.get_json()
    return response.get_json()["stock"]


def add_photo(app, garment_id, filename):
    with app.app_context():
        db.session.add(
            Photo(garment_id=garment_id, variant_id=None, filename=filename, position=1)
        )
        db.session.commit()


def add_variant(app, garment_id, name):
    with app.app_context():
        db.session.add(
            Variant(garment_id=garment_id, name=name, name_key=name.lower())
        )
        db.session.commit()


def search(client, **params):
    """Pide `/api/search` enviando los valores repetidos como parámetros repetidos."""
    query = []
    for key, value in params.items():
        if isinstance(value, (list, tuple)):
            query.extend((key, item) for item in value)
        else:
            query.append((key, value))
    response = client.get("/api/search", query_string=query)
    assert response.status_code == 200, response.get_json()
    return response.get_json()


def names(body):
    return [item["garment"]["name"] for item in body["results"]]


def ids(body):
    return [item["garment"]["id"] for item in body["results"]]


# --- Snapshot nuevo en cada pedido ------------------------------------------


def test_a_new_garment_appears_in_the_next_search_without_restart(client):
    brand = create_brand(client)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])

    first = search(client, q="Camisa")
    assert first["total"] == 0

    created = create_garment(client, "Camisa", folder["id"])

    second = search(client, q="Camisa")
    assert second["total"] == 1
    assert ids(second) == [created["id"]]


def test_archived_and_deleted_garments_leave_the_next_search(client):
    brand = create_brand(client)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])
    blusa = create_garment(client, "Blusa", folder["id"])
    camisa = create_garment(client, "Camisa", folder["id"])

    assert ids(search(client, q="blusa")) == [blusa["id"]]

    archived = client.post(f"/api/garments/{blusa['id']}/archive")
    assert archived.status_code == 200, archived.get_json()
    assert search(client, q="blusa")["total"] == 0

    deleted = client.delete(f"/api/garments/{camisa['id']}?confirm=true")
    assert deleted.status_code == 200, deleted.get_json()
    assert search(client, q="camisa")["total"] == 0


def test_search_without_text_or_filters_returns_everything_in_name_order(client):
    brand = create_brand(client)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])
    blusa = create_garment(client, "Blusa", folder["id"])
    create_garment(client, "Vestido", folder["id"])
    create_garment(client, "Pollera", folder["id"])
    create_set(client, "Look", folder["id"], [blusa["id"]])
    camisa = create_garment(client, "Camisa", folder["id"])
    assert client.post(f"/api/garments/{camisa['id']}/archive").status_code == 200

    body = search(client)

    assert names(body) == ["Blusa", "Look", "Pollera", "Vestido"]
    assert body["total"] == 4
    assert body["total"] == len(body["results"])


# --- Filtros combinados ------------------------------------------------------


def test_brand_filter_sums_and_brand_with_size_requires_both(client):
    propio = create_brand(client, "Taller")
    otro = create_brand(client, "Proveedor", "terceros")
    folder_a = create_folder(client, "Vestidos", brand_id=propio["id"])
    folder_b = create_folder(client, "Ropa", brand_id=otro["id"])
    a90 = create_garment(client, "Blusa A", folder_a["id"], talles=[90])
    create_garment(client, "Blusa A2", folder_a["id"], talles=[95])
    create_garment(client, "Blusa B", folder_b["id"], talles=[90])

    union = search(client, brand=[propio["id"], otro["id"]])
    both = search(client, brand=[propio["id"]], size=[90])
    sizes = search(client, size=[90, 95])

    assert union["total"] == 3
    assert both["total"] == 1
    assert ids(both) == [a90["id"]]
    assert sizes["total"] == 3


def test_unique_size_filter_matches_unique_garments_in_both_brand_types(client):
    propio = create_brand(client, "Taller")
    tercero = create_brand(client, "Proveedor", "terceros")
    folder_a = create_folder(client, "Vestidos", brand_id=propio["id"])
    folder_b = create_folder(client, "Ropa", brand_id=tercero["id"])
    numeric = create_garment(client, "Blusa", folder_a["id"], talles=[90])
    unique_own = create_garment(
        client, "Camisa", folder_a["id"], size_mode="unique"
    )
    unique_third = create_garment(
        client, "Pollera", folder_b["id"], size_mode="unique"
    )
    conjunto = create_set(client, "Look", folder_a["id"], [numeric["id"]])

    only_unique = search(client, size="unico")
    only_numeric = search(client, size=90)
    both = search(client, size=[90, "unico"])

    assert sorted(ids(only_unique)) == sorted(
        [unique_own["id"], unique_third["id"]]
    )
    assert conjunto["id"] not in ids(both)
    assert ids(only_numeric) == [numeric["id"]]
    assert sorted(ids(both)) == sorted(
        [numeric["id"], unique_own["id"], unique_third["id"]]
    )


def test_filter_size_options_are_labeled_and_offer_unique_when_it_exists(client):
    propio = create_brand(client, "Taller")
    folder = create_folder(client, "Vestidos", brand_id=propio["id"])
    create_garment(client, "Blusa", folder["id"], talles=[90, 95])
    create_garment(client, "Camisa", folder["id"], size_mode="unique")

    sizes = search(client)["filters"]["sizes"]

    assert sizes == [
        {"value": 90, "label": "90"},
        {"value": 95, "label": "95"},
        {"value": "unico", "label": "Único"},
    ]


def test_an_archived_unique_garment_does_not_offer_the_unique_option(client):
    propio = create_brand(client, "Taller")
    folder = create_folder(client, "Vestidos", brand_id=propio["id"])
    garment = create_garment(
        client, "Camisa", folder["id"], size_mode="unique"
    )
    assert (
        client.post(f"/api/garments/{garment['id']}/archive").status_code == 200
    )

    sizes = search(client)["filters"]["sizes"]

    assert sizes == []



def test_text_and_all_six_filters_combine_with_and(client, app):
    propio = create_brand(client, "Taller")
    tercero = create_brand(client, "Proveedor", "terceros")
    vestidos = create_folder(client, "Vestidos", brand_id=propio["id"])
    largos = create_folder(client, "Largos", parent_id=vestidos["id"])
    ropa = create_folder(client, "Ropa", brand_id=tercero["id"])

    def seeded(
        name,
        folder_id,
        *,
        description="Rojo",
        talles=(90,),
        variant_name="Bebé",
        talle=90,
        cantidad=2,
    ):
        created = create_garment(
            client,
            name,
            folder_id,
            description=description,
            fabric="Lino",
            talles=list(talles),
        )
        variant = create_variant(client, created["id"], variant_name)
        save_stock(
            client,
            created["id"],
            talle=talle,
            cantidad=cantidad,
            variant_id=variant["id"],
        )
        return created

    target = seeded("Blusa", largos["id"])
    seeded("Blusa", largos["id"], description="Verde")  # texto
    seeded("Blusa", vestidos["id"])  # carpeta
    seeded("Blusa", largos["id"], variant_name="Rojo")  # variante
    seeded("Blusa", largos["id"], talles=(95,), talle=95)  # talle
    seeded("Blusa", largos["id"], cantidad=9)  # estado
    third = create_garment(
        client, "Blusa", ropa["id"], description="Rojo", fabric="Lino", talles=[90]
    )
    add_variant(app, third["id"], "Bebé")  # tipo de marca

    body = search(
        client,
        q="blusa rojo",
        brand=propio["id"],
        brand_type="propia",
        folder=largos["id"],
        variant="bebe",
        size=90,
        state="poco_stock",
    )

    assert body["total"] == 1
    assert ids(body) == [target["id"]]


def test_folder_filter_includes_subfolders_and_overlapping_folders_once(client):
    brand = create_brand(client)
    root = create_folder(client, "Vestidos", brand_id=brand["id"])
    child = create_folder(client, "Largos", parent_id=root["id"])
    grandchild = create_folder(client, "Verano", parent_id=child["id"])
    create_garment(client, "Blusa", root["id"])
    create_garment(client, "Camisa", child["id"])
    create_garment(client, "Pollera", grandchild["id"])

    whole_tree = search(client, folder=[root["id"]])
    overlapped = search(client, folder=[root["id"], child["id"]])

    assert whole_tree["total"] == 3
    assert overlapped["total"] == 3
    assert len(ids(overlapped)) == len(set(ids(overlapped))) == 3


def test_variant_filter_matches_both_spellings_once_and_excludes_rojito(client):
    brand = create_brand(client)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])
    bebe = create_garment(client, "Blusa", folder["id"])
    create_variant(client, bebe["id"], "Bebé")
    create_variant(client, bebe["id"], "Bebe")
    rojito = create_garment(client, "Camisa", folder["id"])
    create_variant(client, rojito["id"], "Rojito")
    create_garment(client, "Pollera sin variante", folder["id"])

    body = search(client, variant="bebe")

    assert ids(body) == [bebe["id"]]
    assert len(body["results"]) == 1
    variant_options = body["filters"]["variants"]
    assert [option["key"] for option in variant_options] == ["bebe", "rojito"]
    assert variant_options[0]["label"] == "Bebé"
    assert all(option["label"] != "Sin variante" for option in variant_options)


def test_state_filter_excludes_sets_without_state_and_third_party_garments(client):
    propio = create_brand(client, "Taller")
    tercero = create_brand(client, "Proveedor", "terceros")
    own_folder = create_folder(client, "Vestidos", brand_id=propio["id"])
    third_folder = create_folder(client, "Ropa", brand_id=tercero["id"])
    propia = create_garment(client, "Blusa propia", own_folder["id"], talles=[90])
    save_stock(client, propia["id"], talle=90, cantidad=5)
    third = create_garment(client, "Camisa importada", third_folder["id"])
    conjunto = create_set(
        client, "Conjunto importado", third_folder["id"], [third["id"]]
    )

    only_stock = search(client, state="poco_stock")
    everything = search(client)

    assert ids(only_stock) == [propia["id"]]
    assert everything["total"] == 3
    by_id = {item["garment"]["id"]: item for item in everything["results"]}
    assert by_id[third["id"]]["stock"]["label"] == "Ficha técnica"
    assert by_id[conjunto["id"]]["stock"] is None
    assert search(client, state=["sin_stock", "poco_stock", "con_stock"])["total"] == 1


def test_archived_garments_never_appear_even_when_they_match(client):
    brand = create_brand(client)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])
    garment = create_garment(client, "Blusa", folder["id"], talles=[90])
    save_stock(client, garment["id"], talle=90, cantidad=2)
    assert client.post(f"/api/garments/{garment['id']}/archive").status_code == 200

    assert search(client, q="blusa")["total"] == 0
    assert search(client, size=90)["total"] == 0
    assert search(client, state="poco_stock")["total"] == 0
    assert search(client)["total"] == 0


# --- Forma de los resultados y de las opciones ------------------------------


def test_each_result_carries_garment_path_photo_and_stock(client, app):
    brand = create_brand(client, "Taller")
    vestidos = create_folder(client, "Vestidos", brand_id=brand["id"])
    verano = create_folder(client, "Verano", parent_id=vestidos["id"])
    vestido = create_garment(client, "Vestido", verano["id"], talles=[90])
    save_stock(client, vestido["id"], talle=90, cantidad=4)
    add_photo(app, vestido["id"], "vestido.jpg")
    blusa = create_garment(client, "Blusa", vestidos["id"])

    body = search(client)
    by_id = {item["garment"]["id"]: item for item in body["results"]}

    first = by_id[vestido["id"]]
    assert set(first) == {"garment", "path", "photo", "stock"}
    assert first["garment"] == {
        "id": vestido["id"],
        "name": "Vestido",
        "kind": "prenda",
        "folder_id": verano["id"],
        "size_mode": "numeric",
    }
    assert first["path"] == ["Taller", "Vestidos", "Verano"]
    assert first["photo"] == {
        "url": "/uploads/vestido.jpg",
        "alt": "Foto de Vestido",
    }
    assert first["stock"] == {
        "total": 4,
        "state": "poco_stock",
        "label": "Poco stock",
    }
    assert by_id[blusa["id"]]["photo"] is None


def test_filters_include_all_six_groups(client):
    propio = create_brand(client, "Taller")
    tercero = create_brand(client, "Proveedor", "terceros")
    root = create_folder(client, "Vestidos", brand_id=propio["id"])
    child = create_folder(client, "Largos", parent_id=root["id"])
    garment = create_garment(client, "Blusa", child["id"], talles=[95, 90])
    create_variant(client, garment["id"], "Bebé")
    create_variant(client, garment["id"], "Bebe")
    create_variant(client, garment["id"], "Rojo")

    filters = search(client)["filters"]

    assert {(item["name"], item["type"]) for item in filters["brands"]} == {
        ("Taller", "propia"),
        ("Proveedor", "terceros"),
    }
    assert filters["brand_types"] == [
        {"value": "propia", "label": "Propias"},
        {"value": "terceros", "label": "De terceros"},
    ]
    assert [item["label"] for item in filters["folders"]] == [
        "Taller > Vestidos",
        "Taller > Vestidos > Largos",
    ]
    assert [item["key"] for item in filters["variants"]] == ["bebe", "rojo"]
    assert all(item["label"] != "Sin variante" for item in filters["variants"])
    assert filters["sizes"] == [
        {"value": 90, "label": "90"},
        {"value": 95, "label": "95"},
    ]
    assert filters["states"] == [
        {"value": "sin_stock", "label": "Sin stock"},
        {"value": "poco_stock", "label": "Poco stock"},
        {"value": "con_stock", "label": "Con stock"},
    ]


# --- Texto ------------------------------------------------------------------


def test_a_blank_query_works_like_no_text(client):
    brand = create_brand(client)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])
    create_garment(client, "Blusa", folder["id"])
    create_garment(client, "Vestido", folder["id"])

    assert search(client, q="   ")["total"] == 2
    assert [item["garment"]["name"] for item in search(client, q="  Vestido  ")["results"]] == [
        "Vestido"
    ]


def test_query_words_can_be_in_different_fields(client):
    brand = create_brand(client)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])
    create_garment(
        client, "Blusa", folder["id"], description="Rojo", fabric="Lino"
    )
    create_garment(client, "Pollera", folder["id"], description="Verde")

    assert search(client, q="blusa rojo")["total"] == 1
    assert search(client, q="rojo lino")["total"] == 1
    assert search(client, q="lino blusa")["total"] == 1
    assert search(client, q="sarojo")["total"] == 0


# --- Identificadores y parámetros inválidos ---------------------------------


def test_unknown_brand_or_folder_id_returns_empty_without_error(client):
    brand = create_brand(client)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])
    create_garment(client, "Blusa", folder["id"])

    for params in ({"brand": 999}, {"folder": 999}, {"brand": 999, "size": 90}):
        response = client.get("/api/search", query_string=params)
        assert response.status_code == 200, response.get_json()
        body = response.get_json()
        assert body["results"] == []
        assert body["total"] == 0
        assert body["filters"]["brands"]


def test_invalid_parameters_return_400_with_spanish_messages(client):
    cases = [
        ({"size": "abc"}, errors.SEARCH_INVALID_FILTER),
        ({"brand": "abc"}, errors.SEARCH_INVALID_FILTER),
        ({"folder": "1.5"}, errors.SEARCH_INVALID_FILTER),
        ({"brand_type": "otra"}, errors.SEARCH_INVALID_BRAND_TYPE),
        ({"state": "casi"}, errors.SEARCH_INVALID_STATE),
    ]

    for params, expected in cases:
        response = client.get("/api/search", query_string=params)
        assert response.status_code == 400, response.get_json()
        assert response.get_json() == expected.to_dict()


def test_repeated_parameters_are_not_split_on_commas(client):
    brand = create_brand(client)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])
    garment = create_garment(client, "Blusa", folder["id"])
    create_variant(client, garment["id"], "Rojo, azul")

    assert ids(search(client, variant="Rojo, azul")) == [garment["id"]]
    assert search(client, variant=["Rojo", "azul"])["total"] == 0


def test_search_is_read_only(client, app):
    brand = create_brand(client)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])
    garment = create_garment(
        client,
        "Blusa",
        folder["id"],
        description="Rojo",
        fabric="Lino",
        talles=[90],
    )
    variant = create_variant(client, garment["id"], "Rojo")
    save_stock(
        client,
        garment["id"],
        talle=90,
        cantidad=4,
        variant_id=variant["id"],
    )
    add_photo(app, garment["id"], "blusa.jpg")

    before = client.get(f"/api/garments/{garment['id']}").get_json()
    search(client)
    search(client, q="blusa", size=90, state="poco_stock")
    after = client.get(f"/api/garments/{garment['id']}").get_json()

    assert after == before


# --- Las rutas existentes conservan su forma --------------------------------


def test_existing_routes_keep_their_shape(client):
    brand = create_brand(client)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])
    garment = create_garment(client, "Blusa", folder["id"])
    archived = create_garment(client, "Camisa", folder["id"])
    assert client.post(f"/api/garments/{archived['id']}/archive").status_code == 200
    search(client)

    opened_folder = client.get(f"/api/folders/{folder['id']}")
    assert opened_folder.status_code == 200, opened_folder.get_json()
    assert set(opened_folder.get_json()) == {
        "folder",
        "brand",
        "path",
        "subfolders",
        "garments",
        "pagination",
        "all_folders",
    }
    assert [item["id"] for item in opened_folder.get_json()["garments"]] == [
        garment["id"]
    ]

    opened_brand = client.get(f"/api/brands/{brand['id']}/folders")
    assert opened_brand.status_code == 200, opened_brand.get_json()
    assert set(opened_brand.get_json()) == {
        "folder",
        "brand",
        "path",
        "subfolders",
        "garments",
        "all_folders",
    }

    opened_archive = client.get("/api/archived")
    assert opened_archive.status_code == 200, opened_archive.get_json()
    archived_body = opened_archive.get_json()
    assert set(archived_body) == {"garments"}
    assert set(archived_body["garments"][0]) == {
        "id",
        "name",
        "kind",
        "folder_id",
        "path",
        "stock",
    }
    assert archived_body["garments"][0]["id"] == archived["id"]


def test_third_party_variants_are_ignored_by_the_variant_filter_and_options(
    client, app
):
    own_brand = create_brand(client)
    own_folder = create_folder(client, "Vestidos", brand_id=own_brand["id"])
    own = create_garment(client, "Blusa", own_folder["id"])
    create_variant(client, own["id"], "Rojo")
    other_brand = create_brand(client, "Marca ajena", brand_type="terceros")
    other_folder = create_folder(client, "Ajenos", brand_id=other_brand["id"])
    third = create_garment(client, "Camisa", other_folder["id"])
    add_variant(app, third["id"], "Rojo")
    add_variant(app, third["id"], "Verde")

    red = search(client, variant="Rojo")
    green = search(client, variant="Verde")

    assert ids(red) == [own["id"]]
    assert green["results"] == []
    assert [option["key"] for option in red["filters"]["variants"]] == ["rojo"]


# --- Últimas agregadas de Inicio (T16, RF-18, RF-30) ------------------------


def latest_ids(body):
    return [item["garment"]["id"] for item in body["latest"]]


def test_latest_has_the_result_shape_and_goes_from_newest_to_oldest(client):
    brand = create_brand(client, "Taller")
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])
    blusa = create_garment(client, "Blusa", folder["id"])
    camisa = create_garment(client, "Camisa", folder["id"])
    pollera = create_garment(client, "Pollera", folder["id"])
    vestido = create_garment(client, "Vestido", folder["id"])
    conjunto = create_set(client, "Look", folder["id"], [blusa["id"]])

    body = search(client)

    assert len(body["latest"]) == 4
    assert latest_ids(body) == [
        conjunto["id"],
        vestido["id"],
        pollera["id"],
        camisa["id"],
    ]
    assert body["latest"][0]["garment"]["kind"] == "conjunto"
    for item in body["latest"]:
        assert set(item) == {"garment", "path", "photo", "stock"}
    # El orden de los resultados sigue siendo alfabético, no el de las últimas.
    assert names(body) == ["Blusa", "Camisa", "Look", "Pollera", "Vestido"]


def test_latest_skips_archived_and_promotes_the_next(client):
    brand = create_brand(client)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])
    created = [
        create_garment(client, f"Prenda {index}", folder["id"])
        for index in range(1, 6)
    ]

    assert latest_ids(search(client)) == [
        created[4]["id"],
        created[3]["id"],
        created[2]["id"],
        created[1]["id"],
    ]

    assert client.post(f"/api/garments/{created[4]['id']}/archive").status_code == 200
    assert latest_ids(search(client)) == [
        created[3]["id"],
        created[2]["id"],
        created[1]["id"],
        created[0]["id"],
    ]

    for garment in created:
        assert client.post(f"/api/garments/{garment['id']}/archive").status_code == 200

    body = search(client)
    assert body["latest"] == []
    assert body["results"] == []
    assert body["total"] == 0
    assert [item["name"] for item in body["filters"]["brands"]] == ["Taller"]


def test_latest_does_not_depend_on_text_or_filters(client):
    brand = create_brand(client)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])
    create_garment(client, "Blusa", folder["id"])
    create_garment(client, "Vestido", folder["id"])

    plain = search(client)
    filtered = search(client, q="palabra inexistente")
    brand_filtered = search(client, brand=999)

    assert filtered["results"] == []
    assert filtered["total"] == 0
    assert filtered["latest"] == plain["latest"]
    assert brand_filtered["latest"] == plain["latest"]


def test_filters_brands_decide_both_empty_states_of_home(client):
    empty = search(client)
    assert empty["filters"]["brands"] == []
    assert empty["latest"] == []
    assert empty["total"] == 0

    create_brand(client, "Taller")
    create_brand(client, "Proveedor", "terceros")
    without_garments = search(client)

    assert {(item["name"], item["type"]) for item in without_garments["filters"]["brands"]} == {
        ("Taller", "propia"),
        ("Proveedor", "terceros"),
    }
    assert without_garments["latest"] == []
