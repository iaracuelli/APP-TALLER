"""Regresión de las specs 001 a 004 con acceso (spec 005, T4; RF-17, 21, 26, 29-31; RNF-7).

Con datos de 001 a 004 y contraseña configurada, la API con sesión responde
igual que en modo sin contraseña; activar, cambiar o quitar la contraseña no
toca datos ni fotos; las tablas nuevas no cambian conteos, resultados ni
agregan autoría o historial; sin sesión solo queda lo público; y la regla de
archivos públicos queda preparada para el service worker de la spec 006.
"""

import json
import shutil
from pathlib import Path

import pytest
from sqlalchemy import inspect, text

import backend.app as app_module
from backend.app import create_app
from backend.config import FRONTEND_DIR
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

PASSWORD = "Taller Ñandú #3"
OTHER_PASSWORD = "Otra Clave #9"
UNAUTHORIZED_BODY = {"error": {"code": "UNAUTHORIZED", "message": "No autorizado"}}
DOMAIN_TABLES = [
    "marca",
    "carpeta",
    "prenda",
    "variante",
    "stock",
    "foto",
    "pieza_conjunto",
    "talle",
    "supply",
    "note",
    "note_photo",
]
DATA_ROUTES_WITHOUT_IDS = [
    "/api/brands",
    "/api/search",
    "/api/archived",
    "/api/supplies",
    "/api/notes",
]
FORBIDDEN_KEYS = {
    "user",
    "usuario",
    "username",
    "author",
    "autor",
    "created_by",
    "updated_by",
    "login_history",
    "history",
    "historial",
    "last_login",
    "ip",
    "password",
    "token",
}
FORBIDDEN_COLUMNS = {
    "user_id",
    "usuario_id",
    "user",
    "usuario",
    "author",
    "autor",
    "created_by",
    "updated_by",
    "history",
    "historial",
    "login_history",
    "ip",
    "ip_address",
}
PUBLIC_ASSETS = [
    "/",
    "/css/styles.css",
    "/js/api.js",
    "/js/auth.js",
    "/js/router.js",
    "/js/ui.js",
    "/fonts/fraunces-600.woff2",
    "/fonts/inter-var.woff2",
]


def make_config(tmp_path, db_name="test.db", password=None, uploads="uploads", **extra):
    config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / db_name).as_posix()}",
        "UPLOAD_FOLDER": str(tmp_path / uploads),
        "AUTH_PASSWORD": password,
        "AUTH_PRODUCTION": False,
        "AUTH_IP_HEADER": None,
    }
    config.update(extra)
    return config


def make_app(tmp_path, db_name="test.db", password=None, uploads="uploads", **extra):
    return create_app(
        make_config(tmp_path, db_name=db_name, password=password, uploads=uploads, **extra)
    )


def dispose(application):
    with application.app_context():
        db.session.remove()
        db.engine.dispose()


