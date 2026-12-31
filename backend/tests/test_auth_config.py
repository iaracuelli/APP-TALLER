"""Tests de configuración de acceso y arranque seguro (RF-1, 2, 3, 16, 29; RNF-4, 7, 8)."""

import logging
import sqlite3
import time

import pytest

from backend.app import create_app
from backend.db import db

PASSWORD = "Taller Ñandú #3"
PRODUCTION_TRUTHY = [
    "1",
    "true",
    "TRUE",
    "si",
    "sí",
    "Si",
    "produccion",
    "production",
    " yes ",
]
PRODUCTION_FALSY = [None, "", "   ", "\t\n", "0", "false", "FALSE", "no", "otro"]
BLANK_PASSWORDS = [None, "", "   ", "\t\n", " \t\r\n "]


def app_config(tmp_path, **extra):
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


def set_production(monkeypatch, value):
    if value is None:
        monkeypatch.delenv("TALLER_PRODUCTION", raising=False)
    else:
        monkeypatch.setenv("TALLER_PRODUCTION", value)


def set_password(monkeypatch, value):
    if value is None:
        monkeypatch.delenv("TALLER_PASSWORD", raising=False)
    else:
        monkeypatch.setenv("TALLER_PASSWORD", value)


# --- Modo producción sin contraseña: no arranca ---------------------------


@pytest.mark.parametrize("production", PRODUCTION_TRUTHY)
@pytest.mark.parametrize("password", BLANK_PASSWORDS)
def test_production_without_password_refuses_to_start(
    tmp_path, monkeypatch, caplog, production, password
):
    set_production(monkeypatch, production)
    set_password(monkeypatch, password)
    config = app_config(tmp_path)

    with caplog.at_level(logging.DEBUG):
        with pytest.raises(RuntimeError) as excinfo:
            create_app(config)

    message = str(excinfo.value)
    assert "TALLER_PASSWORD" in message
    assert "producción" in message
    assert "obligatoria" in message
    assert "vacía" in message
    if password:
        assert password not in message
        assert password not in caplog.text
    # No se abre la base ni se crea la carpeta de subidas.
    assert not (tmp_path / "test.db").exists()
    assert not (tmp_path / "uploads").exists()


def test_production_without_password_leaves_existing_database_untouched(
    tmp_path, monkeypatch
):
    set_production(monkeypatch, "1")
    set_password(monkeypatch, None)
    db_path = tmp_path / "existing.db"
    connection = sqlite3.connect(db_path)
    connection.execute("CREATE TABLE sentinel (id INTEGER PRIMARY KEY, value TEXT)")
    connection.execute("INSERT INTO sentinel (value) VALUES ('dato existente')")
    connection.commit()
    connection.close()
    before = db_path.read_bytes()

    config = app_config(
        tmp_path,
        SQLALCHEMY_DATABASE_URI=f"sqlite:///{db_path.as_posix()}",
    )
    with pytest.raises(RuntimeError):
        create_app(config)

    assert db_path.read_bytes() == before
    connection = sqlite3.connect(db_path)
    try:
        assert connection.execute("SELECT value FROM sentinel").fetchall() == [
            ("dato existente",)
        ]
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        assert "auth_session" not in tables
        assert "auth_state" not in tables
    finally:
        connection.close()


# --- Modo desarrollo/tests sin contraseña ---------------------------------


@pytest.mark.parametrize("production", PRODUCTION_FALSY)
@pytest.mark.parametrize("password", BLANK_PASSWORDS)
def test_without_production_blank_password_starts_in_no_password_mode(
    tmp_path, monkeypatch, production, password
):
    set_production(monkeypatch, production)
    set_password(monkeypatch, password)

    application = create_app(app_config(tmp_path))
    try:
        assert application.config["AUTH_PASSWORD"] == password
        assert application.config["AUTH_PRODUCTION"] is False
    finally:
        dispose(application)


# --- Contraseña y producción válidas --------------------------------------


def test_password_without_production_enables_password_mode(tmp_path, monkeypatch):
    set_production(monkeypatch, None)
    set_password(monkeypatch, PASSWORD)

    application = create_app(app_config(tmp_path))
    try:
        assert application.config["AUTH_PASSWORD"] == PASSWORD
        assert application.config["AUTH_PRODUCTION"] is False
    finally:
        dispose(application)


