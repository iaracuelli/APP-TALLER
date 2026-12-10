"""Tests de las rutas de variantes y su foto (RF-18, RF-24 a RF-32, RF-35, RF-53)."""

from io import BytesIO
from pathlib import Path

import pytest
from PIL import Image

from backend.db import db
from backend.models import Photo, Variant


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


def setup_garment(client, name="Blusa", **fields):
    brand = create_brand(client)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])
    response = client.post(
        "/api/garments",
        json={"name": name, "folder_id": folder["id"], **fields},
    )
    assert response.status_code == 201, response.get_json()
    return brand, folder, response.get_json()["garment"]


def setup_third_party_garment(client, name="Blusa", **fields):
    brand = create_brand(client, "Terceros", "terceros")
    folder = create_folder(client, "Ajenos", brand_id=brand["id"])
    response = client.post(
        "/api/garments",
        json={"name": name, "folder_id": folder["id"], **fields},
    )
    assert response.status_code == 201, response.get_json()
    return brand, folder, response.get_json()["garment"]


def seed_variant(app, garment_id, name, *, filename=None):
    """Sembrar a mano una variante que la app no permite crear (RF-26)."""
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
        return {"id": variant.id, "name": variant.name, "filename": filename}


def stored_variants(app, garment_id):
    with app.app_context():
        return [
            (variant.id, variant.name)
            for variant in Variant.query.filter_by(garment_id=garment_id)
            .order_by(Variant.id)
            .all()
        ]


def open_garment(client, garment_id):
    response = client.get(f"/api/garments/{garment_id}")
    assert response.status_code == 200, response.get_json()
    return response.get_json()["garment"]


def create_variant(client, garment_id, name, *, file=None, filename="variante.jpg"):
    if file is None:
        response = client.post(
            f"/api/garments/{garment_id}/variants", json={"name": name}
        )
    else:
        response = client.post(
            f"/api/garments/{garment_id}/variants",
            data={"name": name, "file": (BytesIO(file), filename)},
            content_type="multipart/form-data",
        )
    assert response.status_code == 201, response.get_json()
    return response.get_json()["variant"]


def update_variant(client, variant_id, *, name=None, file=None, filename="nueva.jpg"):
    if file is None:
        payload = {} if name is None else {"name": name}
        return client.patch(f"/api/variants/{variant_id}", json=payload)

    data = {}
    if name is not None:
        data["name"] = name
    data["file"] = (BytesIO(file), filename)
    return client.patch(
        f"/api/variants/{variant_id}",
        data=data,
        content_type="multipart/form-data",
    )


def save_stock(client, garment_id, *, talle, cantidad, variant_id=None):
    response = client.put(
        f"/api/garments/{garment_id}/stock",
        json={"variant_id": variant_id, "talle": talle, "cantidad": cantidad},
    )
    assert response.status_code == 200, response.get_json()
    return response.get_json()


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


def uploaded_files(app):
    return {
        path.name
        for path in Path(app.config["UPLOAD_FOLDER"]).iterdir()
        if path.is_file()
    }


def test_create_variant_with_name_and_without_photo_and_another_with_photo(client, app):
    _, _, garment = setup_garment(client)

    plain = create_variant(client, garment["id"], "  Rojo  ")
    with_photo = create_variant(client, garment["id"], "Azul", file=make_image())

    assert plain["name"] == "Rojo"
    assert plain["garment_id"] == garment["id"]
    assert plain["photo"] is None
    assert with_photo["photo"] is not None
    assert with_photo["photo"]["url"].startswith("/uploads/")
    assert with_photo["photo"]["filename"] in uploaded_files(app)

    body = open_garment(client, garment["id"])
    assert [variant["name"] for variant in body["variants"]] == ["Rojo", "Azul"]
    assert body["variants"][1]["photo"]["filename"] == with_photo["photo"]["filename"]
    # La foto de la variante no se mezcla con las fotos de la prenda.
    assert body["photos"] == []


