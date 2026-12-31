"""Tests de la API de acceso, protección total, IP, cookie y caché (spec 005, T2)."""

import hashlib
import io
import logging
import shutil
from datetime import timezone
from pathlib import Path

import pytest
from sqlalchemy import text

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
NOW = 1_700_000_000
DAY = 24 * 60 * 60
SESSION_DAYS = 30 * DAY
UNAUTHORIZED_BODY = {"error": {"code": "UNAUTHORIZED", "message": "No autorizado"}}
INVALID_PASSWORD_BODY = {
    "error": {"code": "INVALID_PASSWORD", "message": "Contraseña incorrecta"}
}
FORBIDDEN_ORIGIN_BODY = {
    "error": {"code": "FORBIDDEN_ORIGIN", "message": "Origen no permitido"}
}
TABLES = [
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
    "auth_session",
    "auth_state",
]


class FakeClock:
    def __init__(self, start=NOW):
        self.now = start

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


@pytest.fixture()
def app_factory(tmp_path):
    apps = []

    def factory(
        *,
        password=PASSWORD,
        production=False,
        ip_header=None,
        clock=None,
        db_name="test.db",
    ):
        config = {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / db_name).as_posix()}",
            "UPLOAD_FOLDER": str(tmp_path / "uploads"),
            "AUTH_PASSWORD": password,
            "AUTH_PRODUCTION": production,
            "AUTH_IP_HEADER": ip_header,
        }
        if clock is not None:
            config["AUTH_CLOCK"] = clock
        application = create_app(config)
        apps.append(application)
        return application

    yield factory
    for application in apps:
        with application.app_context():
            db.session.remove()
            db.engine.dispose()
    shutil.rmtree(tmp_path, ignore_errors=True)


# --- Helpers ---------------------------------------------------------------


def make_client(app):
    return app.test_client(use_cookies=False)


def post_login(client, password=PASSWORD, *, ip=None, headers=None):
    kwargs = {"json": {"password": password}}
    if ip is not None:
        kwargs["environ_overrides"] = {"REMOTE_ADDR": ip}
    if headers:
        kwargs["headers"] = headers
    return client.post("/api/auth/login", **kwargs)


def set_cookie_header(response):
    headers = [
        value
        for value in response.headers.getlist("Set-Cookie")
        if value.startswith("taller_session=")
    ]
    assert len(headers) == 1, headers
    return headers[0]


def set_cookie_token(response):
    header = set_cookie_header(response)
    return header.split(";", 1)[0].split("=", 1)[1]


def cookie_attributes(header):
    attrs = {}
    for part in header.split(";")[1:]:
        part = part.strip()
        if "=" in part:
            name, value = part.split("=", 1)
            attrs[name.strip().lower()] = value.strip()
        else:
            attrs[part.lower()] = True
    return attrs


def auth_headers(token):
    return {"Cookie": f"taller_session={token}"}


def login_token(client, password=PASSWORD, **kwargs):
    response = post_login(client, password, **kwargs)
    assert response.status_code == 200, response.get_data(as_text=True)
    return set_cookie_token(response), response


def session_rows(app):
    with app.app_context():
        return [
            {
                "id": row.id,
                "token_hash": row.token_hash,
                "created_at": row.created_at,
                "expires_at": row.expires_at,
            }
            for row in AuthSession.query.order_by(AuthSession.id).all()
        ]


def to_epoch(value):
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.timestamp()


def db_snapshot(app):
    with app.app_context():
        return {
            table: [
                tuple(row)
                for row in db.session.execute(
                    text(f"SELECT * FROM {table} ORDER BY rowid")
                ).all()
            ]
            for table in TABLES
        }


def upload_snapshot(app):
    upload = Path(app.config["UPLOAD_FOLDER"])
    if not upload.exists():
        return {}
    return {
        path.name: path.read_bytes()
        for path in sorted(upload.iterdir())
        if path.is_file()
    }


def seed_sample(app):
    upload = Path(app.config["UPLOAD_FOLDER"])
    upload.mkdir(parents=True, exist_ok=True)
    (upload / "foto.jpg").write_bytes(b"FOTO-PRIVADA")
    (upload / "nota.jpg").write_bytes(b"NOTA-PRIVADA")
    with app.app_context():
        brand = Brand(name="Marca", name_key="marca", type="propia")
        db.session.add(brand)
        db.session.flush()
        folder = Folder(name="Carpeta", name_key="carpeta", brand_id=brand.id)
        db.session.add(folder)
        db.session.flush()
        garment = Garment(
            name="Prenda", name_key="prenda", kind="prenda", folder_id=folder.id
        )
        db.session.add(garment)
        db.session.flush()
        variant = Variant(garment_id=garment.id, name="Rojo", name_key="rojo")
        db.session.add(variant)
        db.session.flush()
        db.session.add(Size(garment_id=garment.id, value=90))
        db.session.add(
            Stock(
                prenda_id=garment.id,
                variante_id=variant.id,
                variante_key=variant.id,
                talle=90,
                cantidad=4,
            )
        )
        photo = Photo(garment_id=garment.id, filename="foto.jpg", position=1)
        db.session.add(photo)
        conjunto = Garment(
            name="Conjunto", name_key="conjunto", kind="conjunto", folder_id=folder.id
        )
        db.session.add(conjunto)
        db.session.flush()
        db.session.add(
            SetPiece(conjunto_id=conjunto.id, pieza_id=garment.id, position=1)
        )
        supply = Supply(name="Hilo", quantity="2", bought=False, position=1)
        db.session.add(supply)
        db.session.flush()
        note = Note(title="Nota", text="Texto")
        db.session.add(note)
        db.session.flush()
        note_photo = NotePhoto(note_id=note.id, filename="nota.jpg", position=1)
        db.session.add(note_photo)
        db.session.flush()
        db.session.commit()
        return {
            "brand": brand.id,
            "folder": folder.id,
            "garment": garment.id,
            "variant": variant.id,
            "set": conjunto.id,
            "photo": photo.id,
            "supply": supply.id,
            "note": note.id,
            "note_photo": note_photo.id,
        }


