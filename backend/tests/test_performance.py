"""Tests de rendimiento y actualización (RNF-2, RNF-3).

La medición real de 3 segundos se hace a mano en el Android del taller.
Acá se comprueba la paginación, que no haya N+1 y un tiempo acotado local.
"""

import time
from io import BytesIO

from PIL import Image
from sqlalchemy import event

from backend.app import create_app
from backend.db import db
from backend.models import Brand, Folder, Garment, Photo, Stock

PAGE_SIZE = 24
GARMENTS = 500
FOLDERS = 20


def make_image(width=120, height=90, color=(120, 80, 40)):
    buffer = BytesIO()
    Image.new("RGB", (width, height), color).save(buffer, format="JPEG")
    return buffer.getvalue()


def seed_large_folder_set(app):
    """Siembra 500 prendas con 3 fotos en 20 carpetas (25 por carpeta)."""
    with app.app_context():
        brand = Brand(name="Taller", name_key="taller", type="propia")
        db.session.add(brand)
        db.session.flush()

        folders = [
            Folder(
                name=f"Carpeta {index + 1}",
                name_key=f"carpeta {index + 1}",
                brand_id=brand.id,
                parent_id=None,
            )
            for index in range(FOLDERS)
        ]
        db.session.add_all(folders)
        db.session.flush()

        garments = [
            Garment(
                name=f"Prenda {index + 1:03d}",
                name_key=f"prenda {index + 1:03d}",
                kind="prenda",
                description="",
                fabric="",
                folder_id=folders[index % FOLDERS].id,
                archived=False,
            )
            for index in range(GARMENTS)
        ]
        db.session.add_all(garments)
        db.session.flush()

        photos = [
            Photo(
                garment_id=garment.id,
                filename=f"foto-{garment.id}-{position}.jpg",
                position=position,
            )
            for garment in garments
            for position in range(1, 4)
        ]
        db.session.add_all(photos)

        # La primera carpeta tiene stock en todas sus prendas; la última, ninguna.
        stock_rows = [
            Stock(
                prenda_id=garment.id,
                variante_id=None,
                variante_key=0,
                talle=90,
                cantidad=5,
            )
            for garment in garments
            if garment.folder_id == folders[0].id
        ]
        db.session.add_all(stock_rows)
        db.session.commit()

        return brand.id, [folder.id for folder in folders]


def open_folder(client, folder_id, query=""):
    response = client.get(f"/api/folders/{folder_id}{query}")
    assert response.status_code == 200, response.get_json()
    return response.get_json()


def count_queries(app, action):
    """Cuenta las consultas SQL que dispara una acción, sin las de la siembra."""
    statements = []

    def before_cursor_execute(
        conn, cursor, statement, parameters, context, executemany
    ):
        statements.append(statement)

    with app.app_context():
        event.listen(db.engine, "before_cursor_execute", before_cursor_execute)
        try:
            result = action()
        finally:
            event.remove(db.engine, "before_cursor_execute", before_cursor_execute)
    return result, len(statements)


def test_folder_list_is_paginated_at_24(client, app):
    _, folder_ids = seed_large_folder_set(app)

    first = open_folder(client, folder_ids[0], "?page=1&with_photos=1")

    assert len(first["garments"]) == PAGE_SIZE
    assert first["pagination"] == {
        "page": 1,
        "per_page": PAGE_SIZE,
        "total": 25,
        "has_more": True,
        "next_page": 2,
    }
    assert all(garment["photo"]["url"].startswith("/uploads/") for garment in first["garments"])
    assert len({garment["id"] for garment in first["garments"]}) == PAGE_SIZE

    second = open_folder(client, folder_ids[0], "?page=2&with_photos=1")

    assert len(second["garments"]) == 1
    assert second["pagination"]["has_more"] is False
    assert second["pagination"]["next_page"] is None
    assert {garment["id"] for garment in first["garments"]}.isdisjoint(
        {garment["id"] for garment in second["garments"]}
    )


def test_folder_list_does_not_grow_queries_with_the_total(client, app):
    _, folder_ids = seed_large_folder_set(app)

    big, big_queries = count_queries(
        app,
        lambda: open_folder(client, folder_ids[0], "?page=1&with_photos=1"),
    )
    small, small_queries = count_queries(
        app,
        lambda: open_folder(client, folder_ids[19], "?page=1&with_photos=1"),
    )

    assert len(big["garments"]) == PAGE_SIZE
    assert len(small["garments"]) == PAGE_SIZE
    # La carpeta 1 tiene stock; la 20 no. El cálculo en bloque no cambia las consultas.
    assert all(item["stock"]["total"] == 5 for item in big["garments"])
    assert all(item["stock"]["total"] == 0 for item in small["garments"])
    assert big_queries == small_queries
    assert big_queries <= 11


def test_first_page_responds_within_a_local_budget(client, app):
    _, folder_ids = seed_large_folder_set(app)

    started = time.perf_counter()
    page = open_folder(client, folder_ids[0], "?page=1&with_photos=1")
    elapsed = time.perf_counter() - started

    assert page["pagination"]["total"] == 25
    # Presupuesto local holgado: el objetivo de 3 s es del Android real.
    assert elapsed < 2.0


def test_restarting_with_data_keeps_everything(tmp_path):
    upload_folder = tmp_path / "uploads"
    database = tmp_path / "keep.db"
    config = {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": f"sqlite:///{database.as_posix()}",
        "UPLOAD_FOLDER": str(upload_folder),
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
    photo = first_client.post(
        f"/api/garments/{garment['id']}/photos",
        data={"file": (BytesIO(make_image()), "foto.jpg")},
        content_type="multipart/form-data",
    )
    assert photo.status_code == 201, photo.get_json()
    conjunto = first_client.post(
        "/api/sets",
        json={
            "name": "Look",
            "folder_id": folder["id"],
            "piece_ids": [garment["id"]],
        },
    )
    assert conjunto.status_code == 201, conjunto.get_json()

    with first_app.app_context():
        db.session.remove()

    # Arrancar de nuevo con la misma base y la misma carpeta no borra nada.
    second_app = create_app(config)
    second_client = second_app.test_client()

    try:
        assert second_client.get("/api/brands").get_json()["brands"] == [brand]
        opened = second_client.get(f"/api/folders/{folder['id']}").get_json()
        assert [item["name"] for item in opened["garments"]] == ["Blusa", "Look"]
        reopened = second_client.get(f"/api/garments/{garment['id']}").get_json()
        assert reopened["garment"]["name"] == "Blusa"
        assert len(reopened["garment"]["photos"]) == 1
        photo_url = reopened["garment"]["photos"][0]["url"]
        assert second_client.get(photo_url).status_code == 200
        set_id = conjunto.get_json()["set"]["id"]
        assert second_client.get(f"/api/garments/{set_id}").status_code == 200
    finally:
        for application in (first_app, second_app):
            with application.app_context():
                db.session.remove()
                db.engine.dispose()
