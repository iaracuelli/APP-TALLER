"""Tests de la API de insumos (RF-1 a RF-14, RF-39, RF-40, RF-42, RF-43)."""

import pytest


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


def save_stock(client, garment_id, *, talle, cantidad, variant_id=None):
    response = client.put(
        f"/api/garments/{garment_id}/stock",
        json={"variant_id": variant_id, "talle": talle, "cantidad": cantidad},
    )
    assert response.status_code == 200, response.get_json()
    return response.get_json()["stock"]


def add_supply(client, name="Elástico", quantity="2 metros"):
    return client.post("/api/supplies", json={"name": name, "quantity": quantity})


def listed(client):
    response = client.get("/api/supplies")
    assert response.status_code == 200, response.get_json()
    return response.get_json()


def supplies_of(client):
    return listed(client)["supplies"]


def toggle(client, supply_id, bought):
    return client.patch(f"/api/supplies/{supply_id}", json={"bought": bought})


def edit_supply(client, supply_id, **fields):
    return client.patch(f"/api/supplies/{supply_id}", json=fields)


# --- Lista y alta ------------------------------------------------------------


def test_empty_list_returns_no_supplies_and_zero_counts(client):
    body = listed(client)

    assert body == {
        "supplies": [],
        "counts": {"pending": 0, "bought": 0},
    }


def test_create_supply_starts_pending_and_is_added_at_the_end(client):
    add_supply(client, "Botones", "3 botones")

    response = add_supply(client, "Elástico", "2 metros")

    assert response.status_code == 201, response.get_json()
    supply = response.get_json()["supply"]
    assert supply["name"] == "Elástico"
    assert supply["quantity"] == "2 metros"
    assert supply["bought"] is False

    rows = supplies_of(client)
    assert [(row["name"], row["quantity"]) for row in rows] == [
        ("Botones", "3 botones"),
        ("Elástico", "2 metros"),
    ]


def test_create_trims_outer_spaces_of_name_and_quantity(client):
    response = add_supply(client, "  Elástico  ", " 2 metros ")

    assert response.status_code == 201, response.get_json()
    assert response.get_json()["supply"]["name"] == "Elástico"
    assert response.get_json()["supply"]["quantity"] == "2 metros"
    assert supplies_of(client)[0]["name"] == "Elástico"


def test_free_text_quantities_are_kept_as_typed(client):
    add_supply(client, "Ñandú 100 %", "1/2 metro")
    add_supply(client, "Cinta", "2,5 m")

    rows = supplies_of(client)
    assert [(row["name"], row["quantity"]) for row in rows] == [
        ("Ñandú 100 %", "1/2 metro"),
        ("Cinta", "2,5 m"),
    ]


@pytest.mark.parametrize("raw_name", ["", "   "])
def test_empty_name_is_rejected_and_adds_nothing(client, raw_name):
    response = add_supply(client, raw_name, "2 metros")

    assert response.status_code == 400, response.get_json()
    error = response.get_json()["error"]
    assert error["code"] == "SUPPLY_NAME_REQUIRED"
    assert error["message"] == "el nombre es obligatorio"
    assert supplies_of(client) == []


@pytest.mark.parametrize("raw_quantity", ["", "   "])
def test_empty_quantity_is_rejected_and_adds_nothing(client, raw_quantity):
    response = add_supply(client, "Elástico", raw_quantity)

    assert response.status_code == 400, response.get_json()
    error = response.get_json()["error"]
    assert error["code"] == "SUPPLY_QUANTITY_REQUIRED"
    assert error["message"] == "la cantidad es obligatoria"
    assert supplies_of(client) == []


def test_missing_name_and_quantity_are_required(client):
    missing_name = client.post("/api/supplies", json={"quantity": "2 metros"})
    missing_quantity = client.post("/api/supplies", json={"name": "Elástico"})

    assert missing_name.status_code == 400
    assert missing_name.get_json()["error"]["code"] == "SUPPLY_NAME_REQUIRED"
    assert missing_quantity.status_code == 400
    assert missing_quantity.get_json()["error"]["code"] == (
        "SUPPLY_QUANTITY_REQUIRED"
    )
    assert supplies_of(client) == []