def protected_calls(ids):
    b = ids["brand"]
    f = ids["folder"]
    g = ids["garment"]
    v = ids["variant"]
    s = ids["set"]
    p = ids["photo"]
    sup = ids["supply"]
    n = ids["note"]
    np = ids["note_photo"]
    return [
        ("GET", "/api/brands", {}),
        ("POST", "/api/brands", {"json": {"name": "Intruso", "type": "propia"}}),
        ("PATCH", f"/api/brands/{b}", {"json": {"name": "Cambiada"}}),
        ("GET", f"/api/brands/{b}/deletion-preview", {}),
        ("DELETE", f"/api/brands/{b}?confirm=true", {}),
        ("GET", f"/api/brands/{b}/folders", {}),
        ("POST", "/api/folders", {"json": {"name": "Intrusa", "brand_id": b}}),
        ("PATCH", f"/api/folders/{f}", {"json": {"name": "Cambiada"}}),
        ("GET", f"/api/folders/{f}", {}),
        ("GET", f"/api/folders/{f}/deletion-preview", {}),
        ("DELETE", f"/api/folders/{f}?confirm=true", {}),
        ("POST", "/api/garments", {"json": {"name": "Intrusa", "folder_id": f}}),
        ("POST", "/api/sets", {"json": {"name": "Intruso", "folder_id": f}}),
        ("GET", f"/api/garments/{g}", {}),
        (
            "PUT",
            f"/api/garments/{g}/stock",
            {"json": {"talle": 90, "variant_id": v, "cantidad": 99}},
        ),
        ("PATCH", f"/api/garments/{g}", {"json": {"name": "Cambiada"}}),
        ("GET", f"/api/garments/{g}/deletion-preview", {}),
        ("DELETE", f"/api/garments/{g}?confirm=true", {}),
        ("POST", f"/api/garments/{g}/archive", {}),
        ("POST", f"/api/garments/{g}/unarchive", {}),
        ("GET", "/api/archived", {}),
        ("GET", "/api/search", {}),
        ("GET", f"/api/garments/{g}/sets", {}),
        ("POST", f"/api/sets/{s}/pieces", {"json": {"garment_id": g}}),
        ("DELETE", f"/api/sets/{s}/pieces/{g}", {}),
        ("POST", f"/api/garments/{g}/photos", {"data": {"file": (io.BytesIO(b"x"), "x.jpg")}}),
        ("PUT", f"/api/photos/{p}", {"data": {"file": (io.BytesIO(b"x"), "x.jpg")}}),
        ("DELETE", f"/api/photos/{p}?confirm=true", {}),
        ("POST", f"/api/garments/{g}/variants", {"data": {"name": "Nueva"}}),
        ("PATCH", f"/api/variants/{v}", {"data": {"name": "Cambiada"}}),
        ("GET", f"/api/variants/{v}/deletion-preview", {}),
        ("DELETE", f"/api/variants/{v}?confirm=true", {}),
        ("GET", "/api/supplies", {}),
        ("POST", "/api/supplies", {"json": {"name": "Intruso", "quantity": "1"}}),
        ("GET", "/api/supplies/clear-preview", {}),
        ("DELETE", "/api/supplies/bought?confirm=true", {}),
        ("PATCH", f"/api/supplies/{sup}", {"json": {"name": "Cambiado"}}),
        ("DELETE", f"/api/supplies/{sup}?confirm=true", {}),
        ("GET", "/api/notes", {}),
        ("GET", f"/api/notes/{n}", {}),
        ("PATCH", f"/api/notes/{n}", {"json": {"title": "Cambiada"}}),
        ("POST", "/api/notes", {"data": {"title": "Intrusa", "text": "x"}}),
        ("GET", f"/api/notes/{n}/deletion-preview", {}),
        ("DELETE", f"/api/notes/{n}?confirm=true", {}),
        ("POST", f"/api/notes/{n}/photos", {"data": {"file": (io.BytesIO(b"x"), "x.jpg")}}),
        ("DELETE", f"/api/notes/{n}/photos/{np}?confirm=true", {}),
        ("GET", "/api/auth/logout", {}),
        ("POST", "/api/auth/logout", {}),
        ("PATCH", "/api/auth/status", {}),
        ("POST", "/api/auth/status", {}),
        ("GET", "/api/no-existe", {}),
        ("GET", "/uploads/foto.jpg", {}),
        ("GET", "/uploads/no-existe.jpg", {}),
        ("POST", "/uploads/foto.jpg", {}),
        ("GET", "/ruta-privada", {}),
    ]


# --- Estado ----------------------------------------------------------------


@pytest.mark.parametrize("password", [None, "", "   ", "\t\n"])
def test_status_public_without_password_mode(app_factory, password):
    app = app_factory(password=password)
    client = make_client(app)
    response = client.get("/api/auth/status")
    assert response.status_code == 200
    assert response.get_json() == {
        "password_required": False,
        "authenticated": True,
    }
    assert not response.headers.getlist("Set-Cookie")
    assert session_rows(app) == []


def test_status_with_password_requires_session(app_factory):
    app = app_factory()
    client = make_client(app)
    response = client.get("/api/auth/status")
    assert response.status_code == 200
    assert response.get_json() == {
        "password_required": True,
        "authenticated": False,
    }
    assert session_rows(app) == []
    fake = client.get(
        "/api/auth/status",
        headers=auth_headers("token-que-no-existe"),
    )
    assert fake.status_code == 200
    assert fake.get_json() == {"password_required": True, "authenticated": False}
    assert session_rows(app) == []


