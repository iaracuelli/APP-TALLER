"""Tests de la tabla de stock: unicidad, CHECK y arranque con datos (RF-2, RNF-3)."""

import sqlite3

import pytest
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError

from backend.app import create_app
from backend.db import db
from backend.models import (
    Brand,
    Folder,
    Garment,
    Note,
    Photo,
    SetPiece,
    Size,
    Stock,
    Supply,
    Variant,
)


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


def test_unique_talle_zero_coexists_with_numeric_and_other_variants(app):
    garment_id, variant_id = seed_garment(app)

    with app.app_context():
        db.session.add_all(
            [
                Stock(
                    prenda_id=garment_id,
                    variante_id=None,
                    variante_key=0,
                    talle=0,
                    cantidad=2,
                ),
                Stock(
                    prenda_id=garment_id,
                    variante_id=variant_id,
                    variante_key=variant_id,
                    talle=0,
                    cantidad=3,
                ),
                Stock(
                    prenda_id=garment_id,
                    variante_id=None,
                    variante_key=0,
                    talle=90,
                    cantidad=1,
                ),
            ]
        )
        db.session.commit()
        assert Stock.query.count() == 3

        db.session.add(
            Stock(
                prenda_id=garment_id,
                variante_id=None,
                variante_key=0,
                talle=0,
                cantidad=9,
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


OLD_SCHEMA = """
CREATE TABLE marca (
    id INTEGER PRIMARY KEY,
    name VARCHAR(80) NOT NULL,
    name_key VARCHAR(80) NOT NULL UNIQUE,
    type VARCHAR(20) NOT NULL
);
CREATE TABLE carpeta (
    id INTEGER PRIMARY KEY,
    name VARCHAR(80) NOT NULL,
    name_key VARCHAR(80) NOT NULL,
    brand_id INTEGER NOT NULL,
    parent_id INTEGER
);
CREATE TABLE prenda (
    id INTEGER PRIMARY KEY,
    name VARCHAR(80) NOT NULL,
    name_key VARCHAR(80) NOT NULL,
    kind VARCHAR(20) NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    fabric TEXT NOT NULL DEFAULT '',
    folder_id INTEGER NOT NULL,
    archived BOOLEAN NOT NULL DEFAULT 0
);
CREATE TABLE variante (
    id INTEGER PRIMARY KEY,
    garment_id INTEGER NOT NULL,
    name VARCHAR(80) NOT NULL,
    name_key VARCHAR(80) NOT NULL
);
CREATE TABLE foto (
    id INTEGER PRIMARY KEY,
    garment_id INTEGER,
    variant_id INTEGER,
    filename VARCHAR(255) NOT NULL UNIQUE,
    position INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE pieza_conjunto (
    id INTEGER PRIMARY KEY,
    conjunto_id INTEGER NOT NULL,
    pieza_id INTEGER NOT NULL,
    position INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE talle (
    id INTEGER PRIMARY KEY,
    garment_id INTEGER NOT NULL,
    value INTEGER NOT NULL
);
CREATE TABLE stock (
    id INTEGER PRIMARY KEY,
    prenda_id INTEGER NOT NULL,
    variante_id INTEGER,
    variante_key INTEGER NOT NULL DEFAULT 0,
    talle INTEGER NOT NULL,
    cantidad INTEGER NOT NULL DEFAULT 0
);
"""


def create_old_database(path):
    """Base anterior a T14: el esquema no tiene `prenda.size_mode`."""
    connection = sqlite3.connect(path)
    try:
        connection.executescript(OLD_SCHEMA)
        connection.executescript(
            """
            INSERT INTO marca VALUES (1, 'Taller', 'taller', 'propia');
            INSERT INTO carpeta VALUES (1, 'Vestidos', 'vestidos', 1, NULL);
            INSERT INTO prenda VALUES
                (1, 'Blusa', 'blusa', 'prenda', 'Manga corta', 'Algodón', 1, 0);
            INSERT INTO prenda VALUES
                (2, 'Look', 'look', 'conjunto', '', '', 1, 0);
            INSERT INTO variante VALUES (1, 1, 'Rojo', 'rojo');
            INSERT INTO talle VALUES (1, 1, 90);
            INSERT INTO talle VALUES (2, 1, 95);
            INSERT INTO stock VALUES (1, 1, NULL, 0, 90, 3);
            INSERT INTO stock VALUES (2, 1, 1, 1, 95, 4);
            INSERT INTO foto VALUES (1, 1, NULL, 'blusa.jpg', 1);
            INSERT INTO pieza_conjunto VALUES (1, 2, 1, 1);
            """
        )
        connection.commit()
    finally:
        connection.close()


def migration_config(tmp_path):
    return {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": (
            f"sqlite:///{(tmp_path / 'old.db').as_posix()}"
        ),
        "UPLOAD_FOLDER": str(tmp_path / "uploads"),
    }


def assert_migrated_database(application):
    with application.app_context():
        columns = {
            column["name"]
            for column in inspect(db.engine).get_columns("prenda")
        }
        assert "size_mode" in columns
        assert db.session.get(Garment, 1).size_mode == "numeric"
        assert db.session.get(Garment, 2).size_mode == "numeric"
        assert [row.value for row in Size.query.filter_by(garment_id=1)] == [90, 95]
        assert Stock.query.count() == 2
        assert Photo.query.count() == 1
        assert SetPiece.query.count() == 1

    client = application.test_client()
    opened = client.get("/api/garments/1").get_json()
    assert opened["garment"]["size_mode"] == "numeric"
    assert opened["garment"]["talles"] == [90, 95]
    assert opened["stock"]["total"] == 7
    assert [item["name"] for item in opened["garment"]["variants"]] == ["Rojo"]


def test_an_old_database_gains_size_mode_without_losing_any_data(tmp_path):
    create_old_database(tmp_path / "old.db")
    application = create_app(migration_config(tmp_path))

    try:
        assert_migrated_database(application)
    finally:
        with application.app_context():
            db.session.remove()
            db.engine.dispose()


def test_starting_twice_with_the_migration_keeps_the_column_once_and_the_data(tmp_path):
    create_old_database(tmp_path / "old.db")
    first_app = create_app(migration_config(tmp_path))
    with first_app.app_context():
        db.session.remove()
        db.engine.dispose()

    second_app = create_app(migration_config(tmp_path))

    try:
        with second_app.app_context():
            columns = [
                column["name"]
                for column in inspect(db.engine).get_columns("prenda")
            ]
            assert columns.count("size_mode") == 1
        assert_migrated_database(second_app)
    finally:
        with second_app.app_context():
            db.session.remove()
            db.engine.dispose()


def test_size_mode_survives_restarting_the_app(tmp_path):
    config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / 'modes.db').as_posix()}",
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
    numeric = first_client.post(
        "/api/garments",
        json={"name": "Blusa", "folder_id": folder["id"], "talles": [90]},
    ).get_json()["garment"]
    unique = first_client.post(
        "/api/garments",
        json={
            "name": "Única",
            "folder_id": folder["id"],
            "size_mode": "unique",
        },
    ).get_json()["garment"]
    saved = first_client.put(
        f"/api/garments/{unique['id']}/stock",
        json={"variant_id": None, "talle": 0, "cantidad": 4},
    )
    assert saved.status_code == 200, saved.get_json()

    with first_app.app_context():
        db.session.remove()

    second_app = create_app(config)
    second_client = second_app.test_client()

    try:
        open_numeric = second_client.get(
            f"/api/garments/{numeric['id']}"
        ).get_json()
        open_unique = second_client.get(
            f"/api/garments/{unique['id']}"
        ).get_json()
        assert open_numeric["garment"]["size_mode"] == "numeric"
        assert open_numeric["garment"]["talles"] == [90]
        assert open_unique["garment"]["size_mode"] == "unique"
        assert open_unique["garment"]["talles"] == []
        assert open_unique["stock"]["rows"] == [
            {"variant_id": None, "talle": 0, "cantidad": 4}
        ]
    finally:
        for application in (first_app, second_app):
            with application.app_context():
                db.session.remove()
                db.engine.dispose()


