"""Tests de las tablas de acceso, la huella y las sesiones al arrancar (RF-1, 13, 16, RNF-7)."""

from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import inspect, text
from sqlalchemy.exc import IntegrityError

from backend.app import create_app
from backend.db import db
from backend.models import (
    AuthSession,
    AuthState,
    Brand,
    Folder,
    Garment,
    Note,
    NotePhoto,
    Photo,
    SetPiece,
    Size,
    Stock,
    Supply,
    Variant,
)
from backend.services import auth

PASSWORD = "Taller Ñandú #3"
OTHER_PASSWORD = "Otra Clave #9"


def make_config(tmp_path, **extra):
    config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / 'test.db').as_posix()}",
        "UPLOAD_FOLDER": str(tmp_path / "uploads"),
    }
    config.update(extra)
    return config


def dispose(application):
    with application.app_context():
        db.session.remove()
        db.engine.dispose()


def make_app(tmp_path, password=None, **extra):
    return create_app(make_config(tmp_path, AUTH_PASSWORD=password, **extra))


def add_session(application, token="token-de-prueba"):
    now = datetime.now(timezone.utc)
    with application.app_context():
        session = AuthSession(
            token_hash=auth.token_hash(token),
            created_at=now,
            expires_at=now + timedelta(days=30),
        )
        db.session.add(session)
        db.session.commit()
        return session.id


def session_count(application):
    with application.app_context():
        return AuthSession.query.count()


def state_row(application):
    with application.app_context():
        return db.session.get(AuthState, 1)


# --- Creación de tablas sin tocar datos existentes ------------------------


def seed_existing_data(application):
    with application.app_context():
        brand = Brand(name="Taller", name_key="taller", type="propia")
        third = Brand(name="Terceros", name_key="terceros", type="terceros")
        db.session.add_all([brand, third])
        db.session.flush()

        folder = Folder(name="Vestidos", name_key="vestidos", brand_id=brand.id)
        db.session.add(folder)
        db.session.flush()

        garment = Garment(
            name="Blusa",
            name_key="blusa",
            kind="prenda",
            description="descripción",
            fabric="algodón",
            folder_id=folder.id,
        )
        set_garment = Garment(
            name="Conjunto",
            name_key="conjunto",
            kind="conjunto",
            folder_id=folder.id,
        )
        db.session.add_all([garment, set_garment])
        db.session.flush()

        variant = Variant(garment_id=garment.id, name="Rojo", name_key="rojo")
        size = Size(garment_id=garment.id, value=90)
        photo = Photo(garment_id=garment.id, filename="blusa.jpg", position=1)
        set_piece = SetPiece(
            conjunto_id=set_garment.id, pieza_id=garment.id, position=1
        )
        db.session.add_all([variant, size, photo, set_piece])
        db.session.flush()

        stock = Stock(
            prenda_id=garment.id,
            variante_id=variant.id,
            variante_key=variant.id,
            talle=90,
            cantidad=4,
        )
        supply = Supply(name="Elástico", quantity="2 metros", position=1)
        note = Note(title="Lista", text="comprar tela")
        db.session.add_all([stock, supply, note])
        db.session.flush()
        note_photo = NotePhoto(note_id=note.id, filename="nota.jpg", position=1)
        db.session.add(note_photo)
        db.session.commit()

        return {
            "brands": Brand.query.count(),
            "folders": Folder.query.count(),
            "garments": Garment.query.count(),
            "variants": Variant.query.count(),
            "sizes": Size.query.count(),
            "photos": Photo.query.count(),
            "set_pieces": SetPiece.query.count(),
            "stock": Stock.query.count(),
            "supplies": Supply.query.count(),
            "notes": Note.query.count(),
            "note_photos": NotePhoto.query.count(),
        }