def test_status_authenticated_with_valid_session_without_renewing(app_factory):
    clock = FakeClock()
    app = app_factory(clock=clock)
    token, _ = login_token(make_client(app))
    expires = to_epoch(session_rows(app)[0]["expires_at"])
    clock.advance(10 * DAY)
    response = make_client(app).get("/api/auth/status", headers=auth_headers(token))
    assert response.status_code == 200
    assert response.get_json() == {"password_required": True, "authenticated": True}
    assert not response.headers.getlist("Set-Cookie")
    rows = session_rows(app)
    assert len(rows) == 1
    assert to_epoch(rows[0]["expires_at"]) == pytest.approx(expires)


def test_status_with_expired_cookie_is_false_without_renewing(app_factory):
    clock = FakeClock()
    app = app_factory(clock=clock)
    token, _ = login_token(make_client(app))
    expires = to_epoch(session_rows(app)[0]["expires_at"])
    clock.advance(SESSION_DAYS)
    response = make_client(app).get("/api/auth/status", headers=auth_headers(token))
    assert response.status_code == 200
    assert response.get_json() == {"password_required": True, "authenticated": False}
    rows = session_rows(app)
    assert len(rows) == 1
    assert to_epoch(rows[0]["expires_at"]) == pytest.approx(expires)


# --- Login -----------------------------------------------------------------


@pytest.mark.parametrize("password", [None, "", "   "])
def test_login_without_password_mode_no_session_no_cookie_no_attempts(
    app_factory, password
):
    app = app_factory(password=password)
    client = make_client(app)
    for body in ({"password": "algo"}, {"password": ""}, {}):
        response = client.post("/api/auth/login", json=body)
        assert response.status_code == 200
        assert response.get_json() == {"authenticated": True}
        assert not response.headers.getlist("Set-Cookie")
    assert session_rows(app) == []
    assert app.extensions["auth_attempts"] == {}


def test_login_correct_creates_hashed_session_and_dev_cookie(app_factory):
    clock = FakeClock()
    app = app_factory(clock=clock)
    client = make_client(app)
    response = post_login(client)
    assert response.status_code == 200
    assert response.get_json() == {"authenticated": True}

    header = set_cookie_header(response)
    attrs = cookie_attributes(header)
    assert attrs.get("httponly") is True
    assert attrs.get("samesite", "").lower() == "lax"
    assert attrs.get("path") == "/"
    assert attrs.get("max-age") == str(SESSION_DAYS)
    assert "secure" not in attrs

    token = set_cookie_token(response)
    assert len(token) >= 32
    assert token not in response.get_data(as_text=True)
    rows = session_rows(app)
    assert len(rows) == 1
    row = rows[0]
    assert row["token_hash"] == hashlib.sha256(token.encode("utf-8")).hexdigest()
    assert row["token_hash"] != token
    assert len(row["token_hash"]) == 64
    assert to_epoch(row["created_at"]) == pytest.approx(NOW)
    assert to_epoch(row["expires_at"]) == pytest.approx(NOW + SESSION_DAYS)
    assert app.extensions["auth_attempts"] == {}


def test_cookie_is_secure_in_production_including_logout(app_factory):
    app = app_factory(production=True)
    response = post_login(make_client(app))
    assert response.status_code == 200
    attrs = cookie_attributes(set_cookie_header(response))
    assert attrs.get("secure") is True
    assert attrs.get("httponly") is True
    assert attrs.get("samesite", "").lower() == "lax"
    assert attrs.get("max-age") == str(SESSION_DAYS)

    token = set_cookie_token(response)
    logout = make_client(app).post(
        "/api/auth/logout", headers=auth_headers(token)
    )
    assert logout.status_code == 200
    logout_attrs = cookie_attributes(set_cookie_header(logout))
    assert logout_attrs.get("secure") is True
    assert logout_attrs.get("httponly") is True
    assert logout_attrs.get("samesite", "").lower() == "lax"


def test_login_wrong_and_empty_share_401_without_session(app_factory):
    app = app_factory()
    client = make_client(app)
    responses = [
        post_login(client, "otra"),
        post_login(client, ""),
        client.post("/api/auth/login", json={}),
        client.post("/api/auth/login"),
    ]
    for response in responses:
        assert response.status_code == 401
        assert response.get_json() == INVALID_PASSWORD_BODY
        assert not response.headers.getlist("Set-Cookie")
        body = response.get_data(as_text=True)
        assert "TALLER_PASSWORD" not in body
    assert session_rows(app) == []
    attempts = app.extensions["auth_attempts"]
    assert len(attempts) == 1
    assert list(attempts.values())[0]["failures"] == 1


@pytest.mark.parametrize(
    "candidate",
    [
        "x",
        "Taller Ñandú #4",
        "taller ñandú #3",
        "Taller Ñandu #3",
        "Taller Ñandú #3 ",
        " Taller Ñandú #3",
        "Taller  Ñandú #3",
    ],
)
def test_login_wrong_variants_rejected(app_factory, candidate):
    app = app_factory()
    response = post_login(make_client(app), candidate)
    assert response.status_code == 401
    assert response.get_json() == INVALID_PASSWORD_BODY
    assert session_rows(app) == []


def test_login_accepts_password_with_outer_spaces_only_exactly(app_factory):
    exact = "  clave ñ  "
    app = app_factory(password=exact)
    ok = post_login(make_client(app), exact)
    assert ok.status_code == 200
    assert ok.get_json() == {"authenticated": True}
    bad = post_login(make_client(app), "clave ñ")
    assert bad.status_code == 401
    assert bad.get_json() == INVALID_PASSWORD_BODY


def test_wrong_password_message_does_not_reveal_definition_or_length(app_factory):
    app = app_factory()
    short = post_login(make_client(app), "a")
    long = post_login(
        make_client(app), "una contraseña mucho más larga que la configurada"
    )
    assert short.status_code == long.status_code == 401
    assert short.get_json() == long.get_json() == INVALID_PASSWORD_BODY
    assert short.data == long.data