def test_name_of_80_is_accepted_and_81_is_rejected(client):
    accepted = add_supply(client, "a" * 80, "x")
    rejected = add_supply(client, "a" * 81, "x")

    assert accepted.status_code == 201, accepted.get_json()
    assert accepted.get_json()["supply"]["name"] == "a" * 80

    assert rejected.status_code == 400, rejected.get_json()
    error = rejected.get_json()["error"]
    assert error["code"] == "SUPPLY_NAME_TOO_LONG"
    assert error["message"] == "el máximo es 80 caracteres"
    assert len(supplies_of(client)) == 1


def test_quantity_of_40_is_accepted_and_41_is_rejected(client):
    accepted = add_supply(client, "Elástico", "a" * 40)
    rejected = add_supply(client, "Elástico", "a" * 41)

    assert accepted.status_code == 201, accepted.get_json()
    assert accepted.get_json()["supply"]["quantity"] == "a" * 40

    assert rejected.status_code == 400, rejected.get_json()
    error = rejected.get_json()["error"]
    assert error["code"] == "SUPPLY_QUANTITY_TOO_LONG"
    assert error["message"] == "el máximo es 40 caracteres"
    assert len(supplies_of(client)) == 1


def test_lengths_are_counted_after_trimming(client):
    accepted = add_supply(client, "  " + "a" * 80 + "  ", "  " + "b" * 40 + "  ")

    assert accepted.status_code == 201, accepted.get_json()
    assert accepted.get_json()["supply"]["name"] == "a" * 80
    assert accepted.get_json()["supply"]["quantity"] == "b" * 40


def test_repeated_names_are_separate_rows(client):
    add_supply(client, "Elástico", "2 metros")
    add_supply(client, "Elástico", "2 metros")
    add_supply(client, "Elástico", "3 metros")

    rows = supplies_of(client)
    assert [(row["name"], row["quantity"]) for row in rows] == [
        ("Elástico", "2 metros"),
        ("Elástico", "2 metros"),
        ("Elástico", "3 metros"),
    ]
    assert len({row["id"] for row in rows}) == 3


# --- Tildar y destildar ------------------------------------------------------


def test_toggle_does_not_ask_for_confirmation_and_moves_group(client):
    first = add_supply(client, "Aguja", "1").get_json()["supply"]
    second = add_supply(client, "Elástico", "2 metros").get_json()["supply"]
    third = add_supply(client, "Tiza", "2").get_json()["supply"]

    marked = toggle(client, second["id"], True)

    assert marked.status_code == 200, marked.get_json()
    assert marked.get_json()["supply"]["bought"] is True
    assert [row["id"] for row in supplies_of(client)] == [
        first["id"],
        third["id"],
        second["id"],
    ]
    assert listed(client)["counts"] == {"pending": 2, "bought": 1}

    unmarked = toggle(client, second["id"], False)

    assert unmarked.status_code == 200, unmarked.get_json()
    assert unmarked.get_json()["supply"]["bought"] is False
    rows = supplies_of(client)
    assert [row["id"] for row in rows] == [
        first["id"],
        second["id"],
        third["id"],
    ]
    assert rows[1]["name"] == "Elástico"
    assert rows[1]["quantity"] == "2 metros"
    assert listed(client)["counts"] == {"pending": 3, "bought": 0}


def test_patch_accepts_bought_name_and_quantity_together(client):
    supply = add_supply(client, "Elástico", "2 metros").get_json()["supply"]

    response = client.patch(
        f"/api/supplies/{supply['id']}",
        json={"bought": True, "name": "Botones", "quantity": "3 botones"},
    )

    assert response.status_code == 200, response.get_json()
    updated = response.get_json()["supply"]
    assert updated["name"] == "Botones"
    assert updated["quantity"] == "3 botones"
    assert updated["bought"] is True


@pytest.mark.parametrize("raw_bought", [1, 0, "true", "false", None, [], {}])
def test_bought_must_be_a_boolean(client, raw_bought):
    supply = add_supply(client).get_json()["supply"]

    response = client.patch(
        f"/api/supplies/{supply['id']}", json={"bought": raw_bought}
    )

    assert response.status_code == 400, response.get_json()
    error = response.get_json()["error"]
    assert error["code"] == "SUPPLY_INVALID_BOUGHT"
    assert supplies_of(client)[0]["bought"] is False


# --- Borrar de a uno ---------------------------------------------------------


