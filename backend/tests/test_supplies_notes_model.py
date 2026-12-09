"""Tests de las tablas de insumos y notas y del arranque sin migrar (RF-1, RF-16, RNF-3)."""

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
    NotePhoto,
    Photo,
    Supply,
    Variant,
)


def seed_garment_with_photo(app):
    """Crea marca propia, carpeta, prenda, variante y foto; devuelve los ids."""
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
        photo = Photo(garment_id=garment.id, filename="blusa.jpg", position=1)
        db.session.add_all([variant, photo])
        db.session.commit()

        return {
            "brand_id": brand.id,
            "folder_id": folder.id,
            "garment_id": garment.id,
            "variant_id": variant.id,
            "photo_id": photo.id,
        }


def test_supply_starts_pending_at_position_one(app):
    with app.app_context():
        supply = Supply(name="Elástico", quantity="2 metros")
        db.session.add(supply)
        db.session.commit()

        assert supply.bought is False
        assert supply.position == 1


def test_note_starts_with_empty_text_and_a_creation_date(app):
    with app.app_context():
        note = Note(title="Lista de compras")
        db.session.add(note)
        db.session.commit()

        assert note.text == ""
        assert note.created_at is not None


def test_duplicate_note_photo_filename_is_rejected(app):
    with app.app_context():
        note = Note(title="Proveedor")
        db.session.add(note)
        db.session.flush()
        db.session.add(NotePhoto(note_id=note.id, filename="repetida.jpg"))
        db.session.commit()

        db.session.add(NotePhoto(note_id=note.id, filename="repetida.jpg"))
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_repeated_supplies_and_note_titles_are_separate_rows(app):
    with app.app_context():
        db.session.add_all(
            [
                Supply(name="Elástico", quantity="2 metros"),
                Supply(name="Elástico", quantity="2 metros"),
                Supply(name="Elástico", quantity="3 metros"),
                Note(title="Lista de compras"),
                Note(title="Lista de compras"),
            ]
        )
        db.session.commit()

        assert Supply.query.count() == 3
        assert Note.query.count() == 2


def test_note_photo_requires_an_existing_note(app):
    with app.app_context():
        foreign_keys = inspect(db.engine).get_foreign_keys("note_photo")

        assert [
            (fk["constrained_columns"], fk["referred_table"], fk["referred_columns"])
            for fk in foreign_keys
        ] == [(["note_id"], "note", ["id"])]

    # SQLite solo controla la clave foránea con el PRAGMA encendido.
    path = app.config["SQLALCHEMY_DATABASE_URI"].replace("sqlite:///", "")
    connection = sqlite3.connect(path)
    try:
        connection.execute("PRAGMA foreign_keys=ON")
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "INSERT INTO note_photo (note_id, filename, position)"
                " VALUES (?, ?, ?)",
                (999, "huerfana.jpg", 1),
            )
    finally:
        connection.close()


def test_supply_position_below_one_is_rejected(app):
    with app.app_context():
        db.session.add(Supply(name="Elástico", quantity="2 metros", position=0))
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_note_photo_position_below_one_is_rejected(app):
    with app.app_context():
        note = Note(title="Proveedor")
        db.session.add(note)
        db.session.flush()
        db.session.add(
            NotePhoto(note_id=note.id, filename="foto.jpg", position=0)
        )
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_deleting_a_note_keeps_garments_and_their_photos(app):
    ids = seed_garment_with_photo(app)

    with app.app_context():
        note = Note(title="Lista", text="Comprar elástico")
        db.session.add(note)
        db.session.flush()
        db.session.add(NotePhoto(note_id=note.id, filename="nota.jpg", position=1))
        db.session.commit()

        db.session.delete(note)
        db.session.commit()

        assert Note.query.count() == 0
        assert NotePhoto.query.count() == 0
        assert Garment.query.count() == 1
        assert Photo.query.count() == 1
        assert db.session.get(Photo, ids["photo_id"]).filename == "blusa.jpg"


def test_starting_over_existing_data_keeps_it_and_adds_empty_tables(tmp_path):
    config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / 'keep.db').as_posix()}",
        "UPLOAD_FOLDER": str(tmp_path / "uploads"),
    }
    first_app = create_app(config)

    with first_app.app_context():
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
        photo = Photo(garment_id=garment.id, filename="blusa.jpg", position=1)
        db.session.add_all([variant, photo])
        db.session.commit()
        ids = {
            "brand": brand.id,
            "folder": folder.id,
            "garment": garment.id,
            "variant": variant.id,
            "photo": photo.id,
        }
        db.session.remove()
        db.engine.dispose()

    second_app = create_app(config)
    try:
        with second_app.app_context():
            assert [item.name for item in Brand.query.all()] == ["Taller"]
            assert [item.name for item in Folder.query.all()] == ["Vestidos"]
            assert [item.name for item in Garment.query.all()] == ["Blusa"]
            assert [item.name for item in Variant.query.all()] == ["Rojo"]
            assert [item.filename for item in Photo.query.all()] == ["blusa.jpg"]
            assert {
                "brand": Brand.query.first().id,
                "folder": Folder.query.first().id,
                "garment": Garment.query.first().id,
                "variant": Variant.query.first().id,
                "photo": Photo.query.first().id,
            } == ids

            tables = set(inspect(db.engine).get_table_names())
            assert {"supply", "note", "note_photo"} <= tables
            assert Supply.query.count() == 0
            assert Note.query.count() == 0
            assert NotePhoto.query.count() == 0

            checks = {
                check["name"]
                for check in inspect(db.engine).get_check_constraints("foto")
            }
            assert "ck_foto_un_dueno" in checks
            columns = {
                column["name"]
                for column in inspect(db.engine).get_columns("foto")
            }
            assert columns == {
                "id",
                "garment_id",
                "variant_id",
                "filename",
                "position",
            }

            db.session.add(
                Photo(
                    garment_id=ids["garment"],
                    variant_id=ids["variant"],
                    filename="dos_duenos.jpg",
                )
            )
            with pytest.raises(IntegrityError):
                db.session.commit()
            db.session.rollback()
    finally:
        for application in (first_app, second_app):
            with application.app_context():
                db.session.remove()
                db.engine.dispose()