def data_snapshot(application):
    with application.app_context():
        return {
            "brands": [(b.id, b.name, b.type) for b in Brand.query.order_by(Brand.id)],
            "folders": [
                (f.id, f.name, f.brand_id, f.parent_id)
                for f in Folder.query.order_by(Folder.id)
            ],
            "garments": [
                (g.id, g.name, g.kind, g.folder_id, g.description, g.fabric)
                for g in Garment.query.order_by(Garment.id)
            ],
            "variants": [
                (v.id, v.garment_id, v.name) for v in Variant.query.order_by(Variant.id)
            ],
            "sizes": [
                (s.id, s.garment_id, s.value) for s in Size.query.order_by(Size.id)
            ],
            "photos": [
                (p.id, p.garment_id, p.filename, p.position)
                for p in Photo.query.order_by(Photo.id)
            ],
            "set_pieces": [
                (p.id, p.conjunto_id, p.pieza_id, p.position)
                for p in SetPiece.query.order_by(SetPiece.id)
            ],
            "stock": [
                (s.id, s.prenda_id, s.variante_id, s.talle, s.cantidad)
                for s in Stock.query.order_by(Stock.id)
            ],
            "supplies": [
                (s.id, s.name, s.quantity, s.bought)
                for s in Supply.query.order_by(Supply.id)
            ],
            "notes": [
                (n.id, n.title, n.text) for n in Note.query.order_by(Note.id)
            ],
            "note_photos": [
                (p.id, p.note_id, p.filename)
                for p in NotePhoto.query.order_by(NotePhoto.id)
            ],
        }


def test_new_tables_start_empty_without_password(app):
    with app.app_context():
        tables = set(inspect(db.engine).get_table_names())
        assert "auth_session" in tables
        assert "auth_state" in tables
        assert AuthSession.query.count() == 0
        assert AuthState.query.count() == 0


def test_startup_on_existing_data_creates_tables_without_changing_data(tmp_path):
    first = make_app(tmp_path, password=None)
    try:
        counts = seed_existing_data(first)
        before = data_snapshot(first)
    finally:
        dispose(first)

    second = make_app(tmp_path, password=PASSWORD)
    try:
        after = data_snapshot(second)
        assert after == before
        with second.app_context():
            tables = set(inspect(db.engine).get_table_names())
            assert "auth_session" in tables
            assert "auth_state" in tables
            assert AuthSession.query.count() == 0
            assert AuthState.query.count() == 1
            assert {
                "brands": Brand.query.count(),
                "folders": Folder.query.count(),
                "garments": Garment.query.count(),
                "variants": Variant.query.count(),
                "sizes": Size.query.count(),
                "photos": Photo.query.count(),
                "set_pieces": SetPiece.query.count(),
                "stock": Stock.query.count(),
                "supplies": Supply.query.count(),
                "notes": Note.query.count(),
                "note_photos": NotePhoto.query.count(),
            } == counts
    finally:
        dispose(second)


# --- Una sola fila en auth_state y solo la huella -------------------------


def test_auth_state_allows_only_row_id_one(app):
    with app.app_context():
        db.session.add(AuthState(id=2, password_fingerprint="x"))
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()


def test_auth_state_stores_only_fingerprint_and_password_is_not_in_database(
    tmp_path,
):
    application = make_app(tmp_path, password=PASSWORD)
    try:
        with application.app_context():
            state = db.session.get(AuthState, 1)
            assert state is not None
            assert state.password_fingerprint == auth.password_fingerprint(PASSWORD)
            assert state.password_fingerprint != PASSWORD
            assert PASSWORD not in state.password_fingerprint
            assert AuthState.query.count() == 1

            # Ninguna tabla de la base contiene la contraseña.
            tables = inspect(db.engine).get_table_names()
            for table in tables:
                rows = db.session.execute(
                    text(f'SELECT * FROM "{table}"')
                ).fetchall()
                for row in rows:
                    for value in row:
                        if isinstance(value, str):
                            assert PASSWORD not in value
    finally:
        dispose(application)


# --- token_hash único ------------------------------------------------------