def test_delete_requires_confirmation_and_removes_only_that_supply(client):
    first = add_supply(client, "Aguja", "1").get_json()["supply"]
    second = add_supply(client, "Elástico", "2 metros").get_json()["supply"]
    third = add_supply(client, "Tiza", "2").get_json()["supply"]

    refused = client.delete(f"/api/supplies/{second['id']}")

    assert refused.status_code == 409, refused.get_json()
    assert refused.get_json()["error"]["code"] == "CONFIRMATION_REQUIRED"
    assert len(supplies_of(client)) == 3

    deleted = client.delete(f"/api/supplies/{second['id']}?confirm=true")

    assert deleted.status_code == 200, deleted.get_json()
    assert deleted.get_json()["deleted"] is True
    assert [row["id"] for row in supplies_of(client)] == [
        first["id"],
        third["id"],
    ]


def test_delete_of_a_bought_supply_also_requires_confirmation(client):
    supply = add_supply(client, "Elástico", "2 metros").get_json()["supply"]
    toggle(client, supply["id"], True)

    refused = client.delete(f"/api/supplies/{supply['id']}")
    assert refused.status_code == 409
    assert len(supplies_of(client)) == 1

    deleted = client.delete(f"/api/supplies/{supply['id']}?confirm=true")
    assert deleted.status_code == 200
    assert supplies_of(client) == []


# --- Limpiar comprados -------------------------------------------------------


def test_clear_bought_preview_and_confirmation_keep_pending_supplies(client):
    rows = [
        add_supply(client, f"Insumo {index}", "1").get_json()["supply"]
        for index in range(1, 6)
    ]
    for row in rows[:3]:
        toggle(client, row["id"], True)

    preview = client.get("/api/supplies/clear-preview")

    assert preview.status_code == 200, preview.get_json()
    assert preview.get_json() == {"counts": {"bought": 3}}

    refused = client.delete("/api/supplies/bought")

    assert refused.status_code == 409, refused.get_json()
    error = refused.get_json()["error"]
    assert error["code"] == "CONFIRMATION_REQUIRED"
    assert refused.get_json()["counts"] == {"bought": 3}
    assert len(supplies_of(client)) == 5

    cleared = client.delete("/api/supplies/bought?confirm=true")

    assert cleared.status_code == 200, cleared.get_json()
    remaining = supplies_of(client)
    assert [row["id"] for row in remaining] == [rows[3]["id"], rows[4]["id"]]
    assert all(row["bought"] is False for row in remaining)
    assert listed(client)["counts"] == {"pending": 2, "bought": 0}


def test_clear_without_bought_deletes_nothing(client):
    add_supply(client, "Aguja", "1")
    add_supply(client, "Elástico", "2 metros")

    preview = client.get("/api/supplies/clear-preview")
    assert preview.get_json() == {"counts": {"bought": 0}}

    cleared = client.delete("/api/supplies/bought?confirm=true")

    assert cleared.status_code == 200, cleared.get_json()
    assert len(supplies_of(client)) == 2
    assert client.get("/api/supplies/clear-preview").get_json() == {
        "counts": {"bought": 0}
    }


# --- Orden -------------------------------------------------------------------


def test_order_is_pending_first_by_creation_and_toggling_keeps_the_rest(client):
    first = add_supply(client, "Aguja", "1").get_json()["supply"]
    second = add_supply(client, "Elástico", "2 metros").get_json()["supply"]
    third = add_supply(client, "Tiza", "2").get_json()["supply"]

    toggle(client, second["id"], True)
    assert [row["id"] for row in supplies_of(client)] == [
        first["id"],
        third["id"],
        second["id"],
    ]

    toggle(client, first["id"], True)
    assert [row["id"] for row in supplies_of(client)] == [
        third["id"],
        first["id"],
        second["id"],
    ]

    toggle(client, second["id"], False)
    assert [row["id"] for row in supplies_of(client)] == [
        second["id"],
        third["id"],
        first["id"],
    ]


# --- No toca stock, conteos, búsqueda ni autor -------------------------------


