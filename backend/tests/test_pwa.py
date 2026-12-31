"""Contrato de la PWA instalable (spec 006, T0 y T1): manifest, íconos, HTML, service worker, registro y rutas públicas.

Tests sin navegador, en el estilo de `test_frontend_auth.py`.
"""

import json
import re
from datetime import timezone
from pathlib import Path

import pytest
from PIL import Image

from backend.app import create_app
from backend.db import db
from backend.models import AuthSession

ROOT = Path(__file__).resolve().parents[2]
FRONTEND = ROOT / "frontend"
MANIFEST = FRONTEND / "manifest.webmanifest"
INDEX = FRONTEND / "index.html"
ICON_192 = FRONTEND / "icons" / "icon-192.png"
ICON_512 = FRONTEND / "icons" / "icon-512.png"
SW = FRONTEND / "sw.js"
PWA_JS = FRONTEND / "js" / "pwa.js"
ROUTER = FRONTEND / "js" / "router.js"

BACKGROUND = (154, 59, 90)  # #9A3B5A
WHITE = (255, 255, 255)
MAX_ICON_BYTES = 20 * 1024
PASSWORD = "Taller Ñandú #3"
UNAUTHORIZED_BODY = {"error": {"code": "UNAUTHORIZED", "message": "No autorizado"}}
FORBIDDEN_TOKENS = ("Instalar", "beforeinstallprompt", "Notification", "PushManager")
NOW = 1_700_000_000
DAY = 24 * 60 * 60
SESSION_DAYS = 30 * DAY
SW_FORBIDDEN = (
    "caches",
    "CacheStorage",
    "cache.put",
    "caches.open",
    "caches.match",
    "respondWith",
    "importScripts",
    "/api/",
    "/uploads/",
    "indexedDB",
    "localStorage",
    "sessionStorage",
)


class FakeClock:
    def __init__(self, start=NOW):
        self.now = start

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def make_app(tmp_path, password=PASSWORD, clock=None):
    config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / 'test.db').as_posix()}",
        "UPLOAD_FOLDER": str(tmp_path / "uploads"),
        "AUTH_PASSWORD": password,
        "AUTH_PRODUCTION": False,
        "AUTH_IP_HEADER": None,
    }
    if clock is not None:
        config["AUTH_CLOCK"] = clock
    return create_app(config)


def dispose(application):
    with application.app_context():
        db.session.remove()
        db.engine.dispose()


def login(client, password=PASSWORD):
    response = client.post("/api/auth/login", json={"password": password})
    assert response.status_code == 200, response.get_data(as_text=True)


def content_type(response):
    return response.headers.get("Content-Type", "").split(";")[0].strip().lower()


def to_epoch(value):
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.timestamp()


def session_rows(application):
    with application.app_context():
        return [
            (row.id, row.token_hash, to_epoch(row.expires_at))
            for row in AuthSession.query.order_by(AuthSession.id).all()
        ]


# --- Manifest -------------------------------------------------------------


def test_manifest_has_exact_fields_from_rf_1_and_rf_2():
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))

    assert set(data) == {
        "id",
        "name",
        "short_name",
        "lang",
        "start_url",
        "scope",
        "display",
        "theme_color",
        "background_color",
        "icons",
    }
    assert data["id"] == "/"
    assert data["name"] == "Taller"
    assert data["short_name"] == "Taller"
    assert data["lang"] == "es" or str(data["lang"]).startswith("es-")
    assert data["start_url"] == "/"
    assert data["scope"] == "/"
    assert data["display"] == "standalone"
    assert data["theme_color"] == "#9A3B5A"
    assert data["background_color"] == "#FBF7F2"

    icons = data["icons"]
    assert isinstance(icons, list) and len(icons) == 2
    by_size = {icon["sizes"]: icon for icon in icons}
    assert set(by_size) == {"192x192", "512x512"}
    for size, icon in by_size.items():
        assert set(icon) == {"src", "sizes", "type", "purpose"}
        assert icon["type"] == "image/png"
        assert icon["purpose"] == "any"
        assert icon["src"].startswith("/icons/")
        assert (FRONTEND / icon["src"].lstrip("/")).is_file(), size


# --- Íconos ---------------------------------------------------------------