# --- T18 · Integración: base anterior con todo tipo de datos (RNF-3) ---------

FULL_OLD_AUX_SCHEMA = """
CREATE TABLE supply (
    id INTEGER PRIMARY KEY,
    name VARCHAR(80) NOT NULL,
    quantity VARCHAR(40) NOT NULL,
    bought BOOLEAN NOT NULL DEFAULT 0,
    position INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE note (
    id INTEGER PRIMARY KEY,
    title VARCHAR(80) NOT NULL,
    text TEXT NOT NULL DEFAULT '',
    created_at DATETIME NOT NULL
);
CREATE TABLE note_photo (
    id INTEGER PRIMARY KEY,
    note_id INTEGER NOT NULL,
    filename VARCHAR(255) NOT NULL UNIQUE,
    position INTEGER NOT NULL DEFAULT 1
);
"""


def create_full_old_database(path):
    """Base previa a T14 con los cuatro tipos de datos y las tablas de la 004.

    No tiene `prenda.size_mode`; sí tiene las tablas de notas e insumos, para
    comprobar que la migración conserva todo lo cargado por la app.
    """
    connection = sqlite3.connect(path)
    try:
        connection.executescript(OLD_SCHEMA)
        connection.executescript(FULL_OLD_AUX_SCHEMA)
        connection.executescript(
            """
            INSERT INTO marca VALUES (1, 'Taller', 'taller', 'propia');
            INSERT INTO marca VALUES (2, 'Proveedor', 'proveedor', 'terceros');

            INSERT INTO carpeta VALUES (1, 'Vestidos', 'vestidos', 1, NULL);
            INSERT INTO carpeta VALUES (2, 'Largos', 'largos', 1, 1);
            INSERT INTO carpeta VALUES (3, 'Ropa', 'ropa', 2, NULL);

            INSERT INTO prenda VALUES
                (1, 'Blusa', 'blusa', 'prenda', 'Manga corta', 'Algodón', 1, 0);
            INSERT INTO prenda VALUES
                (2, 'Camisa', 'camisa', 'prenda', '', '', 1, 0);
            INSERT INTO prenda VALUES
                (3, 'Look', 'look', 'conjunto', '', '', 2, 0);
            INSERT INTO prenda VALUES
                (4, 'Camisa ajena', 'camisa ajena', 'prenda', 'Técnica', '', 3, 0);
            INSERT INTO prenda VALUES
                (5, 'Archivada', 'archivada', 'prenda', '', '', 1, 1);

            INSERT INTO variante VALUES (1, 1, 'Rojo', 'rojo');
            INSERT INTO variante VALUES (2, 4, 'Rojo', 'rojo');
            INSERT INTO variante VALUES (3, 4, 'Verde', 'verde');

            INSERT INTO talle VALUES (1, 1, 95);
            INSERT INTO talle VALUES (2, 1, 90);
            INSERT INTO talle VALUES (3, 4, 90);
            INSERT INTO talle VALUES (4, 5, 90);

            INSERT INTO stock VALUES (1, 1, NULL, 0, 90, 3);
            INSERT INTO stock VALUES (2, 1, 1, 1, 95, 4);
            INSERT INTO stock VALUES (3, 4, NULL, 0, 90, 8);
            INSERT INTO stock VALUES (4, 5, NULL, 0, 90, 2);

            INSERT INTO foto VALUES (1, 1, NULL, 'blusa.jpg', 1);
            INSERT INTO foto VALUES (2, NULL, 3, 'ajena-verde.jpg', 1);
            INSERT INTO foto VALUES (3, 5, NULL, 'archivada.jpg', 1);

            INSERT INTO pieza_conjunto VALUES (1, 3, 1, 1);
            """
        )
        connection.execute(
            "INSERT INTO supply VALUES (?, ?, ?, ?, ?)",
            (1, "Hilo", "3", 0, 1),
        )
        connection.execute(
            "INSERT INTO supply VALUES (?, ?, ?, ?, ?)",
            (2, "Botones", "10", 1, 2),
        )
        connection.execute(
            "INSERT INTO note VALUES (?, ?, ?, ?)",
            (1, "Nota vieja", "Texto viejo", "2026-12-01 10:00:00.000000"),
        )
        connection.execute(
            "INSERT INTO note_photo VALUES (?, ?, ?, ?)",
            (1, 1, "nota.jpg", 1),
        )
        connection.commit()
    finally:
        connection.close()


