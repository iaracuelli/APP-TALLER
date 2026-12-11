"""Tests de rendimiento y actualización (RNF-2, RNF-3).

La medición real de 3 segundos se hace a mano en el Android del taller.
Acá se comprueba la paginación, que no haya N+1 y un tiempo acotado local.
"""

import time
from io import BytesIO
from pathlib import Path

from PIL import Image
from sqlalchemy import event

from backend.app import create_app
from backend.db import db
from backend.models import (
    Brand,
    Folder,
    Garment,
    Photo,
    SetPiece,
    Size,
    Stock,
    Variant,
)

PAGE_SIZE = 24
GARMENTS = 500
FOLDERS = 20


def make_image(width=120, height=90, color=(120, 80, 40)):
    buffer = BytesIO()
    Image.new("RGB", (width, height), color).save(buffer, format="JPEG")
    return buffer.getvalue()


def write_photo_files(app, photos):
    """Guarda un JPEG real por fila para que el corpus tenga archivos en `uploads/`."""
    upload_folder = Path(app.config["UPLOAD_FOLDER"])
    upload_folder.mkdir(parents=True, exist_ok=True)
    data = make_image()
    for photo in photos:
        (upload_folder / photo.filename).write_bytes(data)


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


SEARCH_GARMENTS = 500
SEARCH_BRANDS = (
    ("Taller Uno", "propia"),
    ("Taller Dos", "propia"),
    ("Proveedor", "terceros"),
)


def seed_search_corpus(app):
    """Siembra 500 prendas no archivadas en varias marcas y carpetas, con fotos.

    Suma dos conjuntos para que el snapshot ejecute también el cálculo de las
    piezas y el endpoint mantenga sus ocho consultas fijas.
    """
    with app.app_context():
        brands = [
            Brand(name=name, name_key=name.lower(), type=brand_type)
            for name, brand_type in SEARCH_BRANDS
        ]
        db.session.add_all(brands)
        db.session.flush()

        folders = []
        for brand in brands:
            root = Folder(
                name="Ropa", name_key="ropa", brand_id=brand.id, parent_id=None
            )
            db.session.add(root)
            db.session.flush()
            folders.append(root)
            for index in range(4):
                child = Folder(
                    name=f"Carpeta {index + 1}",
                    name_key=f"carpeta {index + 1}",
                    brand_id=brand.id,
                    parent_id=root.id,
                )
                db.session.add(child)
                folders.append(child)
        db.session.flush()

        garments = [
            Garment(
                name=f"Prenda {index:03d}",
                name_key=f"prenda {index:03d}",
                kind="prenda",
                description="Rojo" if index % 2 == 0 else "",
                fabric="Lino" if index % 3 == 0 else "",
                folder_id=folders[index % len(folders)].id,
                archived=False,
            )
            for index in range(SEARCH_GARMENTS)
        ]
        db.session.add_all(garments)
        db.session.flush()

        db.session.add_all(
            [
                Variant(garment_id=garment.id, name="Rojo", name_key="rojo")
                for garment in garments[:100]
            ]
        )
        db.session.add_all(
            [Size(garment_id=garment.id, value=90) for garment in garments[:200]]
        )
        db.session.add_all(
            [
                Stock(
                    prenda_id=garment.id,
                    variante_id=None,
                    variante_key=0,
                    talle=90,
                    cantidad=5,
                )
                for garment in garments[:50]
            ]
        )
        db.session.add_all(
            [
                Photo(
                    garment_id=garment.id,
                    filename=f"foto-{garment.id}.jpg",
                    position=1,
                )
                for garment in garments
            ]
        )

        conjuntos = [
            Garment(
                name="Conjunto A",
                name_key="conjunto a",
                kind="conjunto",
                description="",
                fabric="",
                folder_id=folders[1].id,
                archived=False,
            ),
            Garment(
                name="Conjunto B",
                name_key="conjunto b",
                kind="conjunto",
                description="",
                fabric="",
                folder_id=folders[1].id,
                archived=False,
            ),
        ]
        db.session.add_all(conjuntos)
        db.session.flush()
        db.session.add_all(
            [
                SetPiece(
                    conjunto_id=conjuntos[0].id,
                    pieza_id=garments[0].id,
                    position=1,
                ),
                SetPiece(
                    conjunto_id=conjuntos[0].id,
                    pieza_id=garments[1].id,
                    position=2,
                ),
                SetPiece(
                    conjunto_id=conjuntos[1].id,
                    pieza_id=garments[2].id,
                    position=1,
                ),
            ]
        )
        db.session.commit()

        return [brand.id for brand in brands], [folder.id for folder in folders]