def seed_rich_data(application, uploads_dir):
    """Datos representativos de las specs 001 a 004 con fotos reales en uploads/."""
    uploads_dir.mkdir(parents=True, exist_ok=True)
    images = {
        "blusa-1.jpg": b"JPEG-BLUSA-1",
        "blusa-2.jpg": b"JPEG-BLUSA-2",
        "variante.jpg": b"JPEG-VARIANTE",
        "conjunto.jpg": b"JPEG-CONJUNTO",
        "tercero.jpg": b"JPEG-TERCERO",
        "nota.jpg": b"JPEG-NOTA",
    }
    for name, data in images.items():
        (uploads_dir / name).write_bytes(data)

    with application.app_context():
        brand = Brand(name="Taller", name_key="taller", type="propia")
        third = Brand(name="Terceros", name_key="terceros", type="terceros")
        db.session.add_all([brand, third])
        db.session.flush()

        root = Folder(name="Vestidos", name_key="vestidos", brand_id=brand.id)
        basicos = Folder(name="Básicos", name_key="basicos", brand_id=brand.id)
        third_folder = Folder(name="Fichas", name_key="fichas", brand_id=third.id)
        db.session.add_all([root, basicos, third_folder])
        db.session.flush()
        child = Folder(
            name="Fiesta", name_key="fiesta", brand_id=brand.id, parent_id=root.id
        )
        db.session.add(child)
        db.session.flush()

        blusa = Garment(
            name="Blusa Alba",
            name_key="blusa alba",
            kind="prenda",
            description="blusa de seda",
            fabric="seda",
            folder_id=child.id,
        )
        pantalon = Garment(
            name="Pantalón",
            name_key="pantalon",
            kind="prenda",
            description="pantalón lino",
            fabric="lino",
            folder_id=root.id,
        )
        conjunto = Garment(
            name="Conjunto Alba",
            name_key="conjunto alba",
            kind="conjunto",
            description="conjunto de fiesta",
            folder_id=root.id,
        )
        archivada = Garment(
            name="Camisa vieja",
            name_key="camisa vieja",
            kind="prenda",
            folder_id=basicos.id,
            archived=True,
        )
        ficha = Garment(
            name="Chaqueta ajena",
            name_key="chaqueta ajena",
            kind="prenda",
            description="ficha técnica",
            folder_id=third_folder.id,
        )
        db.session.add_all([blusa, pantalon, conjunto, archivada, ficha])
        db.session.flush()

        rojo = Variant(garment_id=blusa.id, name="Rojo", name_key="rojo")
        azul = Variant(garment_id=blusa.id, name="Azul", name_key="azul")
        db.session.add_all([rojo, azul])
        db.session.flush()

        db.session.add_all(
            [
                Size(garment_id=blusa.id, value=90),
                Size(garment_id=blusa.id, value=95),
                Size(garment_id=pantalon.id, value=100),
            ]
        )
        db.session.add_all(
            [
                Stock(
                    prenda_id=blusa.id,
                    variante_id=rojo.id,
                    variante_key=rojo.id,
                    talle=90,
                    cantidad=4,
                ),
                Stock(
                    prenda_id=blusa.id,
                    variante_id=None,
                    variante_key=0,
                    talle=95,
                    cantidad=8,
                ),
                Stock(
                    prenda_id=pantalon.id,
                    variante_id=None,
                    variante_key=0,
                    talle=100,
                    cantidad=1,
                ),
            ]
        )

        blusa_photo = Photo(garment_id=blusa.id, filename="blusa-1.jpg", position=1)
        blusa_photo_2 = Photo(garment_id=blusa.id, filename="blusa-2.jpg", position=2)
        variant_photo = Photo(variant_id=rojo.id, filename="variante.jpg", position=1)
        conjunto_photo = Photo(garment_id=conjunto.id, filename="conjunto.jpg", position=1)
        tercero_photo = Photo(garment_id=ficha.id, filename="tercero.jpg", position=1)
        db.session.add_all(
            [blusa_photo, blusa_photo_2, variant_photo, conjunto_photo, tercero_photo]
        )
        db.session.flush()

        db.session.add_all(
            [
                SetPiece(conjunto_id=conjunto.id, pieza_id=blusa.id, position=1),
                SetPiece(conjunto_id=conjunto.id, pieza_id=pantalon.id, position=2),
            ]
        )

        supply_1 = Supply(name="Hilo", quantity="2", bought=False, position=1)
        supply_2 = Supply(name="Elástico", quantity="3 metros", bought=True, position=2)
        db.session.add_all([supply_1, supply_2])
        db.session.flush()

        note = Note(title="Lista de compras", text="comprar tela\nhilo rojo")
        db.session.add(note)
        db.session.flush()
        note_photo = NotePhoto(note_id=note.id, filename="nota.jpg", position=1)
        db.session.add(note_photo)
        db.session.flush()
        note_empty = Note(title="Recordatorio", text="")
        db.session.add(note_empty)
        db.session.commit()

        return {
            "brand": brand.id,
            "third": third.id,
            "folder": root.id,
            "basicos": basicos.id,
            "third_folder": third_folder.id,
            "child": child.id,
            "blusa": blusa.id,
            "pantalon": pantalon.id,
            "conjunto": conjunto.id,
            "archivada": archivada.id,
            "ficha": ficha.id,
            "rojo": rojo.id,
            "azul": azul.id,
            "blusa_photo": blusa_photo.id,
            "blusa_photo_2": blusa_photo_2.id,
            "variant_photo": variant_photo.id,
            "conjunto_photo": conjunto_photo.id,
            "tercero_photo": tercero_photo.id,
            "supply": supply_1.id,
            "supply_bought": supply_2.id,
            "note": note.id,
            "note_photo": note_photo.id,
            "note_empty": note_empty.id,
        }