@pytest.mark.parametrize("production", PRODUCTION_TRUTHY)
def test_production_with_password_starts_with_production_active(
    tmp_path, monkeypatch, production
):
    set_production(monkeypatch, production)
    set_password(monkeypatch, PASSWORD)

    application = create_app(app_config(tmp_path))
    try:
        assert application.config["AUTH_PASSWORD"] == PASSWORD
        assert application.config["AUTH_PRODUCTION"] is True
    finally:
        dispose(application)


# --- Contraseña tal cual, sin recortar ------------------------------------


@pytest.mark.parametrize("password", ["  clave  ", " x ", "\tTaller\n", PASSWORD])
def test_password_is_kept_exactly_without_trimming(tmp_path, monkeypatch, password):
    set_production(monkeypatch, None)
    set_password(monkeypatch, password)

    application = create_app(app_config(tmp_path))
    try:
        assert application.config["AUTH_PASSWORD"] == password
    finally:
        dispose(application)


# --- Encabezado de IP configurable ----------------------------------------


@pytest.mark.parametrize("header", [None, "", "   ", "\t\n"])
def test_ip_header_missing_or_blank_means_no_header(tmp_path, monkeypatch, header):
    set_production(monkeypatch, None)
    set_password(monkeypatch, None)
    if header is None:
        monkeypatch.delenv("TALLER_IP_HEADER", raising=False)
    else:
        monkeypatch.setenv("TALLER_IP_HEADER", header)

    application = create_app(app_config(tmp_path))
    try:
        assert application.config["AUTH_IP_HEADER"] is None
    finally:
        dispose(application)


def test_ip_header_is_trimmed_and_read_at_startup(tmp_path, monkeypatch):
    set_production(monkeypatch, None)
    set_password(monkeypatch, None)
    monkeypatch.setenv("TALLER_IP_HEADER", " X-Forwarded-For ")

    application = create_app(app_config(tmp_path))
    try:
        assert application.config["AUTH_IP_HEADER"] == "X-Forwarded-For"
        monkeypatch.setenv("TALLER_IP_HEADER", "X-Otra-Cosa")
        assert application.config["AUTH_IP_HEADER"] == "X-Forwarded-For"
    finally:
        dispose(application)


# --- Overrides explícitos y reloj -----------------------------------------


def test_explicit_config_overrides_environment(tmp_path, monkeypatch):
    set_production(monkeypatch, "1")
    set_password(monkeypatch, "desde-entorno")
    monkeypatch.setenv("TALLER_IP_HEADER", "X-Entorno")

    application = create_app(
        app_config(
            tmp_path,
            AUTH_PASSWORD="desde-config",
            AUTH_PRODUCTION=False,
            AUTH_IP_HEADER=" X-Config ",
        )
    )
    try:
        assert application.config["AUTH_PASSWORD"] == "desde-config"
        assert application.config["AUTH_PRODUCTION"] is False
        assert application.config["AUTH_IP_HEADER"] == "X-Config"
    finally:
        dispose(application)


def test_explicit_none_password_overrides_environment(tmp_path, monkeypatch):
    set_production(monkeypatch, None)
    set_password(monkeypatch, "desde-entorno")

    application = create_app(app_config(tmp_path, AUTH_PASSWORD=None))
    try:
        assert application.config["AUTH_PASSWORD"] is None
    finally:
        dispose(application)


def test_auth_clock_is_injectable_and_defaults_to_time(tmp_path, monkeypatch):
    set_production(monkeypatch, None)
    set_password(monkeypatch, None)
    fixed = lambda: 1_700_000_000  # noqa: E731

    with_clock = create_app(app_config(tmp_path, AUTH_CLOCK=fixed))
    try:
        assert with_clock.config["AUTH_CLOCK"] is fixed
    finally:
        dispose(with_clock)

    with_default = create_app(
        app_config(
            tmp_path,
            SQLALCHEMY_DATABASE_URI=f"sqlite:///{(tmp_path / 'other.db').as_posix()}",
        )
    )
    try:
        assert with_default.config["AUTH_CLOCK"] is time.time
    finally:
        dispose(with_default)


# --- conftest aislado del entorno de la máquina ---------------------------


@pytest.fixture()
def machine_auth_env(monkeypatch):
    monkeypatch.setenv("TALLER_PASSWORD", "variable-de-la-maquina")
    monkeypatch.setenv("TALLER_PRODUCTION", "1")
    monkeypatch.setenv("TALLER_IP_HEADER", "X-Maquina")


def test_conftest_app_is_isolated_from_machine_environment(machine_auth_env, app):
    assert app.config["AUTH_PASSWORD"] is None
    assert app.config["AUTH_PRODUCTION"] is False
    assert app.config["AUTH_IP_HEADER"] is None