def _assert_icon(path, size):
    assert path.is_file(), path
    assert path.stat().st_size <= MAX_ICON_BYTES, f"{path.name} supera 20 KB"

    with Image.open(path) as image:
        assert image.format == "PNG", path
        assert image.size == (size, size), path
        rgb = image.convert("RGB")

    width, height = rgb.size
    for corner in (
        (0, 0),
        (width - 1, 0),
        (0, height - 1),
        (width - 1, height - 1),
    ):
        assert rgb.getpixel(corner) == BACKGROUND, (path.name, corner)

    center = rgb.crop((width // 4, height // 4, 3 * width // 4, 3 * height // 4))
    pixels = center.tobytes()
    white = bytes(WHITE)
    assert any(
        pixels[index:index + 3] == white
        for index in range(0, len(pixels), 3)
    ), f"{path.name} debe tener píxeles blancos de la «T» en la zona central"


def test_icons_are_valid_png_with_background_and_white_t():
    _assert_icon(ICON_192, 192)
    _assert_icon(ICON_512, 512)


# --- HTML y contrato RF-14 ------------------------------------------------


def test_index_links_manifest_and_declares_theme_color():
    html = INDEX.read_text(encoding="utf-8")
    assert '<link rel="manifest" href="/manifest.webmanifest">' in html
    assert '<meta name="theme-color" content="#9A3B5A">' in html


def test_no_install_button_push_or_offline_prompt_in_html_and_new_files():
    html = INDEX.read_text(encoding="utf-8")
    manifest_text = MANIFEST.read_text(encoding="utf-8")
    for token in FORBIDDEN_TOKENS:
        assert token not in html, f"index.html no debe contener {token}"
        assert token not in manifest_text, f"manifest no debe contener {token}"


# --- Rutas públicas y protección -----------------------------------------


def test_manifest_and_icons_are_public_without_session_and_api_stays_closed(tmp_path):
    application = make_app(tmp_path)
    try:
        uploads = Path(application.config["UPLOAD_FOLDER"])
        uploads.mkdir(parents=True, exist_ok=True)
        (uploads / "foto.jpg").write_bytes(b"JPEG-SECRETO")

        client = application.test_client()

        manifest_response = client.get("/manifest.webmanifest")
        assert manifest_response.status_code == 200
        assert content_type(manifest_response) == "application/manifest+json"
        assert json.loads(manifest_response.get_data(as_text=True))["name"] == "Taller"

        for path in ("/icons/icon-192.png", "/icons/icon-512.png"):
            response = client.get(path)
            assert response.status_code == 200, path
            assert content_type(response) == "image/png", path
            assert response.data.startswith(b"\x89PNG\r\n\x1a\n"), path

        assert client.get("/").status_code == 200

        for method, path in (
            ("get", "/api/brands"),
            ("get", "/api/search"),
            ("get", "/api/notes"),
            ("post", "/api/auth/logout"),
            ("get", "/uploads/foto.jpg"),
        ):
            response = getattr(client, method)(path)
            assert response.status_code == 401, path
            assert response.get_json() == UNAUTHORIZED_BODY, path
            assert b"JPEG-SECRETO" not in response.data, path

        login(client)
        for path in (
            "/manifest.webmanifest",
            "/icons/icon-192.png",
            "/icons/icon-512.png",
        ):
            assert client.get(path).status_code == 200, path
    finally:
        dispose(application)


# --- Service worker y registro (T1) --------------------------------------


def test_service_worker_is_minimal_and_uses_no_cache():
    source = SW.read_text(encoding="utf-8")

    assert re.search(r'addEventListener\(\s*["\']install["\']', source)
    assert re.search(r'addEventListener\(\s*["\']activate["\']', source)
    assert re.search(r'addEventListener\(\s*["\']fetch["\']', source)
    assert "skipWaiting" in source
    assert "clients.claim" in source

    for forbidden in SW_FORBIDDEN:
        assert forbidden not in source, f"sw.js no debe contener {forbidden}"


def test_pwa_registration_is_safe_and_router_calls_it():
    source = PWA_JS.read_text(encoding="utf-8")

    assert re.search(r"export\s+function\s+registerServiceWorker\b", source)
    assert re.search(r'["\']serviceWorker["\']\s+in\s+navigator', source)
    assert "navigator.serviceWorker.register" in source
    assert re.search(
        r'register\(\s*["\']/sw\.js["\']\s*,\s*\{\s*scope:\s*["\']/["\']\s*\}\s*\)',
        source,
    )
    assert "try" in source and "catch" in source
    assert "console" not in source
    assert "alert(" not in source
    for forbidden in (
        "localStorage",
        "sessionStorage",
        "indexedDB",
        "beforeinstallprompt",
        "Notification",
        "PushManager",
    ):
        assert forbidden not in source, f"pwa.js no debe contener {forbidden}"

    router = ROUTER.read_text(encoding="utf-8")
    assert re.search(
        r'import\s*\{[^}]*\bregisterServiceWorker\b[^}]*\}\s*from\s*["\']\./pwa\.js["\']',
        router,
    )
    assert "await registerServiceWorker" not in router
    start_body = router.split("async function start()", 1)[1].split(
        "\nwindow.addEventListener", 1
    )[0]
    assert "registerServiceWorker();" in start_body
    assert start_body.index("registerServiceWorker();") < start_body.index(
        "loadAuthStatus()"
    )

    html = INDEX.read_text(encoding="utf-8")
    assert html.count("<script") == 1
    assert '<script type="module" src="/js/router.js"></script>' in html


def test_new_pwa_files_avoid_install_push_and_store_tokens():
    for path in (SW, PWA_JS):
        source = path.read_text(encoding="utf-8")
        for token in FORBIDDEN_TOKENS:
            assert token not in source, f"{path.name} no debe contener {token}"
        assert "precache" not in source, f"{path.name} no debe precachear"


def test_service_worker_is_public_no_cache_and_closed_routes_stay_401(tmp_path):
    application = make_app(tmp_path)
    try:
        uploads = Path(application.config["UPLOAD_FOLDER"])
        uploads.mkdir(parents=True, exist_ok=True)
        (uploads / "foto.jpg").write_bytes(b"JPEG-SECRETO")
        client = application.test_client()

        response = client.get("/sw.js")
        assert response.status_code == 200
        assert "javascript" in content_type(response)
        assert "no-cache" in response.headers.get("Cache-Control", "").lower()
        assert response.get_data(as_text=True) == SW.read_text(encoding="utf-8")
        assert not response.headers.getlist("Set-Cookie")
        assert session_rows(application) == []

        for path in ("/manifest.webmanifest", "/icons/icon-192.png", "/icons/icon-512.png"):
            assert client.get(path).status_code == 200, path

        for method, path in (
            ("get", "/api/brands"),
            ("get", "/api/notes"),
            ("post", "/api/auth/logout"),
            ("get", "/uploads/foto.jpg"),
        ):
            denied = getattr(client, method)(path)
            assert denied.status_code == 401, path
            assert denied.get_json() == UNAUTHORIZED_BODY, path
            assert b"JPEG-SECRETO" not in denied.data, path

        login(client)
        response = client.get("/sw.js")
        assert response.status_code == 200
        assert "javascript" in content_type(response)
        assert "no-cache" in response.headers.get("Cache-Control", "").lower()
        assert not response.headers.getlist("Set-Cookie")
        for path in ("/manifest.webmanifest", "/icons/icon-192.png", "/icons/icon-512.png"):
            assert client.get(path).status_code == 200, path
    finally:
        dispose(application)


def test_public_pwa_files_and_sw_do_not_renew_and_closed_routes_stay_401(tmp_path):
    clock = FakeClock()
    application = make_app(tmp_path, clock=clock)
    try:
        uploads = Path(application.config["UPLOAD_FOLDER"])
        uploads.mkdir(parents=True, exist_ok=True)
        (uploads / "foto.jpg").write_bytes(b"JPEG-SECRETO")
        client = application.test_client()
        login(client)
        rows = session_rows(application)
        assert len(rows) == 1
        initial_exp = rows[0][2]
        clock.advance(10 * DAY)

        for path in (
            "/sw.js",
            "/manifest.webmanifest",
            "/icons/icon-192.png",
            "/icons/icon-512.png",
            "/api/auth/status",
        ):
            response = client.get(path)
            assert response.status_code == 200, path
            assert not response.headers.getlist("Set-Cookie"), path
            assert session_rows(application) == rows, path
            assert session_rows(application)[0][2] == initial_exp, path

        response = client.get("/")
        assert response.status_code == 200
        assert response.headers.getlist("Set-Cookie")
        assert session_rows(application)[0][2] == pytest.approx(
            clock.now + SESSION_DAYS
        )

        clock.advance(10 * DAY)
        response = client.get("/api/brands")
        assert response.status_code == 200
        assert response.headers.getlist("Set-Cookie")
        assert session_rows(application)[0][2] == pytest.approx(
            clock.now + SESSION_DAYS
        )

        anonymous = application.test_client()
        for path in ("/api/brands", "/uploads/foto.jpg"):
            denied = anonymous.get(path)
            assert denied.status_code == 401, path
            assert denied.get_json() == UNAUTHORIZED_BODY, path
            assert b"JPEG-SECRETO" not in denied.data, path

        clock.advance(SESSION_DAYS)
        expired_rows = session_rows(application)
        response = client.get("/sw.js")
        assert response.status_code == 200
        assert not response.headers.getlist("Set-Cookie")
        assert session_rows(application) == expired_rows

        denied = client.get("/api/brands")
        assert denied.status_code == 401
        assert denied.get_json() == UNAUTHORIZED_BODY
        assert len(session_rows(application)) == 0
    finally:
        dispose(application)