def read_calls(ids):
    b = ids["brand"]
    third = ids["third"]
    f = ids["folder"]
    child = ids["child"]
    g = ids["blusa"]
    s = ids["conjunto"]
    n = ids["note"]
    return [
        "/api/brands",
        f"/api/brands/{b}/folders",
        f"/api/brands/{third}/folders",
        f"/api/folders/{f}",
        f"/api/folders/{child}",
        f"/api/folders/{f}?with_photos=1",
        f"/api/folders/{f}?page=1&with_photos=1",
        f"/api/garments/{g}",
        f"/api/garments/{s}",
        f"/api/garments/{g}/sets",
        f"/api/garments/{g}/deletion-preview",
        f"/api/garments/{s}/deletion-preview",
        f"/api/variants/{ids['rojo']}/deletion-preview",
        "/api/search",
        "/api/search?q=alba",
        "/api/search?q=seda",
        f"/api/search?brand={b}",
        f"/api/search?folder={f}",
        f"/api/search?brand_type=propia&state=con_stock",
        f"/api/search?size=90",
        f"/api/search?variant={ids['rojo']}",
        "/api/archived",
        "/api/supplies",
        "/api/supplies/clear-preview",
        "/api/notes",
        f"/api/notes/{n}",
        f"/api/notes/{n}/deletion-preview",
        "/uploads/blusa-1.jpg",
        "/uploads/variante.jpg",
        "/uploads/nota.jpg",
    ]


def table_rows(application, table):
    with application.app_context():
        return [
            tuple(row)
            for row in db.session.execute(
                text(f'SELECT * FROM "{table}" ORDER BY rowid')
            ).all()
        ]


def domain_snapshot(application):
    return {table: table_rows(application, table) for table in DOMAIN_TABLES}


def uploads_snapshot(directory):
    return {
        path.name: path.read_bytes()
        for path in sorted(Path(directory).iterdir())
        if path.is_file()
    }


def response_signature(response):
    content_type = response.headers.get("Content-Type", "")
    if "application/json" in content_type:
        return response.status_code, response.get_json()
    return response.status_code, response.data


def assert_no_forbidden_keys(value, path="respuesta"):
    if isinstance(value, dict):
        for key, child in value.items():
            assert str(key).lower() not in FORBIDDEN_KEYS, f"{path}.{key} no debe exponerse"
            assert_no_forbidden_keys(child, f"{path}.{key}")
    elif isinstance(value, list):
        for index, item in enumerate(value):
            assert_no_forbidden_keys(item, f"{path}[{index}]")


def login(client, password=PASSWORD):
    response = client.post("/api/auth/login", json={"password": password})
    assert response.status_code == 200, response.get_data(as_text=True)
    assert response.get_json() == {"authenticated": True}
    return response


# --- Mismas respuestas con sesión que en modo sin contraseña --------------


def test_session_api_matches_no_password_mode_and_preserves_data(tmp_path):
    base = make_app(tmp_path, db_name="base.db", password=None, uploads="base_uploads")
    try:
        ids = seed_rich_data(base, Path(base.config["UPLOAD_FOLDER"]))
    finally:
        dispose(base)

    for name in ("open.db", "locked.db"):
        shutil.copy2(tmp_path / "base.db", tmp_path / name)
    shutil.copytree(tmp_path / "base_uploads", tmp_path / "open_uploads")
    shutil.copytree(tmp_path / "base_uploads", tmp_path / "locked_uploads")
    uploads_before = uploads_snapshot(tmp_path / "base_uploads")

    open_app = make_app(tmp_path, db_name="open.db", password=None, uploads="open_uploads")
    locked_app = make_app(
        tmp_path, db_name="locked.db", password=PASSWORD, uploads="locked_uploads"
    )
    try:
        open_client = open_app.test_client()
        open_data_before = domain_snapshot(open_app)
        open_responses = {
            path: response_signature(open_client.get(path))
            for path in read_calls(ids)
        }

        locked_client = locked_app.test_client()
        locked_before = domain_snapshot(locked_app)

        # Sin sesión no hay datos: ni API ni fotos.
        for path in DATA_ROUTES_WITHOUT_IDS + [f"/api/folders/{ids['folder']}"]:
            denied = locked_client.get(path)
            assert denied.status_code == 401, path
            assert denied.get_json() == UNAUTHORIZED_BODY
        for name in ("blusa-1.jpg", "inexistente.jpg"):
            denied = locked_client.get(f"/uploads/{name}")
            assert denied.status_code == 401
            assert denied.get_json() == UNAUTHORIZED_BODY
            assert b"JPEG" not in denied.data

        login(locked_client)

        locked_responses = {}
        for path in read_calls(ids):
            response = locked_client.get(path)
            locked_responses[path] = response_signature(response)
            if path.startswith("/api/"):
                assert_no_forbidden_keys(response.get_json(), path)

        assert locked_responses == open_responses
        # Las lecturas y el login no tocan datos de 001 a 004 ni fotos.
        assert domain_snapshot(locked_app) == locked_before
        assert domain_snapshot(open_app) == open_data_before
        assert uploads_snapshot(tmp_path / "locked_uploads") == uploads_before

        # Escrituras equivalentes dan el mismo resultado en ambos modos.
        writes = [
            ("patch", f"/api/notes/{ids['note']}", {"json": {"title": "Lista editada"}}),
            (
                "put",
                f"/api/garments/{ids['blusa']}/stock",
                {"json": {"talle": 95, "variant_id": None, "cantidad": 12}},
            ),
            ("post", "/api/supplies", {"json": {"name": "Botón", "quantity": "10"}}),
            ("patch", f"/api/garments/{ids['blusa']}", {"json": {"name": "Blusa Alba II"}}),
        ]
        for method, path, kwargs in writes:
            open_result = response_signature(getattr(open_client, method)(path, **kwargs))
            locked_result = response_signature(
                getattr(locked_client, method)(path, **kwargs)
            )
            assert locked_result == open_result, (method, path)
        assert domain_snapshot(locked_app) == domain_snapshot(open_app)
        assert uploads_snapshot(tmp_path / "locked_uploads") == uploads_before
        assert uploads_snapshot(tmp_path / "open_uploads") == uploads_before
    finally:
        dispose(open_app)
        dispose(locked_app)