# --- Rate limit ------------------------------------------------------------


def test_rate_limit_wait_sequence_rejects_without_evaluating(app_factory):
    clock = FakeClock()
    app = app_factory(clock=clock)
    client = make_client(app)
    for _ in range(3):
        assert post_login(client, "mala").status_code == 401

    response = post_login(client, PASSWORD)
    assert response.status_code == 429
    assert response.get_json() == {
        "error": {"code": "LOGIN_WAIT", "message": "Esperá 5 segundos."},
        "seconds": 5,
    }
    assert session_rows(app) == []
    assert not response.headers.getlist("Set-Cookie")

    state = app.extensions["auth_attempts"]
    ip = next(iter(state))
    wait_until = state[ip]["wait_until"]

    clock.advance(2)
    response = post_login(client, PASSWORD)
    assert response.status_code == 429
    assert response.get_json()["seconds"] == 3
    assert response.get_json()["error"]["message"] == "Esperá 3 segundos."

    clock.advance(1)
    response = post_login(client, "")
    assert response.status_code == 429
    assert response.get_json()["seconds"] == 2
    assert state[ip]["wait_until"] == wait_until
    assert not session_rows(app)

    clock.advance(2)
    response = post_login(client, "mala")
    assert response.status_code == 401
    assert response.get_json() == INVALID_PASSWORD_BODY

    for wait_seconds in (10, 20, 40, 60, 60):
        response = post_login(client, PASSWORD)
        assert response.status_code == 429
        assert response.get_json() == {
            "error": {
                "code": "LOGIN_WAIT",
                "message": f"Esperá {wait_seconds} segundos.",
            },
            "seconds": wait_seconds,
        }
        clock.advance(wait_seconds)
        response = post_login(client, "mala")
        assert response.status_code == 401
        assert response.get_json() == INVALID_PASSWORD_BODY

    assert post_login(client, PASSWORD).status_code == 429
    assert post_login(client, PASSWORD).get_json()["seconds"] == 60


def test_login_with_empty_field_during_wait_returns_429(app_factory):
    clock = FakeClock()
    app = app_factory(clock=clock)
    client = make_client(app)
    for _ in range(3):
        assert post_login(client, "mala").status_code == 401

    empty = post_login(client, "")
    assert empty.status_code == 429
    assert empty.get_json() == {
        "error": {"code": "LOGIN_WAIT", "message": "Esperá 5 segundos."},
        "seconds": 5,
    }
    assert not empty.headers.getlist("Set-Cookie")
    assert session_rows(app) == []

    state = app.extensions["auth_attempts"]
    ip = next(iter(state))
    wait_until = state[ip]["wait_until"]

    clock.advance(2)
    malformed = client.post(
        "/api/auth/login",
        data="{no es json",
        content_type="application/json",
    )
    assert malformed.status_code == 429
    assert malformed.get_json()["seconds"] == 3
    assert state[ip]["wait_until"] == wait_until
    assert session_rows(app) == []


def test_success_resets_counter_and_wait(app_factory):
    clock = FakeClock()
    app = app_factory(clock=clock)
    client = make_client(app)
    for _ in range(3):
        assert post_login(client, "mala").status_code == 401
    clock.advance(5)
    ok = post_login(client, PASSWORD)
    assert ok.status_code == 200
    assert app.extensions["auth_attempts"] == {}

    for _ in range(2):
        assert post_login(client, "mala").status_code == 401
    ok = post_login(client, PASSWORD)
    assert ok.status_code == 200
    assert app.extensions["auth_attempts"] == {}

    for _ in range(3):
        assert post_login(client, "mala").status_code == 401
    response = post_login(client, PASSWORD)
    assert response.status_code == 429
    assert response.get_json()["seconds"] == 5


def test_rate_limit_is_per_ip(app_factory):
    app = app_factory()
    client = make_client(app)
    for _ in range(3):
        assert post_login(client, "mala", ip="10.0.0.1").status_code == 401
    assert post_login(client, PASSWORD, ip="10.0.0.1").status_code == 429

    ok = post_login(make_client(app), PASSWORD, ip="10.0.0.2")
    assert ok.status_code == 200
    assert post_login(client, PASSWORD, ip="10.0.0.1").status_code == 429


# --- IP real ---------------------------------------------------------------


def test_ip_default_uses_direct_and_ignores_unconfigured_header(app_factory):
    app = app_factory(ip_header=None)
    client = make_client(app)
    for index in range(3):
        response = post_login(
            client,
            "mala",
            ip="10.0.0.5",
            headers={"X-Forwarded-For": f"1.1.1.{index + 1}"},
        )
        assert response.status_code == 401
    response = post_login(
        client,
        PASSWORD,
        ip="10.0.0.5",
        headers={"X-Forwarded-For": "9.9.9.9"},
    )
    assert response.status_code == 429
    assert response.get_json()["seconds"] == 5
    ok = post_login(
        make_client(app), PASSWORD, ip="10.0.0.6", headers={"X-Forwarded-For": "1.1.1.1"}
    )
    assert ok.status_code == 200


def test_ip_configured_header_separates_and_uses_last(app_factory):
    app = app_factory(ip_header="X-Forwarded-For")
    client = make_client(app)
    for _ in range(3):
        response = post_login(
            client,
            "mala",
            ip="10.0.0.1",
            headers={"X-Forwarded-For": "1.2.3.4"},
        )
        assert response.status_code == 401
    response = post_login(
        client,
        PASSWORD,
        ip="10.0.0.9",
        headers={"X-Forwarded-For": "1.2.3.4"},
    )
    assert response.status_code == 429

    ok = post_login(
        make_client(app),
        PASSWORD,
        ip="10.0.0.1",
        headers={"X-Forwarded-For": "5.6.7.8"},
    )
    assert ok.status_code == 200

    client2 = make_client(app)
    for prefix in ("8.8.8.8, ", "7.7.7.7, ", "6.6.6.6, "):
        response = post_login(
            client2,
            "mala",
            ip="10.0.0.1",
            headers={"X-Forwarded-For": f"{prefix}9.10.11.12"},
        )
        assert response.status_code == 401
    response = post_login(
        client2,
        PASSWORD,
        ip="10.0.0.1",
        headers={"X-Forwarded-For": "6.6.6.6, 9.10.11.12"},
    )
    assert response.status_code == 429
    assert response.get_json()["seconds"] == 5

    ok = post_login(
        make_client(app),
        PASSWORD,
        ip="10.0.0.1",
        headers={"X-Forwarded-For": "6.6.6.6, 2.2.2.2"},
    )
    assert ok.status_code == 200