def search_api(client, query=None):
    response = client.get("/api/search", query_string=query or {})
    assert response.status_code == 200, response.get_json()
    return response.get_json()


def test_search_queries_do_not_grow_with_the_result_count(client, app):
    seed_search_corpus(app)

    big, big_queries = count_queries(app, lambda: search_api(client))
    small, small_queries = count_queries(
        app, lambda: search_api(client, {"q": "prenda 000"})
    )

    assert big["total"] == SEARCH_GARMENTS + 2
    assert small["total"] == 1
    assert big_queries == small_queries
    assert big_queries == 8
    assert big_queries <= 12
    # Las últimas 4 salen de los ítems ya armados: no agregan una consulta.
    assert len(big["latest"]) == 4
    assert [item["garment"]["id"] for item in big["latest"]] == sorted(
        (item["garment"]["id"] for item in big["latest"]), reverse=True
    )
    # Un número fijo de consultas, sin una por prenda (no hay N+1).
    assert big_queries < len(big["results"])


def test_search_responds_within_a_local_budget(client, app):
    seed_search_corpus(app)

    started = time.perf_counter()
    body = search_api(client)
    elapsed = time.perf_counter() - started

    assert body["total"] == SEARCH_GARMENTS + 2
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


# --- T18 · Integración: corpus de 500 prendas mezcladas ----------------------

MIXED_PRENDAS = 460
MIXED_SETS = 52
MIXED_ACTIVE_TOTAL = 500
MIXED_ARCHIVED_PRENDAS = {
    index for index in range(MIXED_PRENDAS) if index % 46 == 0
}
MIXED_ARCHIVED_SETS = {0, 1}
MIXED_BRANDS = (
    ("Taller Uno", "propia"),
    ("Taller Dos", "propia"),
    ("Proveedor", "terceros"),
)


def _mixed_brand_index(index):
    remainder = index % 10
    if remainder <= 4:
        return 0
    if remainder <= 6:
        return 1
    return 2


def _mixed_unique(index):
    return index % 10 in (1, 6, 9)


def _mixed_summary(total):
    if total == 0:
        state = "sin_stock"
    elif total <= 6:
        state = "poco_stock"
    else:
        state = "con_stock"
    labels = {
        "sin_stock": "Sin stock",
        "poco_stock": "Poco stock",
        "con_stock": "Con stock",
    }
    return {"total": total, "state": state, "label": labels[state]}


