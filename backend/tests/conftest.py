import shutil

import pytest

from backend.app import create_app
from backend.db import db


@pytest.fixture()
def app(tmp_path):
    """Crea la app con una base SQLite y una carpeta de subidas temporales por test."""
    upload_folder = tmp_path / "uploads"
    db_path = tmp_path / "test.db"
    application = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{db_path.as_posix()}",
            "UPLOAD_FOLDER": str(upload_folder),
        }
    )

    yield application

    # Cerrar la conexión antes de borrar los archivos temporales (Windows).
    with application.app_context():
        db.session.remove()
        db.engine.dispose()
    shutil.rmtree(tmp_path, ignore_errors=True)


@pytest.fixture()
def client(app):
    return app.test_client()