@pytest.mark.parametrize(
    "header_value",
    [None, "", "   ", "unknown", "not-an-ip", "1.2.3.4, basura", "1.2.3.4, "],
)
def test_ip_invalid_or_missing_header_falls_back_to_direct(app_factory, header_value):
    app = app_factory(ip_header="X-Forwarded-For")
    client = make_client(app)
    headers = {} if header_value is None else {"X-Forwarded-For": header_value}
    for _ in range(3):
        response = post_login(client, "mala", ip="10.0.0.7", headers=headers)
        assert response.status_code == 401
    response = post_login(client, PASSWORD, ip="10.0.0.7", headers=headers)
    assert response.status_code == 429
    assert response.get_json()["seconds"] == 5


def test_ip_is_not_stored_or_shown(app_factory):
    app = app_factory(ip_header="X-Forwarded-For")
    client = make_client(app)
    secret_ip = "203.0.113.77"
    for _ in range(3):
        response = post_login(
            client,
            "mala",
            ip="10.0.0.1",
            headers={"X-Forwarded-For": secret_ip},
        )
        assert secret_ip not in response.get_data(as_text=True)
    response = post_login(
        client,
        PASSWORD,
        ip="10.0.0.1",
        headers={"X-Forwarded-For": secret_ip},
    )
    assert response.status_code == 429
    assert secret_ip not in response.get_data(as_text=True)
    headers_text = "\n".join(f"{name}: {value}" for name, value in response.headers)
    assert secret_ip not in headers_text

    other_ip = "198.51.100.23"
    ok = post_login(make_client(app), PASSWORD, ip=other_ip)
    assert ok.status_code == 200
    assert other_ip not in ok.get_data(as_text=True)
    assert other_ip not in "\n".join(
        f"{name}: {value}" for name, value in ok.headers
    )

    db_path = Path(
        app.config["SQLALCHEMY_DATABASE_URI"].replace("sqlite:///", "")
    )
    raw = db_path.read_bytes()
    assert secret_ip.encode() not in raw
    assert other_ip.encode() not in raw


# --- Sesión: renovación, vencimiento y logout ------------------------------


def assert_renewal_cookie(response, token, *, secure=False):
    header = set_cookie_header(response)
    assert header.split(";", 1)[0] == f"taller_session={token}"
    assert set_cookie_token(response) == token
    attrs = cookie_attributes(header)
    assert attrs.get("max-age") == str(SESSION_DAYS)
    assert attrs.get("path") == "/"
    assert attrs.get("httponly") is True
    assert attrs.get("samesite", "").lower() == "lax"
    if secure:
        assert attrs.get("secure") is True
    else:
        assert "secure" not in attrs


def test_session_renews_on_api_upload_and_root(app_factory):
    clock = FakeClock()
    app = app_factory(clock=clock)
    token, _ = login_token(make_client(app))
    upload = Path(app.config["UPLOAD_FOLDER"])
    upload.mkdir(parents=True, exist_ok=True)
    (upload / "foto.jpg").write_bytes(b"contenido-foto")
    client = make_client(app)

    clock.advance(29 * DAY)
    response = client.get("/api/brands", headers=auth_headers(token))
    assert response.status_code == 200
    expires = to_epoch(session_rows(app)[0]["expires_at"])
    assert expires == pytest.approx(clock.now + SESSION_DAYS)
    assert_renewal_cookie(response, token)

    clock.advance(29 * DAY)
    response = client.get("/uploads/foto.jpg", headers=auth_headers(token))
    assert response.status_code == 200
    assert response.data == b"contenido-foto"
    expires = to_epoch(session_rows(app)[0]["expires_at"])
    assert expires == pytest.approx(clock.now + SESSION_DAYS)
    assert_renewal_cookie(response, token)

    clock.advance(29 * DAY)
    response = client.get("/", headers=auth_headers(token))
    assert response.status_code == 200
    expires = to_epoch(session_rows(app)[0]["expires_at"])
    assert expires == pytest.approx(clock.now + SESSION_DAYS)
    assert_renewal_cookie(response, token)


def test_renewal_cookie_is_secure_in_production(app_factory):
    clock = FakeClock()
    app = app_factory(clock=clock, production=True)
    token, _ = login_token(make_client(app))
    clock.advance(29 * DAY)
    response = make_client(app).get("/api/brands", headers=auth_headers(token))
    assert response.status_code == 200
    assert_renewal_cookie(response, token, secure=True)


def test_renewal_cookie_not_resent_on_status_static_login_logout(app_factory):
    clock = FakeClock()
    app = app_factory(clock=clock)
    client = make_client(app)
    token, _ = login_token(client)
    headers = auth_headers(token)
    clock.advance(10 * DAY)

    status = client.get("/api/auth/status", headers=headers)
    assert status.status_code == 200
    assert status.get_json() == {"password_required": True, "authenticated": True}
    assert not status.headers.getlist("Set-Cookie")

    for path in ("/css/styles.css", "/js/router.js", "/fonts/inter-var.woff2"):
        response = client.get(path, headers=headers)
        assert response.status_code == 200
        assert not response.headers.getlist("Set-Cookie")

    login = post_login(client, PASSWORD, headers=headers)
    assert login.status_code == 200
    login_headers = [
        value
        for value in login.headers.getlist("Set-Cookie")
        if value.startswith("taller_session=")
    ]
    assert len(login_headers) == 1
    new_token = set_cookie_token(login)
    assert new_token != token
    assert cookie_attributes(login_headers[0]).get("max-age") == str(SESSION_DAYS)

    logout = client.post("/api/auth/logout", headers=auth_headers(new_token))
    assert logout.status_code == 200
    logout_headers = [
        value
        for value in logout.headers.getlist("Set-Cookie")
        if value.startswith("taller_session=")
    ]
    assert len(logout_headers) == 1
    assert logout_headers[0].split(";", 1)[0] == "taller_session="
    assert cookie_attributes(logout_headers[0]).get("max-age") == "0"