def seed_mixed_corpus(app):
    """Siembra 500 ítems activos mezclando todo lo que puede buscar la app.

    Hay prendas numéricas y de talle único, marcas propias y de terceros,
    conjuntos, archivadas, fotos, variantes de terceros sembradas a mano y
    stock (también en terceros, que la app debe ignorar).
    """
    with app.app_context():
        brands = [
            Brand(name=name, name_key=name.lower(), type=brand_type)
            for name, brand_type in MIXED_BRANDS
        ]
        db.session.add_all(brands)
        db.session.flush()

        brand_folders = []
        for brand in brands:
            root = Folder(
                name="Ropa", name_key="ropa", brand_id=brand.id, parent_id=None
            )
            db.session.add(root)
            db.session.flush()
            children = []
            for index in range(4):
                child = Folder(
                    name=f"Carpeta {index + 1}",
                    name_key=f"carpeta {index + 1}",
                    brand_id=brand.id,
                    parent_id=root.id,
                )
                db.session.add(child)
                children.append(child)
            db.session.flush()
            brand_folders.append([root, *children])

        prenda_rows = []
        for index in range(MIXED_PRENDAS):
            brand_index = _mixed_brand_index(index)
            brand = brands[brand_index]
            folder = brand_folders[brand_index][1 + index % 4]
            prenda_rows.append(
                {
                    "index": index,
                    "brand_index": brand_index,
                    "own": brand.type == "propia",
                    "unique": _mixed_unique(index),
                    "archived": index in MIXED_ARCHIVED_PRENDAS,
                    "garment": Garment(
                        name=f"Prenda {index:03d}",
                        name_key=f"prenda {index:03d}",
                        kind="prenda",
                        description="Rojo" if index % 2 == 0 else "",
                        fabric="Lino" if index % 4 == 0 else "",
                        folder_id=folder.id,
                        archived=index in MIXED_ARCHIVED_PRENDAS,
                        size_mode="unique" if _mixed_unique(index) else "numeric",
                    ),
                }
            )
        db.session.add_all([row["garment"] for row in prenda_rows])
        db.session.flush()

        photos = []
        sizes = []
        variants = []
        stock_rows = []
        prenda_totals = {}
        unique_own_rank = 0
        third_variant_count = 0
        third_rojo_count = 0

        for row in prenda_rows:
            index = row["index"]
            garment = row["garment"]
            own = row["own"]
            unique = row["unique"]
            photos.append(
                Photo(
                    garment_id=garment.id,
                    filename=f"mix-prenda-{index:03d}.jpg",
                    position=1,
                )
            )

            total = 0
            if own and unique:
                if unique_own_rank < 40:
                    total = 3
                    stock_rows.append(
                        Stock(
                            prenda_id=garment.id,
                            variante_id=None,
                            variante_key=0,
                            talle=0,
                            cantidad=total,
                        )
                    )
                unique_own_rank += 1
            elif own:
                if index < 150:
                    total = 5
                elif index < 200:
                    total = 8
                if total:
                    stock_rows.append(
                        Stock(
                            prenda_id=garment.id,
                            variante_id=None,
                            variante_key=0,
                            talle=90,
                            cantidad=total,
                        )
                    )
                sizes.append(Size(garment_id=garment.id, value=90))
                if index % 3 == 0:
                    sizes.append(Size(garment_id=garment.id, value=95))
            else:
                # Fila de stock sembrada en terceros: la app debe ignorarla.
                if not unique and index < 100 and index % 10 == 7:
                    stock_rows.append(
                        Stock(
                            prenda_id=garment.id,
                            variante_id=None,
                            variante_key=0,
                            talle=90,
                            cantidad=8,
                        )
                    )
                if not unique:
                    sizes.append(Size(garment_id=garment.id, value=90))
                    if index % 3 == 0:
                        sizes.append(Size(garment_id=garment.id, value=95))

            prenda_totals[garment.id] = total

            if own:
                if index % 10 in (0, 1):
                    variants.append(
                        Variant(
                            garment_id=garment.id, name="Rojo", name_key="rojo"
                        )
                    )
                elif index % 10 == 2:
                    variants.append(
                        Variant(
                            garment_id=garment.id, name="Verde", name_key="verde"
                        )
                    )
            else:
                # Variantes de ejemplo en terceros: guardadas pero ignoradas.
                if third_variant_count < 30:
                    variants.append(
                        Variant(
                            garment_id=garment.id, name="Ajeno", name_key="ajeno"
                        )
                    )
                    third_variant_count += 1
                if third_rojo_count < 10:
                    variants.append(
                        Variant(
                            garment_id=garment.id, name="Rojo", name_key="rojo"
                        )
                    )
                    third_rojo_count += 1

        sets = []
        for index in range(MIXED_SETS):
            folder = brand_folders[0][1 + index % 2]
            sets.append(
                Garment(
                    name=f"Conjunto {index:02d}",
                    name_key=f"conjunto {index:02d}",
                    kind="conjunto",
                    description="Look de temporada",
                    fabric="",
                    folder_id=folder.id,
                    archived=index in MIXED_ARCHIVED_SETS,
                    size_mode="numeric",
                )
            )
        db.session.add_all(sets)
        db.session.flush()

        own_active = [row for row in prenda_rows if row["own"] and not row["archived"]]
        third_active = [
            row for row in prenda_rows if not row["own"] and not row["archived"]
        ]
        set_totals = {}
        pieces = []
        for index, conjunto in enumerate(sets):
            own_piece = own_active[index % len(own_active)]["garment"]
            third_piece = third_active[index % len(third_active)]["garment"]
            pieces.append(
                SetPiece(conjunto_id=conjunto.id, pieza_id=own_piece.id, position=1)
            )
            pieces.append(
                SetPiece(conjunto_id=conjunto.id, pieza_id=third_piece.id, position=2)
            )
            set_totals[conjunto.id] = prenda_totals[own_piece.id]
            photos.append(
                Photo(
                    garment_id=conjunto.id,
                    filename=f"mix-set-{index:02d}.jpg",
                    position=1,
                )
            )

        db.session.add_all(photos + sizes + variants + stock_rows + pieces)
        db.session.commit()
        write_photo_files(app, photos)

        expected_stock = {}
        for row in prenda_rows:
            garment = row["garment"]
            if row["own"]:
                expected_stock[garment.id] = _mixed_summary(prenda_totals[garment.id])
            else:
                expected_stock[garment.id] = {
                    "total": 0,
                    "state": "ficha_tecnica",
                    "label": "Ficha técnica",
                }
        for index, conjunto in enumerate(sets):
            expected_stock[conjunto.id] = _mixed_summary(set_totals[conjunto.id])

        active_prendas = [row for row in prenda_rows if not row["archived"]]
        active_sets = [
            conjunto
            for index, conjunto in enumerate(sets)
            if index not in MIXED_ARCHIVED_SETS
        ]
        active_ids = {row["garment"].id for row in active_prendas} | {
            conjunto.id for conjunto in active_sets
        }
        archived_ids = {
            row["garment"].id for row in prenda_rows if row["archived"]
        } | {
            conjunto.id
            for index, conjunto in enumerate(sets)
            if index in MIXED_ARCHIVED_SETS
        }
        own_active_ids = {row["garment"].id for row in own_active}
        third_active_ids = {row["garment"].id for row in third_active}
        unique_active_ids = {
            row["garment"].id for row in active_prendas if row["unique"]
        }
        numeric_active_ids = {
            row["garment"].id for row in active_prendas if not row["unique"]
        }
        numeric90_ids = set(numeric_active_ids)
        numeric95_ids = {
            row["garment"].id
            for row in active_prendas
            if not row["unique"] and row["index"] % 3 == 0
        }
        rojo_active_ids = {
            row["garment"].id
            for row in active_prendas
            if row["own"] and row["index"] % 10 in (0, 1)
        }
        verde_active_ids = {
            row["garment"].id
            for row in active_prendas
            if row["own"] and row["index"] % 10 == 2
        }

        state_ids = {"sin_stock": set(), "poco_stock": set(), "con_stock": set()}
        for item_id in active_ids:
            state = expected_stock[item_id]["state"]
            if state in state_ids:
                state_ids[state].add(item_id)

        brand_active_ids = {}
        folder_active_ids = {}
        for row in active_prendas:
            garment = row["garment"]
            brand_id = brands[row["brand_index"]].id
            brand_active_ids.setdefault(brand_id, set()).add(garment.id)
            folder_active_ids.setdefault(garment.folder_id, set()).add(garment.id)
        for conjunto in active_sets:
            brand_id = brands[0].id
            brand_active_ids.setdefault(brand_id, set()).add(conjunto.id)
            folder_active_ids.setdefault(conjunto.folder_id, set()).add(conjunto.id)

        return {
            "brand_ids": [brand.id for brand in brands],
            "brand_names": [brand.name for brand in brands],
            "brand_folders": [
                [folder.id for folder in folders] for folders in brand_folders
            ],
            "active_ids": active_ids,
            "archived_ids": archived_ids,
            "own_active_ids": own_active_ids,
            "third_active_ids": third_active_ids,
            "unique_active_ids": unique_active_ids,
            "numeric_active_ids": numeric_active_ids,
            "numeric90_ids": numeric90_ids,
            "numeric95_ids": numeric95_ids,
            "rojo_active_ids": rojo_active_ids,
            "verde_active_ids": verde_active_ids,
            "set_active_ids": {conjunto.id for conjunto in active_sets},
            "state_ids": state_ids,
            "brand_active_ids": brand_active_ids,
            "folder_active_ids": folder_active_ids,
            "expected_stock": expected_stock,
            "latest_ids": sorted(active_ids, reverse=True)[:4],
        }