def test_token_hash_is_unique_and_accepts_different_hashes(app):
    now = datetime.now(timezone.utc)
    with app.app_context():
        first_hash = auth.token_hash("token-uno")
        db.session.add(
            AuthSession(
                token_hash=first_hash,
                created_at=now,
                expires_at=now + timedelta(days=30),
            )
        )
        db.session.commit()

        db.session.add(
            AuthSession(
                token_hash=first_hash,
                created_at=now,
                expires_at=now + timedelta(days=30),
            )
        )
        with pytest.raises(IntegrityError):
            db.session.commit()
        db.session.rollback()

        db.session.add(
            AuthSession(
                token_hash=auth.token_hash("token-dos"),
                created_at=now,
                expires_at=now + timedelta(days=30),
            )
        )
        db.session.commit()
        assert AuthSession.query.count() == 2


# --- Arranque con contraseña: huella y sesiones ---------------------------


def test_first_startup_creates_fingerprint_and_second_keeps_sessions(tmp_path):
    first = make_app(tmp_path, password=PASSWORD)
    try:
        state = state_row(first)
        assert state is not None
        assert state.id == 1
        assert state.password_fingerprint == auth.password_fingerprint(PASSWORD)
        add_session(first, "sesion-1")
        assert session_count(first) == 1
    finally:
        dispose(first)

    second = make_app(tmp_path, password=PASSWORD)
    try:
        assert session_count(second) == 1
        state = state_row(second)
        assert state.password_fingerprint == auth.password_fingerprint(PASSWORD)
    finally:
        dispose(second)


def test_password_change_deletes_sessions_and_old_fingerprint_no_longer_matches(
    tmp_path,
):
    first = make_app(tmp_path, password=PASSWORD)
    try:
        add_session(first, "sesion-1")
        add_session(first, "sesion-2")
        assert session_count(first) == 2
    finally:
        dispose(first)

    second = make_app(tmp_path, password=OTHER_PASSWORD)
    try:
        assert session_count(second) == 0
        state = state_row(second)
        assert state.password_fingerprint == auth.password_fingerprint(OTHER_PASSWORD)
        assert state.password_fingerprint != auth.password_fingerprint(PASSWORD)
    finally:
        dispose(second)

    # Volver a la contraseña anterior no revive sesiones.
    third = make_app(tmp_path, password=PASSWORD)
    try:
        assert session_count(third) == 0
        state = state_row(third)
        assert state.password_fingerprint == auth.password_fingerprint(PASSWORD)
    finally:
        dispose(third)


# --- Paso a modo sin contraseña -------------------------------------------


@pytest.mark.parametrize("password", [None, "", "   ", "\t\n"])
def test_switching_to_no_password_deletes_sessions_and_fingerprint(
    tmp_path, password
):
    first = make_app(tmp_path, password=PASSWORD)
    try:
        add_session(first, "sesion-1")
        assert session_count(first) == 1
    finally:
        dispose(first)

    second = make_app(tmp_path, password=password)
    try:
        assert session_count(second) == 0
        assert state_row(second) is None
        with second.app_context():
            assert AuthState.query.count() == 0
    finally:
        dispose(second)

    third = make_app(tmp_path, password=PASSWORD)
    try:
        assert session_count(third) == 0
        state = state_row(third)
        assert state is not None
        assert state.password_fingerprint == auth.password_fingerprint(PASSWORD)
    finally:
        dispose(third)


# --- Huella faltante con sesiones -----------------------------------------


def test_missing_state_row_with_sessions_discards_sessions_on_password_startup(
    tmp_path,
):
    first = make_app(tmp_path, password=PASSWORD)
    try:
        add_session(first, "sesion-huerfana")
        with first.app_context():
            db.session.query(AuthState).delete()
            db.session.commit()
            assert AuthState.query.count() == 0
            assert AuthSession.query.count() == 1
    finally:
        dispose(first)

    second = make_app(tmp_path, password=PASSWORD)
    try:
        assert session_count(second) == 0
        state = state_row(second)
        assert state is not None
        assert state.password_fingerprint == auth.password_fingerprint(PASSWORD)
    finally:
        dispose(second)