def test_no_renewal_cookie_on_401_403_429(app_factory):
    clock = FakeClock()
    app = app_factory(clock=clock)
    token, _ = login_token(make_client(app))
    client = make_client(app)
    clock.advance(10 * DAY)

    unauthorized = client.get("/api/brands", headers=auth_headers("token-ajeno"))
    assert unauthorized.status_code == 401
    assert not unauthorized.headers.getlist("Set-Cookie")

    forbidden = client.post(
        "/api/brands",
        json={"name": "Ajena", "type": "propia"},
        headers={**auth_headers(token), "Origin": "http://otro.sitio"},
    )
    assert forbidden.status_code == 403
    assert not forbidden.headers.getlist("Set-Cookie")

    for _ in range(3):
        failed = post_login(client, "mala")
        assert failed.status_code == 401
        assert not failed.headers.getlist("Set-Cookie")
    throttled = post_login(client, PASSWORD)
    assert throttled.status_code == 429
    assert not throttled.headers.getlist("Set-Cookie")


def test_public_and_access_endpoints_do_not_renew(app_factory):
    clock = FakeClock()
    app = app_factory(clock=clock)
    token, _ = login_token(make_client(app))
    initial_exp = to_epoch(session_rows(app)[0]["expires_at"])
    client = make_client(app)
    clock.advance(10 * DAY)

    response = client.get("/api/auth/status", headers=auth_headers(token))
    assert response.status_code == 200
    assert response.get_json()["authenticated"] is True
    assert to_epoch(session_rows(app)[0]["expires_at"]) == pytest.approx(initial_exp)

    for path in ("/css/styles.css", "/js/router.js", "/fonts/inter-var.woff2"):
        response = client.get(path, headers=auth_headers(token))
        assert response.status_code == 200
        assert to_epoch(session_rows(app)[0]["expires_at"]) == pytest.approx(
            initial_exp
        )

    response = post_login(client, PASSWORD, headers=auth_headers(token))
    assert response.status_code == 200
    rows = session_rows(app)
    assert len(rows) == 2
    assert to_epoch(rows[0]["expires_at"]) == pytest.approx(initial_exp)
    assert to_epoch(rows[1]["expires_at"]) == pytest.approx(clock.now + SESSION_DAYS)

    new_token = set_cookie_token(response)
    clock.advance(1 * DAY)
    response = client.post("/api/auth/logout", headers=auth_headers(new_token))
    assert response.status_code == 200
    rows = session_rows(app)
    assert len(rows) == 1
    assert to_epoch(rows[0]["expires_at"]) == pytest.approx(initial_exp)


def test_session_expires_at_thirty_days_without_use(app_factory):
    clock = FakeClock()
    app = app_factory(clock=clock)
    token, _ = login_token(make_client(app))
    upload = Path(app.config["UPLOAD_FOLDER"])
    upload.mkdir(parents=True, exist_ok=True)
    (upload / "foto.jpg").write_bytes(b"SECRETO")
    client = make_client(app)

    clock.advance(SESSION_DAYS)
    response = client.get("/api/brands", headers=auth_headers(token))
    assert response.status_code == 401
    assert response.get_json() == UNAUTHORIZED_BODY
    assert session_rows(app) == []

    token2, _ = login_token(make_client(app))
    clock.advance(SESSION_DAYS)
    response = client.get("/uploads/foto.jpg", headers=auth_headers(token2))
    assert response.status_code == 401
    assert response.get_json() == UNAUTHORIZED_BODY
    assert b"SECRETO" not in response.data


def test_logout_deletes_row_and_cookie_other_device_survives(app_factory):
    app = app_factory()
    token1, _ = login_token(make_client(app))
    token2, _ = login_token(make_client(app))
    assert len(session_rows(app)) == 2

    response = make_client(app).post("/api/auth/logout", headers=auth_headers(token1))
    assert response.status_code == 200
    assert response.get_json() == {"logged_out": True}
    header = set_cookie_header(response)
    attrs = cookie_attributes(header)
    assert attrs.get("max-age") == "0"
    assert attrs.get("path") == "/"
    assert attrs.get("httponly") is True
    assert attrs.get("samesite", "").lower() == "lax"
    assert header.split(";", 1)[0].split("=", 1)[1] == ""

    rows = session_rows(app)
    assert len(rows) == 1
    assert rows[0]["token_hash"] == hashlib.sha256(token2.encode("utf-8")).hexdigest()

    copied = make_client(app).get("/api/brands", headers=auth_headers(token1))
    assert copied.status_code == 401
    assert copied.get_json() == UNAUTHORIZED_BODY

    other = make_client(app).get("/api/brands", headers=auth_headers(token2))
    assert other.status_code == 200


def test_logout_without_session_401(app_factory):
    app = app_factory()
    response = make_client(app).post("/api/auth/logout")
    assert response.status_code == 401
    assert response.get_json() == UNAUTHORIZED_BODY


def test_logout_without_password_mode_returns_ok_without_cookie(app_factory):
    app = app_factory(password=None)
    response = make_client(app).post("/api/auth/logout")
    assert response.status_code == 200
    assert response.get_json() == {"logged_out": True}
    assert not response.headers.getlist("Set-Cookie")
    assert session_rows(app) == []