def mixed_search(client, query=None):
    response = client.get("/api/search", query_string=query or {})
    assert response.status_code == 200, response.get_json()
    return response.get_json()


def mixed_ids(body):
    return {item["garment"]["id"] for item in body["results"]}


def test_mixed_corpus_keeps_the_search_and_folder_query_bounds(client, app):
    meta = seed_mixed_corpus(app)

    big, big_queries = count_queries(
        app,
        lambda: open_folder(
            client, meta["brand_folders"][0][1], "?page=1&with_photos=1"
        ),
    )
    small, small_queries = count_queries(
        app,
        lambda: open_folder(
            client, meta["brand_folders"][0][2], "?page=1&with_photos=1"
        ),
    )

    assert len(big["garments"]) == PAGE_SIZE
    assert len(small["garments"]) == PAGE_SIZE
    assert big_queries == small_queries
    assert big_queries <= 11

    everything, everything_queries = count_queries(
        app, lambda: mixed_search(client)
    )
    one, one_queries = count_queries(
        app, lambda: mixed_search(client, {"q": "prenda 001"})
    )

    assert everything["total"] == MIXED_ACTIVE_TOTAL
    assert one["total"] == 1
    assert everything_queries == one_queries
    assert everything_queries == 8
    assert everything_queries <= 12
    assert len(everything["latest"]) == 4
    assert everything_queries < len(everything["results"])