@pytest.mark.parametrize("payload", [{}, {"name": ""}, {"name": "   "}])
def test_variant_without_a_name_is_rejected(client, payload):
    _, _, garment = setup_garment(client)

    response = client.post(
        f"/api/garments/{garment['id']}/variants", json=payload
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == {
        "code": "NAME_REQUIRED",
        "message": "el nombre es obligatorio",
    }
    assert open_garment(client, garment["id"])["variants"] == []


def test_variant_name_is_unique_inside_the_garment_without_matching_case(client):
    _, _, garment = setup_garment(client)
    create_variant(client, garment["id"], "Rojo")

    repeated = client.post(
        f"/api/garments/{garment['id']}/variants", json={"name": "rojo"}
    )

    assert repeated.status_code == 409
    assert repeated.get_json()["error"] == {
        "code": "DUPLICATE_NAME",
        "message": "esa prenda ya tiene una variante con ese nombre",
    }
    assert len(open_garment(client, garment["id"])["variants"]) == 1

    # Las tildes son significativas: "Bebé" y "Bebe" pueden convivir.
    create_variant(client, garment["id"], "Bebé")
    create_variant(client, garment["id"], "Bebe")
    assert len(open_garment(client, garment["id"])["variants"]) == 3


@pytest.mark.parametrize("name", ["", "   "])
def test_rename_variant_without_a_name_is_rejected(client, name):
    _, _, garment = setup_garment(client)
    variant = create_variant(client, garment["id"], "Rojo")

    response = update_variant(client, variant["id"], name=name)

    assert response.status_code == 400
    assert response.get_json()["error"] == {
        "code": "NAME_REQUIRED",
        "message": "el nombre es obligatorio",
    }
    assert [item["name"] for item in open_garment(client, garment["id"])["variants"]] == [
        "Rojo"
    ]


def test_rename_variant_cannot_repeat_another_variant_name(client):
    _, _, garment = setup_garment(client)
    red = create_variant(client, garment["id"], "Rojo")
    blue = create_variant(client, garment["id"], "Azul")

    repeated = update_variant(client, blue["id"], name="ROJO")

    assert repeated.status_code == 409
    assert repeated.get_json()["error"]["code"] == "DUPLICATE_NAME"
    assert [variant["name"] for variant in open_garment(client, garment["id"])["variants"]] == [
        "Rojo",
        "Azul",
    ]

    # Cambiar solo las mayúsculas de su propio nombre sí se acepta.
    same = update_variant(client, red["id"], name="ROJO")

    assert same.status_code == 200
    assert same.get_json()["variant"]["name"] == "ROJO"


def test_same_variant_name_in_another_garment_is_accepted(client):
    brand, folder, first = setup_garment(client)
    response = client.post(
        "/api/garments", json={"name": "Otra", "folder_id": folder["id"]}
    )
    assert response.status_code == 201, response.get_json()
    second = response.get_json()["garment"]

    first_variant = create_variant(client, first["id"], "Rojo")
    second_variant = create_variant(client, second["id"], "Rojo")

    assert first_variant["name"] == second_variant["name"] == "Rojo"
    assert first["folder_id"] == second["folder_id"] == folder["id"]
    assert len(open_garment(client, first["id"])["variants"]) == 1
    assert len(open_garment(client, second["id"])["variants"]) == 1


def test_editing_name_and_photo_keeps_description_sizes_and_other_variants(client, app):
    _, _, garment = setup_garment(
        client, description="Manga corta", fabric="Algodón", talles=[90, 85, 95]
    )
    red = create_variant(client, garment["id"], "Rojo", file=make_image())
    blue = create_variant(client, garment["id"], "Azul")
    old_filename = red["photo"]["filename"]

    response = update_variant(
        client,
        red["id"],
        name="Rojo coral",
        file=make_image(800, 600, (20, 90, 160)),
    )

    assert response.status_code == 200, response.get_json()
    updated = response.get_json()["variant"]
    assert updated["name"] == "Rojo coral"
    assert updated["photo"]["id"] == red["photo"]["id"]
    assert updated["photo"]["filename"] != old_filename
    assert old_filename not in uploaded_files(app)
    assert updated["photo"]["filename"] in uploaded_files(app)

    body = open_garment(client, garment["id"])
    assert body["description"] == "Manga corta"
    assert body["fabric"] == "Algodón"
    assert body["talles"] == [85, 90, 95]
    assert [variant["name"] for variant in body["variants"]] == [
        "Rojo coral",
        "Azul",
    ]
    assert body["variants"][1]["id"] == blue["id"]
    assert body["variants"][1]["photo"] is None


def test_renaming_a_variant_keeps_its_photo(client):
    _, _, garment = setup_garment(client)
    variant = create_variant(client, garment["id"], "Rojo", file=make_image())

    response = update_variant(client, variant["id"], name="Rojo oscuro")

    assert response.status_code == 200
    updated = response.get_json()["variant"]
    assert updated["name"] == "Rojo oscuro"
    assert updated["photo"]["filename"] == variant["photo"]["filename"]
    assert updated["photo"]["filename"] in uploaded_files(client.application)


def test_variant_deletion_counts_only_its_units_and_deletes_them(client, app):
    _, _, garment = setup_garment(client, talles=[90])
    save_stock(client, garment["id"], talle=90, cantidad=9)
    red = create_variant(client, garment["id"], "Rojo", file=make_image())
    save_stock(
        client, garment["id"], variant_id=red["id"], talle=90, cantidad=4
    )

    preview = client.get(f"/api/variants/{red['id']}/deletion-preview")
    refused = client.delete(f"/api/variants/{red['id']}")

    assert preview.status_code == 200
    assert preview.get_json()["counts"] == {"stock": 4, "photos": 1}
    assert refused.status_code == 409
    assert refused.get_json()["counts"] == {"stock": 4, "photos": 1}
    body = open_garment(client, garment["id"])
    assert [variant["id"] for variant in body["variants"]] == [red["id"]]
    assert client.get(f"/api/garments/{garment['id']}").get_json()["stock"][
        "total"
    ] == 13

    deleted = client.delete(f"/api/variants/{red['id']}?confirm=true")

    assert deleted.status_code == 200
    body = open_garment(client, garment["id"])
    assert body["variants"] == []
    stock = client.get(f"/api/garments/{garment['id']}").get_json()["stock"]
    assert stock["rows"] == [{"variant_id": None, "talle": 90, "cantidad": 9}]
    assert stock["total"] == 9
    assert red["photo"]["filename"] not in uploaded_files(app)


def test_variant_preview_without_stock_is_zero(client):
    _, _, garment = setup_garment(client)
    plain = create_variant(client, garment["id"], "Rojo")

    preview = client.get(f"/api/variants/{plain['id']}/deletion-preview")

    assert preview.status_code == 200
    assert preview.get_json()["counts"] == {"stock": 0, "photos": 0}


def test_deleting_a_variant_asks_for_confirmation_and_only_removes_its_photo(client, app):
    _, _, garment = setup_garment(client)
    red = create_variant(client, garment["id"], "Rojo", file=make_image())
    blue = create_variant(client, garment["id"], "Azul", file=make_image())

    refused = client.delete(f"/api/variants/{red['id']}")

    assert refused.status_code == 409
    assert refused.get_json()["error"]["code"] == "CONFIRMATION_REQUIRED"
    assert red["photo"]["filename"] in uploaded_files(app)
    assert len(open_garment(client, garment["id"])["variants"]) == 2

    deleted = client.delete(f"/api/variants/{red['id']}?confirm=true")

    assert deleted.status_code == 200
    assert deleted.get_json() == {"deleted": True}
    body = open_garment(client, garment["id"])
    assert [variant["name"] for variant in body["variants"]] == ["Azul"]
    assert red["photo"]["filename"] not in uploaded_files(app)
    assert blue["photo"]["filename"] in uploaded_files(app)
    assert client.patch(
        f"/api/variants/{red['id']}", json={"name": "Otra"}
    ).status_code == 404


def test_deleting_a_variant_photo_leaves_it_without_photo_and_keeps_the_quota(client, app):
    _, _, garment = setup_garment(client)
    for _ in range(5):
        assert upload_photo(client, garment["id"]).status_code == 201
    variant = create_variant(client, garment["id"], "Rojo", file=make_image())
    variant_photo = variant["photo"]

    refused = client.delete(f"/api/photos/{variant_photo['id']}")
    assert refused.status_code == 409
    assert refused.get_json()["error"]["code"] == "CONFIRMATION_REQUIRED"
    assert variant_photo["filename"] in uploaded_files(app)

    deleted = client.delete(f"/api/photos/{variant_photo['id']}?confirm=true")

    assert deleted.status_code == 200
    body = open_garment(client, garment["id"])
    assert body["variants"][0]["photo"] is None
    assert len(body["photos"]) == 5
    assert variant_photo["filename"] not in uploaded_files(app)

    # La prenda sigue con el cupo lleno: eliminar la foto de la variante no lo libera.
    assert upload_photo(client, garment["id"]).status_code == 409


def test_replacing_a_variant_photo_does_not_change_the_garment_maximum(client, app):
    _, _, garment = setup_garment(client)
    for _ in range(5):
        assert upload_photo(client, garment["id"]).status_code == 201
    variant = create_variant(client, garment["id"], "Rojo", file=make_image())
    variant_photo = variant["photo"]

    response = replace_photo(client, variant_photo["id"])

    assert response.status_code == 200, response.get_json()
    replaced = response.get_json()["photo"]
    assert replaced["id"] == variant_photo["id"]
    assert replaced["filename"] != variant_photo["filename"]
    assert variant_photo["filename"] not in uploaded_files(app)
    assert replaced["filename"] in uploaded_files(app)

    body = open_garment(client, garment["id"])
    assert len(body["photos"]) == 5
    assert body["variants"][0]["photo"]["filename"] == replaced["filename"]
    sixth = upload_photo(client, garment["id"])
    assert sixth.status_code == 409
    assert sixth.get_json()["error"]["message"] == "el máximo es cinco"
    assert len(open_garment(client, garment["id"])["photos"]) == 5


def test_five_garment_photos_with_a_variant_photo_still_reject_the_sixth(client):
    _, _, garment = setup_garment(client)
    for _ in range(5):
        assert upload_photo(client, garment["id"]).status_code == 201
    create_variant(client, garment["id"], "Rojo", file=make_image())

    sixth = upload_photo(client, garment["id"])

    assert sixth.status_code == 409
    body = open_garment(client, garment["id"])
    assert len(body["photos"]) == 5
    assert len(body["variants"]) == 1
    assert body["variants"][0]["photo"] is not None


def test_variant_with_an_invalid_photo_is_not_created(client, app):
    _, _, garment = setup_garment(client)

    response = client.post(
        f"/api/garments/{garment['id']}/variants",
        data={"name": "Rojo", "file": (BytesIO(b"%PDF-1.4\n"), "ficha.pdf")},
        content_type="multipart/form-data",
    )

    assert response.status_code == 400
    assert "no es una imagen" in response.get_json()["error"]["message"]
    assert open_garment(client, garment["id"])["variants"] == []
    assert uploaded_files(app) == set()


def test_deleting_a_garment_reports_variants_and_photos_including_variant_photos(client, app):
    _, folder, garment = setup_garment(client)
    red = create_variant(client, garment["id"], "Rojo", file=make_image())
    create_variant(client, garment["id"], "Azul")
    for _ in range(2):
        assert upload_photo(client, garment["id"]).status_code == 201
    filenames = {
        photo["filename"] for photo in open_garment(client, garment["id"])["photos"]
    } | {red["photo"]["filename"]}

    preview = client.get(f"/api/garments/{garment['id']}/deletion-preview")
    refused = client.delete(f"/api/garments/{garment['id']}")

    assert preview.status_code == 200
    assert preview.get_json()["counts"] == {
        "variants": 2,
        "photos": 3,
        "stock": 0,
    }
    assert refused.status_code == 409
    assert refused.get_json()["counts"] == {
        "variants": 2,
        "photos": 3,
        "stock": 0,
    }

    deleted = client.delete(f"/api/garments/{garment['id']}?confirm=true")

    assert deleted.status_code == 200
    assert client.get(f"/api/garments/{garment['id']}").status_code == 404
    assert uploaded_files(app).isdisjoint(filenames)
    assert client.get(f"/api/folders/{folder['id']}").status_code == 200


def test_folder_and_brand_deletion_count_variants_and_variant_photos(client, app):
    brand = create_brand(client)
    folder = create_folder(client, "Vestidos", brand_id=brand["id"])
    response = client.post(
        "/api/garments", json={"name": "Blusa", "folder_id": folder["id"]}
    )
    garment = response.get_json()["garment"]
    red = create_variant(client, garment["id"], "Rojo", file=make_image())
    blue = create_variant(client, garment["id"], "Azul", file=make_image())
    assert upload_photo(client, garment["id"]).status_code == 201
    filenames = {
        photo["filename"] for photo in open_garment(client, garment["id"])["photos"]
    } | {red["photo"]["filename"], blue["photo"]["filename"]}

    folder_preview = client.get(f"/api/folders/{folder['id']}/deletion-preview")
    brand_preview = client.get(f"/api/brands/{brand['id']}/deletion-preview")

    assert folder_preview.get_json()["counts"]["variants"] == 2
    assert folder_preview.get_json()["counts"]["photos"] == 3
    assert brand_preview.get_json()["counts"]["variants"] == 2
    assert brand_preview.get_json()["counts"]["photos"] == 3

    deleted = client.delete(f"/api/folders/{folder['id']}?confirm=true")

    assert deleted.status_code == 200
    assert client.get(f"/api/folders/{folder['id']}").status_code == 404
    assert uploaded_files(app).isdisjoint(filenames)


def test_unknown_variant_ids_are_rejected(client):
    _, _, garment = setup_garment(client)

    assert client.post(
        "/api/garments/999/variants", json={"name": "Rojo"}
    ).status_code == 404
    assert update_variant(client, 999, name="Rojo").status_code == 404
    assert client.delete("/api/variants/999?confirm=true").status_code == 404
    assert open_garment(client, garment["id"])["variants"] == []


def test_create_variant_on_a_third_party_garment_is_rejected_with_a_spanish_message(
    client, app
):
    _, _, garment = setup_third_party_garment(client)

    response = client.post(
        f"/api/garments/{garment['id']}/variants",
        json={"name": "Rojo"},
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == {
        "code": "VARIANT_ON_THIRD_PARTY",
        "message": "las prendas de marcas de terceros no llevan variantes",
    }
    assert stored_variants(app, garment["id"]) == []
    assert open_garment(client, garment["id"])["variants"] == []


def test_rename_preview_and_delete_of_a_stored_third_party_variant_are_rejected(
    client, app
):
    _, _, garment = setup_third_party_garment(client)
    red = seed_variant(app, garment["id"], "Rojo", filename="rojo.jpg")

    renamed = update_variant(client, red["id"], name="Azul")
    preview = client.get(f"/api/variants/{red['id']}/deletion-preview")
    refused = client.delete(f"/api/variants/{red['id']}")
    confirmed = client.delete(f"/api/variants/{red['id']}?confirm=true")

    for response in (renamed, preview, refused, confirmed):
        assert response.status_code == 400
        assert response.get_json()["error"]["code"] == "VARIANT_ON_THIRD_PARTY"
    assert stored_variants(app, garment["id"]) == [(red["id"], "Rojo")]
    assert red["filename"] in uploaded_files(app)


def test_third_party_ficha_returns_no_variants_but_keeps_the_stored_rows(client, app):
    _, _, garment = setup_third_party_garment(client)
    red = seed_variant(app, garment["id"], "Rojo", filename="rojo.jpg")
    blue = seed_variant(app, garment["id"], "Azul", filename="azul.jpg")

    body = open_garment(client, garment["id"])

    assert body["variants"] == []
    assert "variants" in body
    assert stored_variants(app, garment["id"]) == [
        (red["id"], "Rojo"),
        (blue["id"], "Azul"),
    ]
    assert red["filename"] in uploaded_files(app)
    assert blue["filename"] in uploaded_files(app)


def test_a_variant_is_still_created_and_listed_on_an_own_brand_garment(client):
    _, _, garment = setup_garment(client)

    created = create_variant(client, garment["id"], "Rojo")

    assert open_garment(client, garment["id"])["variants"] == [
        {**created, "photo": None}
    ]