def test_creating_supplies_does_not_change_stock_states_or_counts(client):
    brand = create_brand(client)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])
    garment = create_garment(client, "Blusa", folder["id"], talles=[90])
    save_stock(client, garment["id"], talle=90, cantidad=5)

    def snapshot():
        return {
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

    add_supply(client, "Elástico", "2 metros")
    bought = add_supply(client, "Botones", "3 botones").get_json()["supply"]
    toggle(client, bought["id"], True)

    assert snapshot() == before

    client.delete(f"/api/supplies/{bought['id']}?confirm=true")
    assert snapshot() == before


def test_supplies_do_not_appear_in_search(client):
    brand = create_brand(client)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])
    create_garment(client, "Blusa", folder["id"])
    add_supply(client, "Vestido de fiesta", "1")

    response = client.get("/api/search?q=vestido")

    assert response.status_code == 200, response.get_json()
    body = response.get_json()
    assert body["total"] == 0
    assert body["results"] == []


def test_responses_do_not_include_author_or_history(client):
    created = add_supply(client, "Elástico", "2 metros").get_json()["supply"]
    assert set(created) == {"id", "name", "quantity", "bought"}

    body = listed(client)
    assert set(body) == {"supplies", "counts"}
    assert set(body["counts"]) == {"pending", "bought"}
    assert set(body["supplies"][0]) == {"id", "name", "quantity", "bought"}

    preview = client.get("/api/supplies/clear-preview").get_json()
    assert set(preview) == {"counts"}
    assert set(preview["counts"]) == {"bought"}


# --- Edición ----------------------------------------------------------------


def test_edit_supply_changes_name_and_quantity_without_deleting(client):
    supply = add_supply(client, "Elástico", "2 metros").get_json()["supply"]

    response = edit_supply(
        client, supply["id"], name="Botones", quantity="3 botones"
    )

    assert response.status_code == 200, response.get_json()
    updated = response.get_json()["supply"]
    assert updated == {
        "id": supply["id"],
        "name": "Botones",
        "quantity": "3 botones",
        "bought": False,
    }
    assert supplies_of(client) == [updated]


@pytest.mark.parametrize("raw_name", ["", "   "])
def test_edit_with_empty_name_is_rejected_and_keeps_both_values(
    client, raw_name
):
    supply = add_supply(client, "Elástico", "2 metros").get_json()["supply"]

    response = edit_supply(
        client, supply["id"], name=raw_name, quantity="9 metros"
    )

    assert response.status_code == 400, response.get_json()
    error = response.get_json()["error"]
    assert error["code"] == "SUPPLY_NAME_REQUIRED"
    assert error["message"] == "el nombre es obligatorio"
    assert supplies_of(client) == [supply]


@pytest.mark.parametrize("raw_quantity", ["", "   "])
def test_edit_with_empty_quantity_is_rejected_and_keeps_both_values(
    client, raw_quantity
):
    supply = add_supply(client, "Elástico", "2 metros").get_json()["supply"]

    response = edit_supply(
        client, supply["id"], name="Botones", quantity=raw_quantity
    )

    assert response.status_code == 400, response.get_json()
    error = response.get_json()["error"]
    assert error["code"] == "SUPPLY_QUANTITY_REQUIRED"
    assert error["message"] == "la cantidad es obligatoria"
    assert supplies_of(client) == [supply]


def test_edit_name_of_80_is_accepted_and_81_is_rejected(client):
    supply = add_supply(client, "Elástico", "2 metros").get_json()["supply"]

    accepted = edit_supply(
        client, supply["id"], name="a" * 80, quantity="x"
    )
    assert accepted.status_code == 200, accepted.get_json()
    assert accepted.get_json()["supply"]["name"] == "a" * 80

    before = supplies_of(client)
    rejected = edit_supply(
        client, supply["id"], name="b" * 81, quantity="otra"
    )

    assert rejected.status_code == 400, rejected.get_json()
    error = rejected.get_json()["error"]
    assert error["code"] == "SUPPLY_NAME_TOO_LONG"
    assert error["message"] == "el máximo es 80 caracteres"
    assert supplies_of(client) == before


def test_edit_quantity_of_40_is_accepted_and_41_is_rejected(client):
    supply = add_supply(client, "Elástico", "2 metros").get_json()["supply"]

    accepted = edit_supply(
        client, supply["id"], name="Elástico", quantity="a" * 40
    )
    assert accepted.status_code == 200, accepted.get_json()
    assert accepted.get_json()["supply"]["quantity"] == "a" * 40

    before = supplies_of(client)
    rejected = edit_supply(
        client, supply["id"], name="Elástico", quantity="b" * 41
    )

    assert rejected.status_code == 400, rejected.get_json()
    error = rejected.get_json()["error"]
    assert error["code"] == "SUPPLY_QUANTITY_TOO_LONG"
    assert error["message"] == "el máximo es 40 caracteres"
    assert supplies_of(client) == before


