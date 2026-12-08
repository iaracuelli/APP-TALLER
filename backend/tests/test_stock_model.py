"""Tests de la tabla de stock: unicidad, CHECK y arranque con datos (RF-2, RNF-3)."""

import pytest
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

from backend.app import create_app
from backend.db import db
from backend.models import Brand, Folder, Garment, Stock, Variant


def seed_garment(app):
    """Crea marca propia, carpeta, prenda y una variante; devuelve sus ids."""
    with app.app_context():
        brand = Brand(name="Taller", name_key="taller", type="propia")
        db.session.add(brand)
        db.session.flush()

        folder = Folder(name="Vestidos", name_key="vestidos", brand_id=brand.id)
        db.session.add(folder)
        db.session.flush()

        garment = Garment(
            name="Blusa",
            name_key="blusa",
            kind="prenda",
            description="",
            fabric="",
            folder_id=folder.id,
        )
        db.session.add(garment)
        db.session.flush()

        variant = Variant(garment_id=garment.id, name="Rojo", name_key="rojo")
        db.session.add(variant)
        db.session.commit()

        return garment.id, variant.id


def add_stock(app, **fields):
    with app.app_context():
        db.session.add(Stock(**fields))
        db.session.commit()


def test_two_unvariant_rows_for_the_same_size_are_rejected(app):
    garment_id, _ = seed_garment(app)
    add_stock(
        app,
        prenda_id=garment_id,
        variante_id=None,
        variante_key=0,
        talle=90,
        cantidad=1,
    )

    with app.app_context():
        db.session.add(
            Stock(
                prenda_id=garment_id,
                variante_id=None,
                variante_key=0,
                talle=90,
                cantidad=2,
            )
        )
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_variant_row_and_unvariant_row_for_the_same_size_coexist(app):
    garment_id, variant_id = seed_garment(app)

    with app.app_context():
        db.session.add_all(
            [
                Stock(
                    prenda_id=garment_id,
                    variante_id=None,
                    variante_key=0,
                    talle=90,
                    cantidad=1,
                ),
                Stock(
                    prenda_id=garment_id,
                    variante_id=variant_id,
                    variante_key=variant_id,
                    talle=90,
                    cantidad=2,
                ),
            ]
        )
        db.session.commit()

        assert Stock.query.count() == 2


def test_negative_quantity_is_rejected(app):
    garment_id, _ = seed_garment(app)

    with app.app_context():
        db.session.add(
            Stock(
                prenda_id=garment_id,
                variante_id=None,
                variante_key=0,
                talle=90,
                cantidad=-1,
            )
        )
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_null_variant_with_non_zero_key_is_rejected(app):
    garment_id, _ = seed_garment(app)

    with app.app_context():
        db.session.add(
            Stock(
                prenda_id=garment_id,
                variante_id=None,
                variante_key=5,
                talle=90,
                cantidad=1,
            )
        )
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_variant_with_zero_key_is_rejected(app):
    garment_id, variant_id = seed_garment(app)

    with app.app_context():
        db.session.add(
            Stock(
                prenda_id=garment_id,
                variante_id=variant_id,
                variante_key=0,
                talle=90,
                cantidad=1,
            )
        )
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_variant_key_must_equal_variant_id(app):
    garment_id, variant_id = seed_garment(app)

    with app.app_context():
        db.session.add(
            Stock(
                prenda_id=garment_id,
                variante_id=variant_id,
                variante_key=variant_id + 1,
                talle=90,
                cantidad=1,
            )
        )
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_restarting_with_stock_keeps_sizes_variants_and_quantities(tmp_path):
    """RNF-3 con cantidades: reiniciar la app no toca talles, variantes ni stock."""
    config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / 'stock.db').as_posix()}",
        "UPLOAD_FOLDER": str(tmp_path / "uploads"),
    }
    first_app = create_app(config)
    first_client = first_app.test_client()

    brand = first_client.post(
        "/api/brands", json={"name": "Taller", "type": "propia"}
    ).get_json()["brand"]
    folder = first_client.post(
        "/api/folders", json={"name": "Vestidos", "brand_id": brand["id"]}
    ).get_json()["folder"]
    garment = first_client.post(
        "/api/garments",
        json={"name": "Blusa", "folder_id": folder["id"], "talles": [85, 90]},
    ).get_json()["garment"]
    def save(payload):
        return first_client.put(
            f"/api/garments/{garment['id']}/stock", json=payload
        )

    # La fila «Sin variante» se guarda antes de crear la variante (RF-2).
    assert save({"variant_id": None, "talle": 85, "cantidad": 3}).status_code == 200
    variant = first_client.post(
        f"/api/garments/{garment['id']}/variants", json={"name": "Rojo"}
    ).get_json()["variant"]
    assert (
        save({"variant_id": variant["id"], "talle": 90, "cantidad": 4}).status_code
        == 200
    )

    with first_app.app_context():
        db.session.remove()

    second_app = create_app(config)
    second_client = second_app.test_client()

    try:
        opened = second_client.get(f"/api/garments/{garment['id']}").get_json()
        assert opened["garment"]["talles"] == [85, 90]
        assert [item["name"] for item in opened["garment"]["variants"]] == ["Rojo"]
        assert opened["stock"]["total"] == 7
        rows = {
            (row["variant_id"], row["talle"]): row["cantidad"]
            for row in opened["stock"]["rows"]
        }
        assert rows == {(None, 85): 3, (variant["id"], 90): 4}
    finally:
        for application in (first_app, second_app):
            with application.app_context():
                db.session.remove()
                db.engine.dispose()


def test_starting_the_app_over_existing_data_keeps_it_and_adds_empty_stock(tmp_path):
    config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / 'keep.db').as_posix()}",
        "UPLOAD_FOLDER": str(tmp_path / "uploads"),
    }
    first_app = create_app(config)
    first_client = first_app.test_client()

    brand = first_client.post(
        "/api/brands", json={"name": "Taller", "type": "propia"}
    ).get_json()["brand"]
    folder = first_client.post(
        "/api/folders", json={"name": "Vestidos", "brand_id": brand["id"]}
    ).get_json()["folder"]
    garment = first_client.post(
        "/api/garments", json={"name": "Blusa", "folder_id": folder["id"]}
    ).get_json()["garment"]
    variant_response = first_client.post(
        f"/api/garments/{garment['id']}/variants", json={"name": "Rojo"}
    )
    assert variant_response.status_code == 201, variant_response.get_json()
    variant = variant_response.get_json()["variant"]

    with first_app.app_context():
        db.session.remove()

    second_app = create_app(config)
    second_client = second_app.test_client()

    try:
        assert second_client.get("/api/brands").get_json()["brands"] == [brand]
        opened = second_client.get(f"/api/folders/{folder['id']}").get_json()
        assert [item["name"] for item in opened["garments"]] == ["Blusa"]
        reopened = second_client.get(
            f"/api/garments/{garment['id']}"
        ).get_json()["garment"]
        assert reopened["name"] == "Blusa"
        assert [item["id"] for item in reopened["variants"]] == [variant["id"]]

        with second_app.app_context():
            assert "stock" in inspect(db.engine).get_table_names()
            assert Stock.query.count() == 0
    finally:
        for application in (first_app, second_app):
            with application.app_context():
                db.session.remove()
                db.engine.dispose()