def test_mixed_corpus_home_contract_labels_and_filters_are_coherent(client, app):
    meta = seed_mixed_corpus(app)
    body = mixed_search(client)

    assert set(body) == {"results", "total", "latest", "filters"}
    assert body["total"] == len(body["results"]) == MIXED_ACTIVE_TOTAL
    assert mixed_ids(body) == meta["active_ids"]
    assert mixed_ids(body).isdisjoint(meta["archived_ids"])

    # Un resultado por prenda o conjunto, con la forma y el estado ya calculados.
    for item in body["results"]:
        assert set(item) == {"garment", "path", "photo", "stock"}
        assert set(item["garment"]) == {
            "id",
            "name",
            "kind",
            "folder_id",
            "size_mode",
        }
        assert item["photo"]["url"].startswith("/uploads/")
        assert item["stock"] == meta["expected_stock"][item["garment"]["id"]]
    assert sum(item["garment"]["kind"] == "conjunto" for item in body["results"]) == len(
        meta["set_active_ids"]
    )

    # Orden estable: nombre normalizado, ruta y alta.
    order_keys = [
        (
            item["garment"]["name"].lower(),
            " > ".join(item["path"]),
            item["garment"]["id"],
        )
        for item in body["results"]
    ]
    assert order_keys == sorted(order_keys)

    expected_latest = meta["latest_ids"]
    assert [item["garment"]["id"] for item in body["latest"]] == expected_latest
    assert all(
        set(item) == {"garment", "path", "photo", "stock"}
        for item in body["latest"]
    )
    assert set(expected_latest).isdisjoint(meta["archived_ids"])

    filters = body["filters"]
    assert {
        (brand["name"], brand["type"]) for brand in filters["brands"]
    } == set(MIXED_BRANDS)
    assert len(filters["folders"]) == sum(
        len(folders) for folders in meta["brand_folders"]
    )
    assert [option["key"] for option in filters["variants"]] == ["rojo", "verde"]
    assert [option["value"] for option in filters["sizes"]] == [90, 95, "unico"]
    assert [option["label"] for option in filters["sizes"]] == ["90", "95", "Único"]
    assert [option["value"] for option in filters["states"]] == [
        "sin_stock",
        "poco_stock",
        "con_stock",
    ]