# --- Activar, cambiar y quitar la contraseña conserva datos y fotos -------


def test_switching_password_on_off_preserves_data_and_photos(tmp_path):
    first = make_app(tmp_path, db_name="shared.db", password=None, uploads="uploads")
    try:
        ids = seed_rich_data(first, Path(first.config["UPLOAD_FOLDER"]))
        baseline_data = domain_snapshot(first)
        baseline_uploads = uploads_snapshot(tmp_path / "uploads")
        open_client = first.test_client()
        baseline_responses = {
            path: response_signature(open_client.get(path))
            for path in read_calls(ids)
        }
    finally:
        dispose(first)

    phases = [
        (PASSWORD, 1, 0),
        (OTHER_PASSWORD, 1, 0),
        (None, 0, 0),
    ]
    for password, state_rows, session_rows in phases:
        application = make_app(
            tmp_path, db_name="shared.db", password=password, uploads="uploads"
        )
        try:
            assert domain_snapshot(application) == baseline_data
            assert uploads_snapshot(tmp_path / "uploads") == baseline_uploads
            with application.app_context():
                assert AuthState.query.count() == state_rows
                assert AuthSession.query.count() == session_rows

            client = application.test_client()
            if password:
                login(client, password)
                for path in read_calls(ids):
                    assert response_signature(client.get(path)) == baseline_responses[path]
            else:
                for path in read_calls(ids):
                    assert response_signature(client.get(path)) == baseline_responses[path]
            assert domain_snapshot(application) == baseline_data
            assert uploads_snapshot(tmp_path / "uploads") == baseline_uploads
        finally:
            dispose(application)


# --- Tablas nuevas sin autoría, historial ni cambios de conteos ----------


def test_new_tables_add_only_access_state_and_no_authoring(tmp_path):
    application = make_app(tmp_path, db_name="test.db", password=PASSWORD)
    try:
        ids = seed_rich_data(application, Path(application.config["UPLOAD_FOLDER"]))
        with application.app_context():
            tables = set(inspect(db.engine).get_table_names())
            assert tables == set(DOMAIN_TABLES) | {"auth_session", "auth_state"}
            for table in tables:
                columns = {column["name"] for column in inspect(db.engine).get_columns(table)}
                assert not (columns & FORBIDDEN_COLUMNS), (table, columns)

            auth_session_columns = {
                column["name"]
                for column in inspect(db.engine).get_columns("auth_session")
            }
            auth_state_columns = {
                column["name"]
                for column in inspect(db.engine).get_columns("auth_state")
            }
            assert auth_session_columns == {"id", "token_hash", "created_at", "expires_at"}
            assert auth_state_columns == {"id", "password_fingerprint"}

            expected_counts = {
                "marca": 2,
                "carpeta": 4,
                "prenda": 5,
                "variante": 2,
                "stock": 3,
                "foto": 5,
                "pieza_conjunto": 2,
                "talle": 3,
                "supply": 2,
                "note": 2,
                "note_photo": 1,
            }
            for table, count in expected_counts.items():
                total = db.session.execute(
                    text(f'SELECT COUNT(*) FROM "{table}"')
                ).scalar_one()
                assert total == count

        client = application.test_client()
        login(client)
        for path in read_calls(ids):
            response = client.get(path)
            assert response.status_code == 200, path
            if path.startswith("/api/"):
                body = response.get_data(as_text=True)
                assert_no_forbidden_keys(response.get_json(), path)
                for hidden in ("auth_state", "auth_session", "password_fingerprint", "token_hash"):
                    assert hidden not in body

        with application.app_context():
            assert AuthSession.query.count() == 1
            assert AuthState.query.count() == 1
    finally:
        dispose(application)