# --- Protección total ------------------------------------------------------


def test_all_private_routes_require_session_and_do_not_change_data(app_factory):
    app = app_factory(password=PASSWORD)
    ids = seed_sample(app)
    client = make_client(app)
    before_db = db_snapshot(app)
    before_uploads = upload_snapshot(app)

    failures = []
    for method, path, kwargs in protected_calls(ids):
        response = client.open(path, method=method, **kwargs)
        if (
            response.status_code != 401
            or response.get_json(silent=True) != UNAUTHORIZED_BODY
        ):
            failures.append(
                (method, path, response.status_code, response.get_json(silent=True))
            )
    assert failures == []
    assert db_snapshot(app) == before_db
    assert upload_snapshot(app) == before_uploads


def test_uploads_without_session_401_same_for_existing_and_missing(app_factory):
    app = app_factory(password=PASSWORD)
    seed_sample(app)
    client = make_client(app)
    existing = client.get("/uploads/foto.jpg")
    missing = client.get("/uploads/no-existe.jpg")
    for response in (existing, missing):
        assert response.status_code == 401
        assert response.get_json() == UNAUTHORIZED_BODY
        assert b"FOTO-PRIVADA" not in response.data
        assert "image" not in response.headers.get("Content-Type", "")
        assert response.headers.get("Content-Type") == "application/json"
    assert existing.data == missing.data
    assert (Path(app.config["UPLOAD_FOLDER"]) / "foto.jpg").read_bytes() == b"FOTO-PRIVADA"


def test_public_static_files_work_without_session(app_factory):
    app = app_factory(password=PASSWORD)
    client = make_client(app)
    assert client.get("/").status_code == 200
    assert client.get("/", headers=auth_headers("falsa")).status_code == 200
    assert client.get("/api/auth/status").status_code == 200

    extensions = {
        ".html",
        ".css",
        ".js",
        ".woff",
        ".woff2",
        ".ttf",
        ".webmanifest",
        ".json",
        ".png",
        ".svg",
        ".ico",
    }
    files = [
        path
        for path in FRONTEND_DIR.rglob("*")
        if path.is_file() and path.suffix.lower() in extensions
    ]
    assert files
    for path in files:
        url = "/" + path.relative_to(FRONTEND_DIR).as_posix()
        response = client.get(url)
        assert response.status_code == 200, url

    assert client.get("/api/brands").status_code == 401
    assert client.get("/api/notes").status_code == 401
    assert client.get("/api/auth/logout").status_code == 401
    assert client.post("/api/auth/logout").status_code == 401
    assert client.get("/uploads/foto.jpg").status_code == 401
    assert client.get("/otra-ruta").status_code == 401


def test_with_valid_session_private_api_and_uploads_work(app_factory):
    app = app_factory(password=PASSWORD)
    ids = seed_sample(app)
    token, _ = login_token(make_client(app))
    headers = auth_headers(token)
    client = make_client(app)

    response = client.get("/api/brands", headers=headers)
    assert response.status_code == 200
    assert response.get_json()["brands"][0]["name"] == "Marca"

    response = client.post(
        "/api/brands",
        json={"name": "Nueva", "type": "terceros"},
        headers=headers,
    )
    assert response.status_code == 201

    response = client.get("/api/search", headers=headers)
    assert response.status_code == 200

    response = client.get(f"/api/notes/{ids['note']}", headers=headers)
    assert response.status_code == 200

    response = client.get("/uploads/foto.jpg", headers=headers)
    assert response.status_code == 200
    assert response.data == b"FOTO-PRIVADA"

    response = client.patch(
        f"/api/brands/{ids['brand']}",
        json={"name": "Renombrada"},
        headers=headers,
    )
    assert response.status_code == 200

    response = client.post("/api/auth/logout", headers=headers)
    assert response.status_code == 200


# --- Origen ----------------------------------------------------------------


def test_login_with_foreign_origin_403_without_attempt(app_factory):
    app = app_factory()
    client = make_client(app)
    for origin in ("http://evil.example", "https://evil.example", "null"):
        response = post_login(
            client, PASSWORD, headers={"Origin": origin}
        )
        assert response.status_code == 403
        assert response.get_json() == FORBIDDEN_ORIGIN_BODY
        assert not response.headers.getlist("Set-Cookie")
    assert session_rows(app) == []
    assert app.extensions["auth_attempts"] == {}


def test_foreign_origin_blocks_unsafe_requests_with_session(app_factory):
    app = app_factory()
    ids = seed_sample(app)
    token, _ = login_token(make_client(app))
    headers = {
        "Cookie": f"taller_session={token}",
        "Origin": "http://otro.sitio",
    }
    client = make_client(app)
    before = db_snapshot(app)

    calls = [
        ("POST", "/api/brands", {"name": "Intrusa", "type": "propia"}),
        ("PATCH", f"/api/brands/{ids['brand']}", {"name": "Cambiada"}),
        ("DELETE", f"/api/brands/{ids['brand']}?confirm=true", None),
    ]
    for method, path, payload in calls:
        kwargs = {"headers": headers}
        if payload is not None:
            kwargs["json"] = payload
        response = client.open(path, method=method, **kwargs)
        assert response.status_code == 403, (method, path)
        assert response.get_json() == FORBIDDEN_ORIGIN_BODY

    response = client.post(
        "/api/supplies",
        json={"name": "x", "quantity": "1"},
        headers={
            "Cookie": f"taller_session={token}",
            "Origin": "null",
        },
    )
    assert response.status_code == 403
    assert db_snapshot(app) == before


