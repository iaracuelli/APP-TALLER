from pathlib import Path

from sqlalchemy import inspect

from backend.db import db


def test_index_returns_skeleton(client):
    response = client.get("/")

    assert response.status_code == 200
    assert "App del Taller" in response.get_data(as_text=True)


def test_tables_are_created_in_temporary_database(app, tmp_path):
    with app.app_context():
        assert Path(db.engine.url.database) == tmp_path / "test.db"
        # create_all solo crea las tablas que faltan: repetirlo no falla.
        db.create_all()
        db.create_all()
        assert isinstance(inspect(db.engine).get_table_names(), list)


def test_uploads_folder_points_to_test_temp_dir(app, tmp_path):
    upload_folder = Path(app.config["UPLOAD_FOLDER"])

    assert upload_folder == tmp_path / "uploads"
    assert upload_folder.is_dir()