FICHA_TECNICA = {
    "rows": [],
    "editable": False,
    "total": 0,
    "state": "ficha_tecnica",
    "label": "Ficha técnica",
}


def assert_full_old_database_preserved(application):
    """Comprueba que la migración conserva los cuatro tipos de datos y las 004."""
    with application.app_context():
        columns = [
            column["name"]
            for column in inspect(db.engine).get_columns("prenda")
        ]
        assert columns.count("size_mode") == 1
        assert Brand.query.count() == 2
        assert Folder.query.count() == 3
        assert Garment.query.count() == 5
        assert [garment.size_mode for garment in Garment.query.order_by(Garment.id)] == [
            "numeric",
            "numeric",
            "numeric",
            "numeric",
            "numeric",
        ]
        assert [(s.garment_id, s.value) for s in Size.query.order_by(Size.id)] == [
            (1, 95),
            (1, 90),
            (4, 90),
            (5, 90),
        ]
        assert Stock.query.count() == 4
        assert Variant.query.count() == 3
        assert Photo.query.count() == 3
        assert SetPiece.query.count() == 1
        assert db.session.get(Garment, 5).archived is True

        supplies = [
            (supply.name, supply.quantity, supply.bought, supply.position)
            for supply in Supply.query.order_by(Supply.position, Supply.id)
        ]
        assert supplies == [("Hilo", "3", False, 1), ("Botones", "10", True, 2)]
        note = db.session.get(Note, 1)
        assert (note.title, note.text) == ("Nota vieja", "Texto viejo")
        assert [(photo.filename, photo.position) for photo in note.photos] == [
            ("nota.jpg", 1)
        ]

    client = application.test_client()
    own = client.get("/api/garments/1").get_json()
    assert own["garment"]["size_mode"] == "numeric"
    assert own["garment"]["talles"] == [90, 95]
    assert [variant["name"] for variant in own["garment"]["variants"]] == ["Rojo"]
    assert own["stock"] == {
        "rows": [
            {"variant_id": 1, "talle": 95, "cantidad": 4},
            {"variant_id": None, "talle": 90, "cantidad": 3},
        ],
        "editable": True,
        "total": 7,
        "state": "con_stock",
        "label": "Con stock",
    }

    third = client.get("/api/garments/4").get_json()
    assert third["garment"]["size_mode"] == "numeric"
    assert third["garment"]["talles"] == [90]
    assert third["garment"]["variants"] == []
    assert third["stock"] == FICHA_TECNICA

    archived = client.get("/api/archived").get_json()["garments"]
    assert [item["id"] for item in archived] == [5]
    assert archived[0]["stock"] == {
        "total": 2,
        "state": "poco_stock",
        "label": "Poco stock",
    }

    set_folder = client.get("/api/folders/2").get_json()
    assert [item["name"] for item in set_folder["garments"]] == ["Look"]
    assert set_folder["garments"][0]["stock"] == {
        "total": 7,
        "state": "con_stock",
        "label": "Con stock",
    }
    third_folder = client.get("/api/folders/3").get_json()
    assert third_folder["garments"][0]["stock"] == {
        "total": 0,
        "state": "ficha_tecnica",
        "label": "Ficha técnica",
    }

    search = client.get("/api/search", query_string={"q": "Camisa"}).get_json()
    assert search["total"] == 2
    assert [item["garment"]["name"] for item in search["results"]] == [
        "Camisa",
        "Camisa ajena",
    ]
    assert [option["key"] for option in search["filters"]["variants"]] == ["rojo"]
    assert client.get(
        "/api/search", query_string=[("variant", "rojo")]
    ).get_json()["total"] == 1
    assert client.get(
        "/api/search", query_string=[("variant", "verde")]
    ).get_json()["total"] == 0
    assert client.get(
        "/api/search", query_string={"size": 90}
    ).get_json()["total"] == 2

    preview = client.get("/api/garments/4/deletion-preview").get_json()["counts"]
    assert preview["variants"] == 0
    assert preview["photos"] == 1
    assert preview["stock"] == 0
    brand_preview = client.get("/api/brands/2/deletion-preview").get_json()["counts"]
    assert brand_preview["variants"] == 0
    assert brand_preview["photos"] == 1
    assert brand_preview["stock"] == 0

    stored_stock = client.put(
        "/api/garments/4/stock",
        json={"variant_id": None, "talle": 90, "cantidad": 1},
    )
    assert stored_stock.status_code == 400
    assert stored_stock.get_json()["error"]["code"] == "STOCK_ON_THIRD_PARTY"

    move = client.patch("/api/garments/4", json={"folder_id": 1})
    assert move.status_code == 400
    assert move.get_json()["error"]["code"] == "THIRD_PARTY_VARIANTS"
    assert client.get("/api/garments/4").get_json()["folder"]["id"] == 3


def test_full_old_database_survives_two_starts_without_losing_anything(tmp_path):
    create_full_old_database(tmp_path / "old.db")
    config = migration_config(tmp_path)
    first_app = create_app(config)
    try:
        assert_full_old_database_preserved(first_app)
    finally:
        with first_app.app_context():
            db.session.remove()
            db.engine.dispose()

    # Segunda apertura: `create_all` no toca lo existente y la migración es
    # idempotente (la columna ya está).
    second_app = create_app(config)
    try:
        assert_full_old_database_preserved(second_app)
        with second_app.app_context():
            columns = [
                column["name"]
                for column in inspect(db.engine).get_columns("prenda")
            ]
            assert columns.count("size_mode") == 1
    finally:
        with second_app.app_context():
            db.session.remove()
            db.engine.dispose()