def test_same_origin_allowed_and_other_host_or_port_rejected(app_factory):
    app = app_factory()
    ids = seed_sample(app)
    token, _ = login_token(make_client(app))
    cookie = {"Cookie": f"taller_session={token}"}
    api = make_client(app)

    login_response = make_client(app).post(
        "/api/auth/login",
        json={"password": PASSWORD},
        headers={"Origin": "http://localhost:5000"},
        base_url="http://localhost:5000",
    )
    assert login_response.status_code == 200

    response = api.patch(
        f"/api/brands/{ids['brand']}",
        json={"name": "Renombrada"},
        headers={**cookie, "Origin": "http://localhost:5000"},
        base_url="http://localhost:5000",
    )
    assert response.status_code == 200
    assert response.get_json()["brand"]["name"] == "Renombrada"

    response = api.patch(
        f"/api/brands/{ids['brand']}",
        json={"name": "Otra"},
        headers={**cookie, "Origin": "http://localhost:5001"},
        base_url="http://localhost:5000",
    )
    assert response.status_code == 403
    assert response.get_json() == FORBIDDEN_ORIGIN_BODY

    response = api.post(
        "/api/supplies",
        json={"name": "x", "quantity": "1"},
        headers={**cookie, "Origin": "http://127.0.0.1:5000"},
        base_url="http://localhost:5000",
    )
    assert response.status_code == 403

    response = api.get(
        "/api/brands", headers=cookie, base_url="http://localhost:5000"
    )
    names = [brand["name"] for brand in response.get_json()["brands"]]
    assert "Renombrada" in names
    assert "Otra" not in names


def test_safe_get_with_foreign_origin_is_not_blocked(app_factory):
    app = app_factory()
    token, _ = login_token(make_client(app))
    response = make_client(app).get(
        "/api/brands",
        headers={**auth_headers(token), "Origin": "http://otro.sitio"},
    )
    assert response.status_code == 200


# --- Caché -----------------------------------------------------------------


def test_cache_control_no_store_without_password_mode(app_factory):
    app = app_factory(password=None)
    seed_sample(app)
    client = make_client(app)
    responses = [
        client.get("/api/brands"),
        client.get("/api/auth/status"),
        client.post("/api/auth/login", json={"password": "x"}),
        client.get("/uploads/foto.jpg"),
        client.get("/uploads/no-existe.jpg"),
        client.get("/api/no-existe"),
    ]
    for response in responses:
        assert response.headers.get("Cache-Control") == "no-store", response.request.path


def test_cache_control_no_store_with_password_mode(app_factory):
    clock = FakeClock()
    app = app_factory(clock=clock)
    seed_sample(app)
    client = make_client(app)

    response = client.get("/api/auth/status")
    assert response.headers.get("Cache-Control") == "no-store"

    response = post_login(client, "mala")
    assert response.status_code == 401
    assert response.headers.get("Cache-Control") == "no-store"

    response = post_login(client, PASSWORD, headers={"Origin": "http://evil.test"})
    assert response.status_code == 403
    assert response.headers.get("Cache-Control") == "no-store"

    token, login_response = login_token(make_client(app))
    assert login_response.headers.get("Cache-Control") == "no-store"

    anon = make_client(app)
    for path in ("/api/brands", "/uploads/foto.jpg"):
        response = anon.get(path)
        assert response.status_code == 401
        assert response.headers.get("Cache-Control") == "no-store"

    authc = make_client(app)
    headers = auth_headers(token)
    for path in ("/api/brands", "/uploads/foto.jpg"):
        response = authc.get(path, headers=headers)
        assert response.status_code == 200
        assert response.headers.get("Cache-Control") == "no-store"

    response = anon.post("/api/auth/logout")
    assert response.status_code == 401
    assert response.headers.get("Cache-Control") == "no-store"

    for _ in range(3):
        post_login(anon, "mala")
    response = post_login(anon, PASSWORD)
    assert response.status_code == 429
    assert response.headers.get("Cache-Control") == "no-store"

    response = authc.post("/api/auth/logout", headers=headers)
    assert response.status_code == 200
    assert response.headers.get("Cache-Control") == "no-store"


# --- No filtrado -----------------------------------------------------------


def test_password_and_token_never_leak(app_factory, caplog):
    clock = FakeClock()
    app = app_factory(clock=clock)
    client = make_client(app)

    with caplog.at_level(logging.DEBUG):
        bad = post_login(client, "otra-cosa")
        token, ok = login_token(client)

        rows = session_rows(app)
        assert len(rows) == 1
        assert rows[0]["token_hash"] == hashlib.sha256(
            token.encode("utf-8")
        ).hexdigest()
        assert token != rows[0]["token_hash"]
        with app.app_context():
            stored = AuthSession.query.all()
            assert len(stored) == 1
            assert stored[0].token_hash == hashlib.sha256(
                token.encode("utf-8")
            ).hexdigest()
            state = db.session.get(AuthState, 1)
            assert state is not None
            assert PASSWORD not in state.password_fingerprint
            assert state.password_fingerprint.startswith("pbkdf2_sha256$")

        status = client.get("/api/auth/status", headers=auth_headers(token))
        brands = client.get("/api/brands", headers=auth_headers(token))
        db_path = Path(
            app.config["SQLALCHEMY_DATABASE_URI"].replace("sqlite:///", "")
        )
        raw = db_path.read_bytes()
        assert PASSWORD.encode("utf-8") not in raw
        assert token.encode("utf-8") not in raw
        logout = client.post("/api/auth/logout", headers=auth_headers(token))

    responses = [bad, ok, status, brands, logout]
    for response in responses:
        body = response.get_data(as_text=True)
        assert PASSWORD not in body
        assert token not in body
        request = getattr(response, "request", None)
        url = getattr(request, "url", "") if request is not None else ""
        assert PASSWORD not in url
        assert token not in url
        for name, value in response.headers:
            if name.lower() == "set-cookie":
                continue
            assert PASSWORD not in value
            assert token not in value

    assert PASSWORD not in caplog.text
    assert token not in caplog.text
    assert "TALLER_PASSWORD" not in bad.get_data(as_text=True)