# --- Público sin sesión y regla preparada para el service worker ----------


def test_public_assets_open_and_data_closed_without_session(tmp_path):
    application = make_app(tmp_path, password=PASSWORD)
    try:
        uploads_dir = Path(application.config["UPLOAD_FOLDER"])
        seed_rich_data(application, uploads_dir)
        client = application.test_client()

        for path in PUBLIC_ASSETS:
            response = client.get(path)
            assert response.status_code == 200, path
            for secret in ("Blusa Alba", "Lista de compras", "Hilo", "JPEG"):
                assert secret.encode("utf-8") not in response.data, (path, secret)

        assert client.get("/api/auth/status").status_code == 200
        assert client.post(
            "/api/auth/login", json={"password": "mala"}
        ).status_code == 401

        with application.app_context():
            ids = {
                "brand": Brand.query.first().id,
                "folder": Folder.query.first().id,
                "garment": Garment.query.filter_by(kind="prenda").first().id,
                "note": Note.query.first().id,
            }
        private_paths = [
            "/api/brands",
            f"/api/brands/{ids['brand']}/folders",
            f"/api/folders/{ids['folder']}",
            f"/api/garments/{ids['garment']}",
            "/api/search",
            "/api/supplies",
            "/api/notes",
            f"/api/notes/{ids['note']}",
            "/uploads/blusa-1.jpg",
            "/uploads/nota.jpg",
            "/uploads/no-existe.jpg",
        ]
        for path in private_paths:
            response = client.get(path)
            assert response.status_code == 401, path
            assert response.get_json() == UNAUTHORIZED_BODY
            assert b"JPEG" not in response.data
    finally:
        dispose(application)


def test_service_worker_is_absent_and_public_rule_waits_for_006(tmp_path, monkeypatch):
    existing = {
        path.relative_to(FRONTEND_DIR).as_posix().lower()
        for path in FRONTEND_DIR.rglob("*")
        if path.is_file()
    }
    assert not any(
        name.endswith(("service-worker.js", "sw.js", ".webmanifest"))
        for name in existing
    )
    assert not any(name.startswith("icons/") for name in existing)

    # Hoy no existen: sin sesión no son públicos ni dan acceso a datos.
    application = make_app(tmp_path, db_name="today.db", password=PASSWORD)
    try:
        client = application.test_client()
        for path in ("/service-worker.js", "/manifest.webmanifest", "/icons/icon-192.png"):
            response = client.get(path)
            assert response.status_code == 401, path
            assert response.get_json() == UNAUTHORIZED_BODY
        login(client)
        for path in ("/service-worker.js", "/manifest.webmanifest", "/icons/icon-192.png"):
            assert client.get(path).status_code == 404, path
    finally:
        dispose(application)

    # La regla queda preparada: si en la spec 006 se agregan esos archivos al
    # frontend, quedan públicos sin sesión y la API y uploads siguen cerrados.
    future_frontend = tmp_path / "future_frontend"
    shutil.copytree(FRONTEND_DIR, future_frontend)
    (future_frontend / "manifest.webmanifest").write_text(
        json.dumps({"name": "App del Taller"}), encoding="utf-8"
    )
    (future_frontend / "service-worker.js").write_text(
        "self.addEventListener('fetch', () => {});", encoding="utf-8"
    )
    icons = future_frontend / "icons"
    icons.mkdir()
    (icons / "icon-192.png").write_bytes(b"\x89PNG\r\n\x1a\nICONO")
    monkeypatch.setattr(app_module, "FRONTEND_DIR", future_frontend)

    future = make_app(tmp_path, db_name="future.db", password=PASSWORD)
    try:
        client = future.test_client()
        public = {
            "/manifest.webmanifest": b"App del Taller",
            "/service-worker.js": b"addEventListener",
            "/icons/icon-192.png": b"ICONO",
        }
        for path, marker in public.items():
            response = client.get(path)
            assert response.status_code == 200, path
            assert marker in response.data
        assert client.get("/api/brands").status_code == 401
        assert client.get("/uploads/foto.jpg").status_code == 401
    finally:
        dispose(future)