def test_mixed_corpus_filters_latest_and_third_party_regression(client, app):
    meta = seed_mixed_corpus(app)

    only_unique = mixed_search(client, {"size": "unico"})
    only_numeric = mixed_search(client, {"size": 90})
    both = mixed_search(client, [("size", 90), ("size", "unico")])
    assert mixed_ids(only_unique) == meta["unique_active_ids"]
    assert mixed_ids(only_numeric) == meta["numeric90_ids"]
    assert mixed_ids(both) == meta["numeric90_ids"] | meta["unique_active_ids"]
    assert mixed_ids(mixed_search(client, {"size": 95})) == meta["numeric95_ids"]

    assert mixed_ids(mixed_search(client, {"variant": "rojo"})) == meta[
        "rojo_active_ids"
    ]
    assert mixed_ids(mixed_search(client, {"variant": "verde"})) == meta[
        "verde_active_ids"
    ]
    # Variantes sembradas en terceros: no coinciden ni se ofrecen (T13).
    ajeno = mixed_search(client, {"variant": "ajeno"})
    assert ajeno["total"] == 0
    assert all(option["key"] != "ajeno" for option in ajeno["filters"]["variants"])

    third = mixed_search(client, {"brand_type": "terceros"})
    assert mixed_ids(third) == meta["third_active_ids"]
    assert all(item["stock"]["label"] == "Ficha técnica" for item in third["results"])

    for state, expected in meta["state_ids"].items():
        body = mixed_search(client, {"state": state})
        assert mixed_ids(body) == expected
        assert all(item["stock"]["state"] == state for item in body["results"])
    assert sum(len(ids) for ids in meta["state_ids"].values()) == len(
        meta["own_active_ids"]
    ) + len(meta["set_active_ids"])

    own_root = meta["brand_folders"][0][0]
    by_folder = mixed_search(client, {"folder": own_root})
    by_brand = mixed_search(client, {"brand": meta["brand_ids"][0]})
    assert mixed_ids(by_folder) == mixed_ids(by_brand) == meta["brand_active_ids"][
        meta["brand_ids"][0]
    ]

    plain = mixed_search(client)
    filtered = mixed_search(client, {"q": "prenda 001"})
    assert filtered["latest"] == plain["latest"]
    assert filtered["total"] == 1

    with app.app_context():
        seeded_variant = (
            Variant.query.join(Garment, Garment.id == Variant.garment_id)
            .join(Folder, Folder.id == Garment.folder_id)
            .join(Brand, Brand.id == Folder.brand_id)
            .filter(Brand.type == "terceros")
            .first()
        )
        assert seeded_variant is not None
        third_id = seeded_variant.garment_id
        third_variant_id = seeded_variant.id
    third_ficha = client.get(f"/api/garments/{third_id}").get_json()
    assert third_ficha["garment"]["variants"] == []
    assert third_ficha["stock"] == {
        "rows": [],
        "editable": False,
        "total": 0,
        "state": "ficha_tecnica",
        "label": "Ficha técnica",
    }
    counts = client.get(
        f"/api/garments/{third_id}/deletion-preview"
    ).get_json()["counts"]
    assert counts["variants"] == 0
    assert counts["stock"] == 0

    removed = client.delete(f"/api/variants/{third_variant_id}")
    assert removed.status_code == 400
    assert removed.get_json()["error"]["code"] == "VARIANT_ON_THIRD_PARTY"

    # Mover de terceros a propia con variantes guardadas se rechaza siempre;
    # de propia a terceros con stock, también. Si la prenda es pieza de un
    # conjunto, la regla de conjuntos (RF-34) se evalúa primero.
    move = client.patch(
        f"/api/garments/{third_id}",
        json={"folder_id": meta["brand_folders"][0][1]},
    )
    assert move.status_code == 400
    assert move.get_json()["error"]["code"] == "GARMENT_MOVE_PIECE"

    with app.app_context():
        membership = [
            row.conjunto_id
            for row in SetPiece.query.filter_by(pieza_id=third_id).all()
        ]
    assert membership
    for set_id in membership:
        removed_piece = client.delete(f"/api/sets/{set_id}/pieces/{third_id}")
        assert removed_piece.status_code == 200, removed_piece.get_json()

    move_without_sets = client.patch(
        f"/api/garments/{third_id}",
        json={"folder_id": meta["brand_folders"][0][1]},
    )
    assert move_without_sets.status_code == 400
    assert move_without_sets.get_json()["error"]["code"] == "THIRD_PARTY_VARIANTS"

    with app.app_context():
        piece_ids = {row.pieza_id for row in SetPiece.query.all()}
    own_with_stock = next(
        item_id
        for item_id in meta["own_active_ids"]
        if meta["expected_stock"][item_id]["total"] > 0
        and item_id not in piece_ids
    )
    move_to_third = client.patch(
        f"/api/garments/{own_with_stock}",
        json={"folder_id": meta["brand_folders"][2][1]},
    )
    assert move_to_third.status_code == 400
    assert move_to_third.get_json()["error"]["code"] == "STOCK_TO_THIRD_PARTY"

    # Dentro de marcas propias el stock y las variantes se conservan.
    own_with_variant = next(iter(meta["rojo_active_ids"]))
    before = client.get(f"/api/garments/{own_with_variant}").get_json()
    target = meta["brand_folders"][1][1]
    moved = client.patch(
        f"/api/garments/{own_with_variant}", json={"folder_id": target}
    )
    assert moved.status_code == 200, moved.get_json()
    after = client.get(f"/api/garments/{own_with_variant}").get_json()
    assert after["folder"]["id"] == target
    assert after["stock"] == before["stock"]
    assert [variant["name"] for variant in after["garment"]["variants"]] == [
        variant["name"] for variant in before["garment"]["variants"]
    ]
    assert after["garment"]["variants"]


def test_mixed_corpus_stays_within_the_local_budget(client, app):
    meta = seed_mixed_corpus(app)

    # El corpus de medición usa fotos reales en `uploads/`, no solo filas Photo.
    with app.app_context():
        photo = Photo.query.first()
        assert photo is not None
        assert (Path(app.config["UPLOAD_FOLDER"]) / photo.filename).is_file()

    started = time.perf_counter()
    home = mixed_search(client)
    home_elapsed = time.perf_counter() - started

    worst_query = [
        ("brand", brand_id) for brand_id in meta["brand_ids"]
    ] + [("brand_type", "propia"), ("brand_type", "terceros")]
    started = time.perf_counter()
    worst = mixed_search(client, worst_query)
    worst_elapsed = time.perf_counter() - started

    assert home["total"] == worst["total"] == MIXED_ACTIVE_TOTAL
    assert home_elapsed < 2.0, home_elapsed
    assert worst_elapsed < 2.0, worst_elapsed