def test_edit_trims_outer_spaces_and_keeps_free_text_quantities(client):
    supply = add_supply(client, "Elástico", "2 metros").get_json()["supply"]

    trimmed = edit_supply(
        client, supply["id"], name="  Elástico  ", quantity=" 2 metros "
    )
    assert trimmed.status_code == 200, trimmed.get_json()
    assert trimmed.get_json()["supply"]["name"] == "Elástico"
    assert trimmed.get_json()["supply"]["quantity"] == "2 metros"

    half = edit_supply(
        client, supply["id"], name="Cinta", quantity="1/2 metro"
    )
    assert half.get_json()["supply"]["quantity"] == "1/2 metro"

    little = edit_supply(
        client, supply["id"], name="Entretela", quantity="un poco"
    )
    assert little.get_json()["supply"]["quantity"] == "un poco"


def test_edit_one_field_keeps_the_other(client):
    supply = add_supply(client, "Elástico", "2 metros").get_json()["supply"]

    renamed = edit_supply(client, supply["id"], name="Elástico ancho")

    assert renamed.status_code == 200, renamed.get_json()
    assert renamed.get_json()["supply"]["name"] == "Elástico ancho"
    assert renamed.get_json()["supply"]["quantity"] == "2 metros"

    requantified = edit_supply(client, supply["id"], quantity="3 metros")

    assert requantified.status_code == 200, requantified.get_json()
    assert requantified.get_json()["supply"]["name"] == "Elástico ancho"
    assert requantified.get_json()["supply"]["quantity"] == "3 metros"


def test_edit_keeps_bought_state_and_position_in_the_list(client):
    first = add_supply(client, "Aguja", "1").get_json()["supply"]
    second = add_supply(client, "Elástico", "2 metros").get_json()["supply"]
    third = add_supply(client, "Tiza", "2").get_json()["supply"]
    toggle(client, second["id"], True)

    order_before = [row["id"] for row in supplies_of(client)]
    bought_before = {
        row["id"]: row["bought"] for row in supplies_of(client)
    }
    assert order_before == [first["id"], third["id"], second["id"]]

    pending = edit_supply(
        client, first["id"], name="Aguja fina", quantity="2"
    )
    bought = edit_supply(
        client, second["id"], name="Elástico ancho", quantity="3 metros"
    )

    assert pending.status_code == 200, pending.get_json()
    assert bought.status_code == 200, bought.get_json()
    rows = supplies_of(client)
    assert [row["id"] for row in rows] == order_before
    assert {row["id"]: row["bought"] for row in rows} == bought_before
    assert rows[0]["name"] == "Aguja fina"
    assert rows[2]["name"] == "Elástico ancho"
    assert rows[2]["bought"] is True


def test_edit_does_not_ask_for_confirmation_or_return_author(client):
    supply = add_supply(client, "Elástico", "2 metros").get_json()["supply"]

    response = edit_supply(
        client, supply["id"], name="Botones", quantity="3 botones"
    )

    assert response.status_code == 200, response.get_json()
    body = response.get_json()
    assert set(body) == {"supply"}
    assert set(body["supply"]) == {"id", "name", "quantity", "bought"}


# --- 404 ---------------------------------------------------------------------


def test_patch_of_a_missing_supply_returns_404(client):
    response = client.patch("/api/supplies/999", json={"bought": True})

    assert response.status_code == 404, response.get_json()
    error = response.get_json()["error"]
    assert error["code"] == "SUPPLY_NOT_FOUND"
    assert error["message"] == "no existe el insumo"


def test_delete_of_a_missing_supply_returns_404(client):
    response = client.delete("/api/supplies/999?confirm=true")

    assert response.status_code == 404, response.get_json()
    error = response.get_json()["error"]
    assert error["code"] == "SUPPLY_NOT_FOUND"
    assert error["message"] == "no existe el insumo"


def test_edit_of_a_missing_supply_returns_404(client):
    response = edit_supply(
        client, 999, name="Elástico", quantity="2 metros"
    )

    assert response.status_code == 404, response.get_json()
    error = response.get_json()["error"]
    assert error["code"] == "SUPPLY_NOT_FOUND"
    assert error["message"] == "no existe el insumo"
