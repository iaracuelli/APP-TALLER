import mimetypes
import time
from datetime import datetime, timezone
from pathlib import Path

from flask import (
    Flask,
    current_app,
    g,
    jsonify,
    request,
    send_from_directory,
)
from sqlalchemy import or_, text
from sqlalchemy.exc import IntegrityError
from werkzeug.security import safe_join

from backend.config import FRONTEND_DIR, Config, auth_settings
from backend.db import db
from backend.models import (  # noqa: F401  (registra las tablas)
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
from backend.services import (
    auth,
    errors,
    images,
    names,
    notes,
    photos,
    search,
    sets,
    sizes,
    stock,
    supplies,
    tree,
)

BRAND_TYPES = {"propia", "terceros"}
FOLDER_PAGE_SIZE = 24
SESSION_COOKIE = "taller_session"
UNSAFE_METHODS = {"POST", "PUT", "PATCH", "DELETE"}


def _brand_json(brand: Brand) -> dict:
    return {"id": brand.id, "name": brand.name, "type": brand.type}


def _supply_json(supply: Supply) -> dict:
    return {
        "id": supply.id,
        "name": supply.name,
        "quantity": supply.quantity,
        "bought": supply.bought,
    }


def _supply_counts(rows) -> dict:
    return {
        "pending": supplies.pending_count(rows),
        "bought": supplies.bought_count(rows),
    }


def _note_photo_json(photo: NotePhoto) -> dict:
    return {
        "id": photo.id,
        "filename": photo.filename,
        "position": photo.position,
        "url": f"/uploads/{photo.filename}",
    }


def _note_photos(note_id) -> list[NotePhoto]:
    """Fotos de una nota en el orden de alta."""
    return (
        NotePhoto.query.filter_by(note_id=note_id)
        .order_by(NotePhoto.position, NotePhoto.id)
        .all()
    )


def _note_photos_map(note_ids) -> dict[int, list[NotePhoto]]:
    """Fotos de todas las notas de la lista con dos consultas fijas."""
    if not note_ids:
        return {}
    rows = (
        NotePhoto.query.filter(NotePhoto.note_id.in_(note_ids))
        .order_by(NotePhoto.position, NotePhoto.id)
        .all()
    )
    grouped = {}
    for photo in rows:
        grouped.setdefault(photo.note_id, []).append(photo)
    return grouped


def _note_list_json(note: Note, photos_) -> dict:
    """Fila de la lista: título, conteo y solo la primera foto (RF-17)."""
    first = notes.first_photo(photos_)
    return {
        "id": note.id,
        "title": note.title,
        "created_at": _note_created_at(note),
        "photo_count": notes.photo_count(photos_),
        "photo": _note_photo_json(first) if first is not None else None,
    }


def _note_created_at(note: Note) -> str:
    """Fecha ISO 8601 en UTC; SQLite la devuelve sin zona horaria."""
    created_at = note.created_at
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    return created_at.isoformat()


def _note_json(note: Note, photos_=None) -> dict:
    if photos_ is None:
        photos_ = _note_photos(note.id)
    return {
        "id": note.id,
        "title": note.title,
        "text": note.text,
        "created_at": _note_created_at(note),
        "photos": [_note_photo_json(photo) for photo in photos_],
    }


def _photo_error(upload, error: errors.Error) -> dict:
    """Motivo por el que una subida no se guardó (RF-31, RF-32)."""
    return {
        "filename": upload.filename,
        "code": error.code,
        "message": error.message,
    }


def _save_note_photo(note_id, upload, position):
    """Comprime y guarda una foto con su fila; devuelve `(foto, error)`."""
    filename = images.new_filename()
    destination = Path(current_app.config["UPLOAD_FOLDER"]) / filename
    try:
        upload.stream.seek(0)
        images.compress(upload.stream, destination)
    except images.InvalidImage:
        return None, errors.INVALID_IMAGE

    photo = NotePhoto(note_id=note_id, filename=filename, position=position)
    db.session.add(photo)
    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        destination.unlink(missing_ok=True)
        raise
    return photo, None


def _error_response(error: errors.Error, **extra):
    payload = error.to_dict()
    payload.update(extra)
    return jsonify(payload), error.status


def _garment_dicts(garments) -> list[dict]:
    return [
        {"id": garment.id, "folder_id": garment.folder_id}
        for garment in garments
    ]


def _garments_in_folders(folder_ids) -> list[Garment]:
    if not folder_ids:
        return []
    return Garment.query.filter(Garment.folder_id.in_(folder_ids)).all()


def _photo_json(photo: Photo) -> dict:
    return {
        "id": photo.id,
        "filename": photo.filename,
        "position": photo.position,
        "url": f"/uploads/{photo.filename}",
    }


def _garment_photos(garment_id) -> list[Photo]:
    """Fotos de una prenda en el orden de la ficha."""
    return (
        Photo.query.filter_by(garment_id=garment_id)
        .order_by(Photo.position, Photo.id)
        .all()
    )


def _photos_for_garments(garment_ids) -> list[Photo]:
    if not garment_ids:
        return []
    return Photo.query.filter(Photo.garment_id.in_(garment_ids)).all()


def _garment_variants(garment_id) -> list[Variant]:
    return Variant.query.filter_by(garment_id=garment_id).order_by(Variant.id).all()


def _garment_brand_type(garment: Garment):
    """Tipo de la marca de la carpeta de la prenda, única fuente de verdad (RF-26)."""
    folder = db.session.get(Folder, garment.folder_id)
    if folder is None:
        return None
    brand = db.session.get(Brand, folder.brand_id)
    return brand.type if brand is not None else None


def _visible_variants(garment: Garment, brand: Brand) -> list[Variant]:
    """Variantes que la app muestra: solo en marcas propias (RF-26).

    Las filas guardadas en una marca de terceros se conservan para no borrar
    datos, pero la ficha, los conteos, los filtros y el stock las ignoran.
    """
    if brand is None or brand.type != "propia":
        return []
    return _garment_variants(garment.id)


def _own_garment_ids(garment_ids) -> set[int]:
    """Ids de las prendas cuya marca es propia, en una sola consulta (RF-26)."""
    if not garment_ids:
        return set()
    rows = (
        db.session.query(Garment.id)
        .join(Folder, Folder.id == Garment.folder_id)
        .join(Brand, Brand.id == Folder.brand_id)
        .filter(Garment.id.in_(garment_ids), Brand.type == "propia")
        .all()
    )
    return {garment_id for (garment_id,) in rows}



def _variants_for_garments(garment_ids) -> list[Variant]:
    if not garment_ids:
        return []
    return Variant.query.filter(Variant.garment_id.in_(garment_ids)).all()


def _photos_for_variants(variant_ids) -> list[Photo]:
    if not variant_ids:
        return []
    return Photo.query.filter(Photo.variant_id.in_(variant_ids)).all()


def _variant_photo_map(variant_ids) -> dict[int, Photo]:
    """Primera foto de cada variante, en el orden de la ficha."""
    if not variant_ids:
        return {}
    result = {}
    for photo in (
        Photo.query.filter(Photo.variant_id.in_(variant_ids))
        .order_by(Photo.position, Photo.id)
        .all()
    ):
        result.setdefault(photo.variant_id, photo)
    return result


def _first_garment_photo_map(garment_ids) -> dict[int, Photo]:
    """Primera foto de cada prenda, en el orden de la ficha."""
    if not garment_ids:
        return {}
    result = {}
    for photo in (
        Photo.query.filter(Photo.garment_id.in_(garment_ids))
        .order_by(Photo.position, Photo.id)
        .all()
    ):
        result.setdefault(photo.garment_id, photo)
    return result


def _garment_path(garment: Garment) -> list[str]:
    """Ruta marca › carpeta de una prenda, útil para las piezas."""
    folder = db.session.get(Folder, garment.folder_id)
    if folder is None:
        return []
    brand = db.session.get(Brand, folder.brand_id)
    brands = {brand.id: brand.name} if brand is not None else {}
    folders = _brand_folders(folder.brand_id)
    return tree.path_labels(folder.id, _folder_map(folders), brands)


def _piece_json(garment: Garment, photo=None, brand_type=None) -> dict:
    piece = _garment_summary(garment)
    piece["archived"] = garment.archived
    piece["brand_type"] = (
        brand_type if brand_type is not None else _garment_brand_type(garment)
    )
    piece["photo"] = _photo_json(photo) if photo is not None else None
    piece["path"] = _garment_path(garment)
    return piece


def _set_pieces_json(set_id) -> list[dict]:
    """Piezas de un conjunto en su orden, con foto, ruta y tipo de marca."""
    links = (
        SetPiece.query.filter_by(conjunto_id=set_id)
        .order_by(SetPiece.position, SetPiece.id)
        .all()
    )
    piece_ids = [link.pieza_id for link in links]
    if not piece_ids:
        return []
    garments = {
        garment.id: garment
        for garment in Garment.query.filter(Garment.id.in_(piece_ids)).all()
    }
    photos_ = _first_garment_photo_map(piece_ids)
    brand_types = _brand_types_for_folders(
        {garment.folder_id for garment in garments.values()}
    )
    return [
        _piece_json(
            garments[piece_id],
            photos_.get(piece_id),
            brand_types.get(garments[piece_id].folder_id),
        )
        for piece_id in piece_ids
        if piece_id in garments
    ]


def _variant_json(variant: Variant, photo=None) -> dict:
    return {
        "id": variant.id,
        "garment_id": variant.garment_id,
        "name": variant.name,
        "photo": _photo_json(photo) if photo is not None else None,
    }


def _variants_json(garment: Garment, brand: Brand) -> list[dict]:
    variants = _visible_variants(garment, brand)
    photo_map = _variant_photo_map([variant.id for variant in variants])
    return [
        _variant_json(variant, photo_map.get(variant.id))
        for variant in variants
    ]


def _variant_dicts(variants) -> list[dict]:
    return [
        {"id": variant.id, "garment_id": variant.garment_id}
        for variant in variants
    ]


def _photo_dicts(photos_) -> list[dict]:
    return [
        {
            "id": photo.id,
            "garment_id": photo.garment_id,
            "variant_id": photo.variant_id,
            "position": photo.position,
        }
        for photo in photos_
    ]


def _remove_photo_file(filename) -> bool:
    """Borra la copia comprimida; si ya no está, el resultado sigue siendo bueno."""
    path = Path(current_app.config["UPLOAD_FOLDER"]) / filename
    try:
        path.unlink()
        return True
    except FileNotFoundError:
        return True
    except OSError:
        return False


def _brand_counts(brand: Brand) -> dict:
    """Conteos de lo que se borra con la marca, stock incluido (RF-4, RF-30).

    Las variantes ignoradas de una marca de terceros no suman como variantes,
    pero sus fotos sí se cuentan porque también se borran (RF-35).
    """
    folders = _brand_folders(brand.id)
    garments = _garments_in_folders([folder.id for folder in folders])
    garment_ids = [garment.id for garment in garments]
    variants = _variants_for_garments(garment_ids)
    photos_ = _photos_for_garments(garment_ids) + _photos_for_variants(
        [variant.id for variant in variants]
    )
    counts = tree.count_deletion(
        [folder.id for folder in folders],
        _garment_dicts(garments),
        _variant_dicts(variants),
        _photo_dicts(photos_),
    )
    if brand.type != "propia":
        # Las filas se conservan para que sus fotos cuenten, pero la app las
        # ignora: no suman como variantes en el aviso de borrado (RF-26, RF-35).
        counts["variants"] = 0
    counts["stock"] = _stock_loss_for_garments(garment_ids)
    return counts


def _delete_photo_files(photos_) -> list[str]:
    """Borra los archivos y devuelve los que no se pudieron borrar."""
    return [
        photo.filename
        for photo in photos_
        if not _remove_photo_file(photo.filename)
    ]


def _delete_garments(garments) -> tuple[list[dict], list[str]]:
    """Borra fotos, variantes, stock, talles y prendas antes que sus carpetas (RF-35)."""
    garment_ids = [garment.id for garment in garments]
    if not garment_ids:
        return [], []
    emptied_sets = _empty_sets_after_removing_pieces(garment_ids)
    _delete_piece_links(garment_ids)
    variants = _variants_for_garments(garment_ids)
    variant_ids = [variant.id for variant in variants]
    photos_ = _photos_for_garments(garment_ids) + _photos_for_variants(variant_ids)
    failed_files = _delete_photo_files(photos_)
    if photos_:
        Photo.query.filter(Photo.id.in_([photo.id for photo in photos_])).delete(
            synchronize_session=False
        )
    Stock.query.filter(Stock.prenda_id.in_(garment_ids)).delete(
        synchronize_session=False
    )
    if variant_ids:
        Variant.query.filter(Variant.id.in_(variant_ids)).delete(
            synchronize_session=False
        )
    Size.query.filter(Size.garment_id.in_(garment_ids)).delete(
        synchronize_session=False
    )
    Garment.query.filter(Garment.id.in_(garment_ids)).delete(
        synchronize_session=False
    )
    return emptied_sets, failed_files


def _folder_json(folder: Folder) -> dict:
    return {
        "id": folder.id,
        "name": folder.name,
        "brand_id": folder.brand_id,
        "parent_id": folder.parent_id,
    }


def _brand_folders(brand_id: int) -> list[Folder]:
    """Todas las carpetas de una marca en una sola consulta."""
    return Folder.query.filter_by(brand_id=brand_id).order_by(Folder.id).all()


def _children_map(folders) -> dict:
    children = {}
    for folder in folders:
        children.setdefault(folder.parent_id, []).append(folder.id)
    return children


def _folder_map(folders) -> dict:
    return {
        folder.id: {
            "name": folder.name,
            "parent_id": folder.parent_id,
            "brand_id": folder.brand_id,
        }
        for folder in folders
    }


def _folder_counts(folder: Folder) -> dict:
    """Conteos de borrar una carpeta y todo su subárbol, stock incluido (RF-14, RF-30)."""
    brand = db.session.get(Brand, folder.brand_id)
    folders = _brand_folders(folder.brand_id)
    affected = [folder.id, *tree.subtree_ids(folder.id, _children_map(folders))]
    garments = _garments_in_folders(affected)
    garment_ids = [garment.id for garment in garments]
    variants = _variants_for_garments(garment_ids)
    photos_ = _photos_for_garments(garment_ids) + _photos_for_variants(
        [variant.id for variant in variants]
    )
    counts = tree.count_deletion(
        affected,
        _garment_dicts(garments),
        _variant_dicts(variants),
        _photo_dicts(photos_),
        root_id=folder.id,
    )
    if brand is None or brand.type != "propia":
        # El conteo de fotos necesita los ids de variante; el de variantes no
        # las incluye porque la app las ignora (RF-26, RF-35).
        counts["variants"] = 0
    counts["stock"] = _stock_loss_for_garments(garment_ids)
    return counts


def _garment_summary(garment: Garment) -> dict:
    return {
        "id": garment.id,
        "name": garment.name,
        "kind": garment.kind,
        "folder_id": garment.folder_id,
    }


def _garment_talles(garment_ids) -> dict[int, list[int]]:
    """Talles por prenda, ya ordenados y sin repetir (una consulta)."""
    if not garment_ids:
        return {}
    result: dict[int, list[int]] = {}
    rows = (
        Size.query.filter(Size.garment_id.in_(garment_ids))
        .order_by(Size.value)
        .all()
    )
    for row in rows:
        result.setdefault(row.garment_id, []).append(row.value)
    return result


def _stock_rows(garment_id) -> list[Stock]:
    """Filas guardadas de una prenda: variantes en su orden y «Sin variante» al final."""
    rows = Stock.query.filter_by(prenda_id=garment_id).all()
    return sorted(
        rows,
        key=lambda row: (row.variante_key == 0, row.variante_key, row.talle),
    )


def _stock_row_json(row) -> dict:
    return {
        "variant_id": row.variante_id,
        "talle": row.talle,
        "cantidad": row.cantidad,
    }


def _stock_rows_json(rows) -> list[dict]:
    return [_stock_row_json(row) for row in rows]


def _stock_rows_by_garment(garment_ids) -> dict[int, list[dict]]:
    """Filas de stock de varias prendas, agrupadas para los conteos de pérdida."""
    if not garment_ids:
        return {}
    result: dict[int, list[dict]] = {}
    for row in Stock.query.filter(Stock.prenda_id.in_(garment_ids)).all():
        result.setdefault(row.prenda_id, []).append(_stock_row_json(row))
    return result


def _stock_loss_for_garments(garment_ids) -> int:
    """Unidades que se pierden al borrar esas prendas, archivadas incluidas (RF-30).

    Las filas sembradas en una prenda de terceros no cuentan: su stock se
    ignora igual que en la ficha y en las listas (RF-1, RF-20 de la 002).
    """
    own_ids = _own_garment_ids(garment_ids)
    return stock.loss_for_garments(_stock_rows_by_garment(own_ids))


def _stock_total_for_garment(garment_id) -> int:
    return stock.total(_stock_rows_json(_stock_rows(garment_id)))


def _stock_has_rows_for_garment(garment_id) -> bool:
    """True si hay al menos una fila guardada, aunque su cantidad sea 0."""
    return Stock.query.filter_by(prenda_id=garment_id).first() is not None


def _stock_summary(rows) -> dict:
    """Total, estado y etiqueta con la misma cuenta del servicio (RF-21, RF-22)."""
    return stock.summary(stock.total(_stock_rows_json(rows)))


def _stock_totals(prenda_ids) -> dict[int, int]:
    """Unidades por prenda en una sola consulta agregada (RF-21, RNF-4)."""
    if not prenda_ids:
        return {}
    rows = (
        db.session.query(Stock.prenda_id, db.func.sum(Stock.cantidad))
        .filter(Stock.prenda_id.in_(prenda_ids))
        .group_by(Stock.prenda_id)
        .all()
    )
    return {prenda_id: int(quantity or 0) for prenda_id, quantity in rows}


def _set_totals(set_ids) -> dict[int, int]:
    """Mínimo de las piezas propias de cada conjunto, en una sola consulta (RF-3, RNF-4).

    Une pieza_conjunto → prenda → carpeta → marca y suma el stock de cada pieza:
    las piezas de terceros no entran y las archivadas sí cuentan.
    """
    if not set_ids:
        return {}
    rows = (
        db.session.query(
            SetPiece.conjunto_id,
            SetPiece.pieza_id,
            Brand.type,
            db.func.coalesce(db.func.sum(Stock.cantidad), 0),
        )
        .join(Garment, Garment.id == SetPiece.pieza_id)
        .join(Folder, Folder.id == Garment.folder_id)
        .join(Brand, Brand.id == Folder.brand_id)
        .outerjoin(Stock, Stock.prenda_id == Garment.id)
        .filter(SetPiece.conjunto_id.in_(set_ids))
        .group_by(SetPiece.conjunto_id, SetPiece.pieza_id, Brand.type)
        .all()
    )
    piece_totals: dict[int, list[int]] = {}
    for conjunto_id, _piece_id, brand_type, quantity in rows:
        if brand_type == "propia":
            piece_totals.setdefault(conjunto_id, []).append(int(quantity))
    return {
        conjunto_id: stock.set_total(totals)
        for conjunto_id, totals in piece_totals.items()
    }


def _brand_types_for_folders(folder_ids) -> dict[int, str]:
    """Tipo de marca de cada carpeta en una sola consulta (RNF-4)."""
    if not folder_ids:
        return {}
    rows = (
        db.session.query(Folder.id, Brand.type)
        .join(Brand, Brand.id == Folder.brand_id)
        .filter(Folder.id.in_(folder_ids))
        .all()
    )
    return {folder_id: brand_type for folder_id, brand_type in rows}


def _state_summary(brand_type, total_quantity) -> dict:
    """Resumen uniforme: en terceros siempre «Ficha técnica» (RF-1, RF-23, RF-25)."""
    if brand_type != "propia":
        current = "ficha_tecnica"
        return {
            "total": 0,
            "state": current,
            "label": stock.STATE_LABELS[current],
        }
    return stock.summary(total_quantity)


def _stock_summaries(garments, brand_types=None) -> dict[int, dict | None]:
    """Resumen de stock de una página de prendas en bloque, sin N+1 (RNF-4).

    Recibe las prendas y conjuntos ya cargados y devuelve `{id: resumen | None}`.
    Los conjuntos usan el mínimo de sus piezas propias y quedan en `None` cuando
    no corresponde mostrar estado (RF-3, RF-4).
    """
    brand_types = dict(brand_types or {})
    missing = {garment.folder_id for garment in garments} - set(brand_types)
    if missing:
        brand_types.update(_brand_types_for_folders(missing))

    prenda_ids = [garment.id for garment in garments if garment.kind == "prenda"]
    set_ids = [garment.id for garment in garments if garment.kind == "conjunto"]
    totals = _stock_totals(prenda_ids)
    set_totals = _set_totals(set_ids)

    summaries: dict[int, dict | None] = {}
    for garment in garments:
        brand_type = brand_types.get(garment.folder_id)
        if garment.kind == "conjunto":
            computed = set_totals.get(garment.id)
            summaries[garment.id] = (
                stock.summary(computed)
                if brand_type == "propia" and computed is not None
                else None
            )
        else:
            summaries[garment.id] = _state_summary(
                brand_type, totals.get(garment.id, 0)
            )
    return summaries


def _stock_json(garment: Garment, brand: Brand):
    """Stock de la ficha: completo en prendas propias y sin filas en terceros (RF-1, RF-20)."""
    if garment.kind == "conjunto":
        summary = _stock_summaries(
            [garment], {garment.folder_id: brand.type}
        )[garment.id]
        if summary is None:
            return None
        return {**summary, "rows": [], "editable": False}
    if brand.type != "propia":
        return {
            "rows": [],
            "editable": False,
            **_state_summary(brand.type, 0),
        }
    rows = _stock_rows(garment.id)
    return {
        "rows": _stock_rows_json(rows),
        "editable": True,
        **_stock_summary(rows),
    }


def _garment_json(
    garment: Garment, talles=None, photos_=None, variants=None, pieces=None
) -> dict:
    return {
        "id": garment.id,
        "name": garment.name,
        "kind": garment.kind,
        "description": garment.description,
        "fabric": garment.fabric,
        "folder_id": garment.folder_id,
        "archived": garment.archived,
        "size_mode": garment.size_mode or "numeric",
        "talles": list(talles or []),
        "photos": [_photo_json(photo) for photo in (photos_ or [])],
        "variants": list(variants or []),
        "pieces": list(pieces or []),
    }


def _garment_counts(garment: Garment) -> dict:
    """Variantes, fotos y stock que se borran con la prenda (RF-29, RF-35).

    En una marca de terceros las variantes guardadas no suman al conteo, pero
    sus fotos sí, porque se borran igual (RF-26, RF-35).
    """
    stored_variants = _garment_variants(garment.id)
    photos_ = _garment_photos(garment.id) + _photos_for_variants(
        [variant.id for variant in stored_variants]
    )
    own = _garment_brand_type(garment) == "propia"
    return {
        "variants": len(stored_variants) if own else 0,
        "photos": len(photos_),
        "stock": _stock_total_for_garment(garment.id) if own else 0,
    }


def _variant_counts(variant: Variant) -> dict:
    """Unidades de esa variante (sin «Sin variante») y su foto (RF-27)."""
    rows = _stock_rows_json(_stock_rows(variant.garment_id))
    return {
        "stock": stock.loss_for_variant(rows, variant.id),
        "photos": len(_photos_for_variants([variant.id])),
    }


def _folder_garments_page(folder_id, page, per_page=FOLDER_PAGE_SIZE):
    """Una página de prendas no archivadas y el total, sin N+1."""
    if folder_id is None:
        return [], 0
    query = Garment.query.filter_by(folder_id=folder_id, archived=False)
    total = query.count()
    garments = (
        query.order_by(Garment.name_key, Garment.id)
        .offset((page - 1) * per_page)
        .limit(per_page)
        .all()
    )
    return garments, total


def _page_number() -> int:
    """Página pedida por `?page=`; si no es válida, se usa la primera."""
    raw = request.args.get("page")
    if raw is None:
        return 1
    try:
        page = int(raw)
    except (TypeError, ValueError):
        return 1
    return page if page >= 1 else 1


def _pagination_json(page, total, per_page=FOLDER_PAGE_SIZE) -> dict:
    has_more = page * per_page < total
    return {
        "page": page,
        "per_page": per_page,
        "total": total,
        "has_more": has_more,
        "next_page": page + 1 if has_more else None,
    }


def _search_int_values(name):
    """Valores enteros de un parámetro repetido; `None` si alguno no lo es."""
    values = []
    for raw in request.args.getlist(name):
        try:
            values.append(int(raw))
        except (TypeError, ValueError):
            return None
    return values


def _search_filters():
    """Lee texto y filtros de la URL con `getlist`; devuelve `(filtros, error)`.

    Los parámetros repetidos se suman dentro de cada filtro. Un valor con coma
    es un valor válido y no se parte. Los ids inexistentes no son error: el
    servicio devuelve una lista vacía (RF-17).
    """
    filters = {"q": request.args.get("q")}

    for parameter, key in (
        ("brand", "brands"),
        ("folder", "folders"),
    ):
        values = _search_int_values(parameter)
        if values is None:
            return None, errors.SEARCH_INVALID_FILTER
        filters[key] = values

    sizes_values = []
    for raw in request.args.getlist("size"):
        if raw.strip().lower() == search.UNIQUE_SIZE:
            sizes_values.append(search.UNIQUE_SIZE)
            continue
        try:
            sizes_values.append(int(raw))
        except (TypeError, ValueError):
            return None, errors.SEARCH_INVALID_FILTER
    filters["sizes"] = sizes_values

    brand_types = request.args.getlist("brand_type")
    if any(value not in BRAND_TYPES for value in brand_types):
        return None, errors.SEARCH_INVALID_BRAND_TYPE
    filters["brand_types"] = brand_types

    filters["variants"] = request.args.getlist("variant")

    states = request.args.getlist("state")
    if any(value not in search.FILTER_STATES for value in states):
        return None, errors.SEARCH_INVALID_STATE
    filters["states"] = states

    return filters, None


def _search_photo(photo, garment_name) -> dict:
    """Miniatura de la primera foto, con su texto alternativo (RF-21)."""
    return {
        "url": f"/uploads/{photo.filename}",
        "alt": f"Foto de {garment_name}",
    }


def _garment_text(raw) -> str:
    """Descripción o tela tal cual se escribió; vacía si no es texto."""
    return raw if isinstance(raw, str) else ""


def _has_size_values(raw) -> bool:
    """Indica si el pedido trae al menos un talle, sin validarlo todavía."""
    if raw is None:
        return False
    if isinstance(raw, str):
        return raw.strip() != ""
    if isinstance(raw, (list, tuple)):
        return len(raw) > 0
    return True


def _deletion_order(root_ids, folders) -> list[int]:
    """Ids de las carpetas a borrar, de la raíz a las hojas."""
    children = _children_map(folders)
    order = []
    for root_id in root_ids:
        order.append(root_id)
        order.extend(tree.subtree_ids(root_id, children))
    return order


def _is_confirmed(value) -> bool:
    if not isinstance(value, str):
        return False
    return value.strip().lower() in {"1", "true", "si", "sí", "yes"}


def _uploaded_photo():
    """Primer archivo de la subida, sin atarse al nombre del campo del formulario."""
    for field in ("file", "photo", "image"):
        upload = request.files.get(field)
        if upload is not None and upload.filename:
            return upload
    return None


def _request_payload() -> dict:
    payload = request.get_json(silent=True)
    return payload if isinstance(payload, dict) else {}


def _field_present(field) -> bool:
    """Indica si el campo vino en el JSON o en el formulario multipart."""
    if request.mimetype == "multipart/form-data":
        return field in request.form
    return field in _request_payload()


def _field_value(field):
    if request.mimetype == "multipart/form-data":
        return request.form.get(field)
    return _request_payload().get(field)


def _request_int(field):
    """Campo numérico del JSON o del formulario; `None` si no es un entero."""
    value = _field_value(field)
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.strip().isdigit():
        return int(value.strip())
    return None


def _request_piece_ids() -> list[int]:
    """Ids de piezas del JSON o del formulario multipart, en orden."""
    if request.mimetype == "multipart/form-data":
        raw_values = request.form.getlist("piece_ids")
    else:
        raw = _request_payload().get("piece_ids", [])
        raw_values = raw if isinstance(raw, list) else [raw]

    piece_ids = []
    for value in raw_values:
        if isinstance(value, bool):
            continue
        if isinstance(value, int):
            piece_ids.append(value)
        elif isinstance(value, str) and value.strip().isdigit():
            piece_ids.append(int(value.strip()))
    return piece_ids


def _uploaded_photos() -> list:
    """Todos los archivos de la subida, sin atarse al nombre del campo."""
    for field in ("files", "photos", "file"):
        uploads = [
            upload
            for upload in request.files.getlist(field)
            if upload is not None and upload.filename
        ]
        if uploads:
            return uploads
    return []


def _empty_sets_after_removing_pieces(garment_ids) -> list[dict]:
    """Conjuntos que se quedan sin piezas al borrar esas prendas (RF-48, RF-49)."""
    ids = set(garment_ids)
    if not ids:
        return []

    links = SetPiece.query.filter(SetPiece.pieza_id.in_(ids)).all()
    affected = {
        link.conjunto_id for link in links if link.conjunto_id not in ids
    }
    if not affected:
        return []

    remaining = {}
    for link in SetPiece.query.filter(SetPiece.conjunto_id.in_(affected)).all():
        if link.pieza_id not in ids:
            remaining[link.conjunto_id] = remaining.get(link.conjunto_id, 0) + 1

    empty_ids = [set_id for set_id in affected if remaining.get(set_id, 0) == 0]
    if not empty_ids:
        return []
    rows = (
        Garment.query.filter(Garment.id.in_(empty_ids))
        .order_by(Garment.name_key, Garment.id)
        .all()
    )
    return [{"id": garment.id, "name": garment.name} for garment in rows]


def _delete_piece_links(garment_ids) -> None:
    """Borra los enlaces de un conjunto o de una prenda que se elimina (RF-47, RF-49)."""
    if not garment_ids:
        return
    SetPiece.query.filter(
        or_(
            SetPiece.conjunto_id.in_(garment_ids),
            SetPiece.pieza_id.in_(garment_ids),
        )
    ).delete(synchronize_session=False)


def _store_uploaded_photo():
    """Comprime la subida a uploads/; devuelve `(filename, destino, error)`."""
    upload = _uploaded_photo()
    if upload is None:
        return None, None, None

    filename = images.new_filename()
    destination = Path(current_app.config["UPLOAD_FOLDER"]) / filename
    try:
        upload.stream.seek(0)
        images.compress(upload.stream, destination)
    except images.InvalidImage:
        return None, None, errors.INVALID_IMAGE
    return filename, destination, None


def _migrate_schema():
    """Agrega `prenda.size_mode` a las bases creadas antes de T14 (RNF-3).

    `create_all` crea tablas que faltan, pero no agrega columnas a una tabla
    existente. La migración es idempotente y se ejecuta antes de cualquier
    consulta; si el `ALTER` falla, el arranque falla entero en vez de dejar la
    app a medio camino.
    """
    with db.engine.begin() as connection:
        columns = {
            row[1]
            for row in connection.execute(text("PRAGMA table_info(prenda)"))
        }
        if not columns or "size_mode" in columns:
            return
        connection.execute(
            text(
                "ALTER TABLE prenda ADD COLUMN size_mode VARCHAR(10) "
                "NOT NULL DEFAULT 'numeric'"
            )
        )


def _init_auth_state():
    """Mantiene coherentes la huella de la contraseña y las sesiones (RF-16).

    Con contraseña: crea la huella si falta (descartando sesiones huérfanas),
    borra todas las sesiones si cambió y las conserva si coincide. Sin
    contraseña: descarta sesiones y huella. Debe correr tras `create_all`.
    """
    password = current_app.config.get("AUTH_PASSWORD")
    state = db.session.get(AuthState, 1)
    if auth.is_password_mode(password):
        fingerprint = auth.password_fingerprint(password)
        if state is None:
            AuthSession.query.delete()
            db.session.add(AuthState(id=1, password_fingerprint=fingerprint))
            db.session.commit()
        elif state.password_fingerprint != fingerprint:
            AuthSession.query.delete()
            state.password_fingerprint = fingerprint
            db.session.commit()
        return

    AuthSession.query.delete()
    if state is not None:
        db.session.delete(state)
    db.session.commit()


def create_app(config=None):
    """Crea la app Flask con la base, la carpeta de subidas y el frontend."""
    explicit = dict(config or {})
    overrides = {
        key: explicit[key]
        for key in ("AUTH_PASSWORD", "AUTH_PRODUCTION", "AUTH_IP_HEADER")
        if key in explicit
    }
    settings = auth_settings(overrides=overrides)
    if settings["production"] and not auth.is_password_mode(settings["password"]):
        raise RuntimeError(
            "Error de configuración: en modo producción la variable de entorno "
            "TALLER_PASSWORD es obligatoria y no puede estar vacía."
        )

    app = Flask(__name__, static_folder=str(FRONTEND_DIR), static_url_path="")
    # El MIME del manifest no depende del registro del sistema operativo.
    mimetypes.add_type("application/manifest+json", ".webmanifest")
    app.config.from_object(Config)
    app.config.update(explicit)
    app.config["AUTH_PASSWORD"] = settings["password"]
    app.config["AUTH_PRODUCTION"] = settings["production"]
    app.config["AUTH_IP_HEADER"] = settings["ip_header"]

    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)

    db.init_app(app)
    with app.app_context():
        # Migración explícita antes de consultar el modelo y, después, las
        # tablas que falten. Ninguna de las dos borra datos existentes.
        _migrate_schema()
        db.create_all()
        _init_auth_state()

    @app.errorhandler(405)
    def api_method_not_allowed(error):
        """Una ruta de la API que no existe responde 404 aunque el método no coincida."""
        if request.path.startswith("/api/"):
            return (
                jsonify(
                    {
                        "error": {
                            "code": "NOT_FOUND",
                            "message": "no se encontró la ruta",
                        }
                    }
                ),
                404,
            )
        return error

    app.extensions["auth_attempts"] = {}

    def _now():
        clock = app.config.get("AUTH_CLOCK") or time.time
        return clock()

    def _from_epoch(epoch):
        return datetime.fromtimestamp(epoch, tz=timezone.utc)

    def _as_utc(value):
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc)

    def _lookup_session(now):
        token = request.cookies.get(SESSION_COOKIE)
        if not token:
            return None, None
        row = AuthSession.query.filter_by(
            token_hash=auth.token_hash(token)
        ).first()
        if row is None:
            return None, None
        expires_at = _as_utc(row.expires_at).timestamp()
        if not auth.session_is_valid(expires_at, now):
            return None, row
        return row, None

    def _renew_session(session_row, now):
        session_row.expires_at = _from_epoch(auth.renewed_expiry(now))
        db.session.commit()

    def _drop_session(session_row):
        db.session.delete(session_row)
        db.session.commit()

    def _client_ip():
        configured = app.config.get("AUTH_IP_HEADER")
        header_value = None
        if configured:
            header_value = request.headers.get(configured)
        return auth.client_ip(request.remote_addr, configured, header_value)

    def _is_public_static():
        if request.method not in {"GET", "HEAD"} or request.endpoint != "static":
            return False
        filename = (request.view_args or {}).get("filename")
        if not filename:
            return False
        path = safe_join(str(FRONTEND_DIR), filename)
        return path is not None and Path(path).is_file()

    def _session_cookie(response, token):
        response.set_cookie(
            SESSION_COOKIE,
            token,
            max_age=auth.SESSION_DURATION,
            path="/",
            httponly=True,
            samesite="Lax",
            secure=bool(app.config.get("AUTH_PRODUCTION")),
        )

    def _clear_session_cookie(response):
        response.delete_cookie(
            SESSION_COOKIE,
            path="/",
            httponly=True,
            samesite="Lax",
            secure=bool(app.config.get("AUTH_PRODUCTION")),
        )

    @app.before_request
    def require_auth():
        method = request.method.upper()
        path = request.path

        if method in UNSAFE_METHODS and path.startswith("/api/"):
            origin = request.headers.get("Origin")
            if not auth.same_origin(origin, request.host):
                return _error_response(errors.FORBIDDEN_ORIGIN)

        password = app.config.get("AUTH_PASSWORD")
        if not auth.is_password_mode(password):
            return None

        if method == "POST" and path == "/api/auth/login":
            return None
        if method == "GET" and path == "/api/auth/status":
            return None
        if _is_public_static():
            return None

        now = _now()
        if method in {"GET", "HEAD"} and path == "/":
            row, expired = _lookup_session(now)
            if row is not None:
                _renew_session(row, now)
                g.auth_renewed_token = request.cookies.get(SESSION_COOKIE)
            elif expired is not None:
                _drop_session(expired)
            return None

        row, expired = _lookup_session(now)
        if row is None:
            if expired is not None:
                _drop_session(expired)
            return _error_response(errors.UNAUTHORIZED)
        if not (method == "POST" and path == "/api/auth/logout"):
            _renew_session(row, now)
            g.auth_renewed_token = request.cookies.get(SESSION_COOKIE)
        g.auth_session = row
        return None

    @app.after_request
    def add_no_store(response):
        if request.path.startswith("/api/") or request.path.startswith("/uploads/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.after_request
    def add_service_worker_no_cache(response):
        if request.path == "/sw.js":
            response.headers["Cache-Control"] = "no-cache"
        return response

    @app.after_request
    def refresh_session_cookie(response):
        """Reemite la cookie al renovar el plazo para que el navegador no la borre a los 30 días."""
        token = getattr(g, "auth_renewed_token", None)
        if token and response.status_code not in {401, 403, 429}:
            _session_cookie(response, token)
        return response

    @app.get("/api/auth/status")
    def auth_status():
        password = app.config.get("AUTH_PASSWORD")
        if not auth.is_password_mode(password):
            return jsonify({"password_required": False, "authenticated": True})
        now = _now()
        row, _expired = _lookup_session(now)
        return jsonify(
            {
                "password_required": True,
                "authenticated": row is not None,
            }
        )

    @app.post("/api/auth/login")
    def login():
        password = app.config.get("AUTH_PASSWORD")
        if not auth.is_password_mode(password):
            return jsonify({"authenticated": True})

        now = _now()
        ip = _client_ip()
        attempts = app.extensions["auth_attempts"]
        remaining = auth.wait_remaining(attempts, ip, now)
        if remaining > 0:
            return (
                jsonify(
                    {
                        "error": {
                            "code": errors.LOGIN_WAIT.code,
                            "message": auth.wait_message(remaining),
                        },
                        "seconds": remaining,
                    }
                ),
                errors.LOGIN_WAIT.status,
            )
        auth.clear_expired_wait(attempts, ip, now)

        payload = request.get_json(silent=True)
        provided = payload.get("password") if isinstance(payload, dict) else None
        if not isinstance(provided, str) or provided == "":
            return _error_response(errors.INVALID_PASSWORD)
        if not auth.check_password(provided, password):
            auth.record_failure(attempts, ip, now)
            return _error_response(errors.INVALID_PASSWORD)

        auth.record_success(attempts, ip)
        token = auth.new_token()
        db.session.add(
            AuthSession(
                token_hash=auth.token_hash(token),
                created_at=_from_epoch(now),
                expires_at=_from_epoch(auth.session_expiry(now)),
            )
        )
        db.session.commit()
        response = jsonify({"authenticated": True})
        _session_cookie(response, token)
        return response

    @app.post("/api/auth/logout")
    def logout():
        password = app.config.get("AUTH_PASSWORD")
        if not auth.is_password_mode(password):
            return jsonify({"logged_out": True})
        session_row = getattr(g, "auth_session", None)
        if session_row is not None:
            db.session.delete(session_row)
            db.session.commit()
        response = jsonify({"logged_out": True})
        _clear_session_cookie(response)
        return response

    @app.get("/")
    def index():
        return send_from_directory(FRONTEND_DIR, "index.html")

    @app.get("/api/brands")
    def list_brands():
        brands = Brand.query.order_by(Brand.id).all()
        return jsonify({"brands": [_brand_json(brand) for brand in brands]})

    @app.post("/api/brands")
    def create_brand():
        payload = request.get_json(silent=True) or {}
        brand_type = payload.get("type")
        if brand_type not in BRAND_TYPES:
            return _error_response(errors.INVALID_BRAND_TYPE)

        existing_keys = {key for (key,) in db.session.query(Brand.name_key).all()}
        result = names.validate(
            payload.get("name"),
            existing_keys=existing_keys,
            duplicate_error=errors.BRAND_DUPLICATE,
        )
        if isinstance(result, errors.Error):
            return _error_response(result)

        name, key = result
        brand = Brand(name=name, name_key=key, type=brand_type)
        db.session.add(brand)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return _error_response(errors.BRAND_DUPLICATE)
        return jsonify({"brand": _brand_json(brand)}), 201

    @app.patch("/api/brands/<int:brand_id>")
    def rename_brand(brand_id):
        brand = db.session.get(Brand, brand_id)
        if brand is None:
            return _error_response(errors.BRAND_NOT_FOUND)

        payload = request.get_json(silent=True) or {}
        existing_keys = {
            key
            for (key,) in db.session.query(Brand.name_key)
            .filter(Brand.id != brand.id)
            .all()
        }
        result = names.validate(
            payload.get("name"),
            existing_keys=existing_keys,
            allow_self_key=brand.name_key,
            duplicate_error=errors.BRAND_DUPLICATE,
        )
        if isinstance(result, errors.Error):
            return _error_response(result)

        brand.name, brand.name_key = result
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return _error_response(errors.BRAND_DUPLICATE)
        return jsonify({"brand": _brand_json(brand)})

    @app.get("/api/brands/<int:brand_id>/deletion-preview")
    def preview_brand_deletion(brand_id):
        brand = db.session.get(Brand, brand_id)
        if brand is None:
            return _error_response(errors.BRAND_NOT_FOUND)
        return jsonify({"counts": _brand_counts(brand)})

    @app.delete("/api/brands/<int:brand_id>")
    def delete_brand(brand_id):
        brand = db.session.get(Brand, brand_id)
        if brand is None:
            return _error_response(errors.BRAND_NOT_FOUND)

        counts = _brand_counts(brand)
        if not _is_confirmed(request.args.get("confirm")):
            return _error_response(errors.CONFIRMATION_REQUIRED, counts=counts)

        folders = _brand_folders(brand.id)
        emptied_sets, failed_files = _delete_garments(
            _garments_in_folders([folder.id for folder in folders])
        )
        roots = [folder.id for folder in folders if folder.parent_id is None]
        by_id = {folder.id: folder for folder in folders}
        for folder_id in reversed(_deletion_order(roots, folders)):
            db.session.delete(by_id[folder_id])
        db.session.delete(brand)
        db.session.commit()
        payload = {"deleted": True}
        if emptied_sets:
            payload["emptied_sets"] = emptied_sets
        if failed_files:
            payload["photo_file_errors"] = failed_files
        return jsonify(payload)

    @app.get("/api/brands/<int:brand_id>/folders")
    def open_brand_folders(brand_id):
        brand = db.session.get(Brand, brand_id)
        if brand is None:
            return _error_response(errors.BRAND_NOT_FOUND)

        folders = _brand_folders(brand.id)
        roots = [folder for folder in folders if folder.parent_id is None]
        return jsonify(
            {
                "folder": None,
                "brand": _brand_json(brand),
                "path": [brand.name],
                "subfolders": [
                    _folder_json(folder)
                    for folder in sorted(roots, key=lambda folder: folder.name_key)
                ],
                "garments": [],
                "all_folders": [_folder_json(folder) for folder in folders],
            }
        )

    @app.post("/api/folders")
    def create_folder():
        payload = request.get_json(silent=True) or {}
        parent_id = payload.get("parent_id")

        if parent_id is not None:
            if not isinstance(parent_id, int):
                return _error_response(errors.FOLDER_NOT_FOUND)
            parent = db.session.get(Folder, parent_id)
            if parent is None:
                return _error_response(errors.FOLDER_NOT_FOUND)
            brand_id = parent.brand_id
        else:
            brand_id = payload.get("brand_id")
            if not isinstance(brand_id, int):
                return _error_response(errors.FOLDER_BRAND_REQUIRED)
            if db.session.get(Brand, brand_id) is None:
                return _error_response(errors.BRAND_NOT_FOUND)

        existing_keys = {
            folder.name_key
            for folder in Folder.query.filter_by(
                brand_id=brand_id, parent_id=parent_id
            ).all()
        }
        result = names.validate(
            payload.get("name"),
            existing_keys=existing_keys,
            duplicate_error=errors.FOLDER_DUPLICATE,
        )
        if isinstance(result, errors.Error):
            return _error_response(result)

        name, key = result
        folder = Folder(
            name=name, name_key=key, brand_id=brand_id, parent_id=parent_id
        )
        db.session.add(folder)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return _error_response(errors.FOLDER_DUPLICATE)
        return jsonify({"folder": _folder_json(folder)}), 201

    @app.patch("/api/folders/<int:folder_id>")
    def update_folder(folder_id):
        folder = db.session.get(Folder, folder_id)
        if folder is None:
            return _error_response(errors.FOLDER_NOT_FOUND)

        payload = request.get_json(silent=True) or {}
        folders = _brand_folders(folder.brand_id)
        parent_map = _folder_map(folders)

        target_parent_id = folder.parent_id
        moving = False
        if "parent_id" in payload:
            target_parent_id = payload["parent_id"]
            moving = target_parent_id != folder.parent_id
            if target_parent_id is not None:
                if not isinstance(target_parent_id, int):
                    return _error_response(errors.FOLDER_NOT_FOUND)
                parent = db.session.get(Folder, target_parent_id)
                if parent is None:
                    return _error_response(errors.FOLDER_NOT_FOUND)
                if parent.brand_id != folder.brand_id:
                    return _error_response(errors.FOLDER_OTHER_BRAND)
            if tree.would_create_cycle(folder.id, target_parent_id, parent_map):
                return _error_response(errors.FOLDER_CYCLE)

        siblings = [
            sibling
            for sibling in folders
            if sibling.parent_id == target_parent_id and sibling.id != folder.id
        ]
        sibling_keys = {sibling.name_key for sibling in siblings}
        duplicate_error = (
            errors.FOLDER_DESTINATION_OCCUPIED
            if moving
            else errors.FOLDER_DUPLICATE
        )

        name, key = folder.name, folder.name_key
        if "name" in payload:
            result = names.validate(
                payload.get("name"),
                existing_keys=sibling_keys,
                duplicate_error=duplicate_error,
            )
            if isinstance(result, errors.Error):
                return _error_response(result)
            name, key = result
        elif key in sibling_keys:
            return _error_response(duplicate_error)

        folder.name = name
        folder.name_key = key
        folder.parent_id = target_parent_id
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return _error_response(duplicate_error)
        return jsonify({"folder": _folder_json(folder)})

    @app.get("/api/folders/<int:folder_id>")
    def open_folder(folder_id):
        folder = db.session.get(Folder, folder_id)
        if folder is None:
            return _error_response(errors.FOLDER_NOT_FOUND)

        brand = db.session.get(Brand, folder.brand_id)
        folders = _brand_folders(folder.brand_id)
        subfolders = [
            child for child in folders if child.parent_id == folder.id
        ]
        page = _page_number()
        garments, total = _folder_garments_page(folder.id, page)
        with_photos = request.args.get("with_photos") in {"1", "true", "yes"}
        photo_map = (
            _first_garment_photo_map([garment.id for garment in garments])
            if with_photos
            else {}
        )
        stock_map = _stock_summaries(garments, {folder.id: brand.type})
        garment_items = []
        for garment in garments:
            item = _garment_summary(garment)
            if with_photos:
                photo = photo_map.get(garment.id)
                item["photo"] = _photo_json(photo) if photo is not None else None
            item["stock"] = stock_map.get(garment.id)
            garment_items.append(item)

        return jsonify(
            {
                "folder": _folder_json(folder),
                "brand": _brand_json(brand),
                "path": tree.path_labels(
                    folder.id, _folder_map(folders), {brand.id: brand.name}
                ),
                "subfolders": [
                    _folder_json(child)
                    for child in sorted(
                        subfolders, key=lambda child: child.name_key
                    )
                ],
                "garments": garment_items,
                "pagination": _pagination_json(page, total),
                "all_folders": [_folder_json(child) for child in folders],
            }
        )

    @app.get("/api/folders/<int:folder_id>/deletion-preview")
    def preview_folder_deletion(folder_id):
        folder = db.session.get(Folder, folder_id)
        if folder is None:
            return _error_response(errors.FOLDER_NOT_FOUND)
        return jsonify({"counts": _folder_counts(folder)})

    @app.delete("/api/folders/<int:folder_id>")
    def delete_folder(folder_id):
        folder = db.session.get(Folder, folder_id)
        if folder is None:
            return _error_response(errors.FOLDER_NOT_FOUND)

        counts = _folder_counts(folder)
        if not _is_confirmed(request.args.get("confirm")):
            return _error_response(errors.CONFIRMATION_REQUIRED, counts=counts)

        folders = _brand_folders(folder.brand_id)
        affected = [folder.id, *tree.subtree_ids(folder.id, _children_map(folders))]
        emptied_sets, failed_files = _delete_garments(
            _garments_in_folders(affected)
        )
        by_id = {item.id: item for item in folders}
        for item_id in reversed(_deletion_order([folder.id], folders)):
            db.session.delete(by_id[item_id])
        db.session.commit()
        payload = {"deleted": True}
        if emptied_sets:
            payload["emptied_sets"] = emptied_sets
        if failed_files:
            payload["photo_file_errors"] = failed_files
        return jsonify(payload)

    @app.post("/api/garments")
    def create_garment():
        payload = request.get_json(silent=True) or {}
        kind = payload.get("kind", "prenda")
        if kind != "prenda":
            return _error_response(errors.INVALID_GARMENT_KIND)

        folder_id = payload.get("folder_id")
        if not isinstance(folder_id, int) or isinstance(folder_id, bool):
            return _error_response(errors.GARMENT_FOLDER_REQUIRED)
        if db.session.get(Folder, folder_id) is None:
            return _error_response(errors.FOLDER_NOT_FOUND)

        result = names.validate(payload.get("name"))
        if isinstance(result, errors.Error):
            return _error_response(result)
        name, key = result

        size_mode = sizes.normalize_mode(payload.get("size_mode"))
        if isinstance(size_mode, errors.Error):
            return _error_response(size_mode)
        raw_talles = payload.get("talles", payload.get("sizes", []))
        if size_mode == "unique" and _has_size_values(raw_talles):
            return _error_response(errors.SIZES_ON_UNIQUE)

        talles = sizes.normalize(raw_talles)
        if isinstance(talles, errors.Error):
            return _error_response(talles)

        garment = Garment(
            name=name,
            name_key=key,
            kind="prenda",
            description=_garment_text(payload.get("description")),
            fabric=_garment_text(payload.get("fabric")),
            folder_id=folder_id,
            archived=False,
            size_mode=size_mode,
        )
        db.session.add(garment)
        db.session.flush()
        for value in talles:
            db.session.add(Size(garment_id=garment.id, value=value))
        db.session.commit()
        return jsonify({"garment": _garment_json(garment, talles)}), 201

    def _garment_or_none(garment_id):
        garment = db.session.get(Garment, garment_id)
        if garment is None:
            return None, _error_response(errors.GARMENT_NOT_FOUND)
        return garment, None

    def _set_or_none(set_id):
        conjunto = db.session.get(Garment, set_id)
        if conjunto is None or conjunto.kind != "conjunto":
            return None, _error_response(errors.SET_NOT_FOUND)
        return conjunto, None

    @app.post("/api/sets")
    def create_set():
        if _field_present("talles") or _field_present("sizes"):
            return _error_response(errors.SET_TALLES)
        if _field_present("size_mode"):
            return _error_response(errors.SET_SIZE_MODE)
        if _field_present("variants"):
            return _error_response(errors.SET_VARIANTS)

        folder_id = _request_int("folder_id")
        if folder_id is None:
            return _error_response(errors.GARMENT_FOLDER_REQUIRED)
        folder = db.session.get(Folder, folder_id)
        if folder is None:
            return _error_response(errors.FOLDER_NOT_FOUND)
        target_brand = db.session.get(Brand, folder.brand_id)
        brand_type = target_brand.type if target_brand is not None else None

        result = names.validate(_field_value("name"))
        if isinstance(result, errors.Error):
            return _error_response(result)
        name, key = result

        piece_ids = _request_piece_ids()
        if len(set(piece_ids)) != len(piece_ids):
            return _error_response(errors.SET_PIECE_DUPLICATE)

        uploads = _uploaded_photos()
        if len(uploads) > photos.MAX_PHOTOS:
            return _error_response(errors.PHOTO_LIMIT)

        pieces_by_id = {
            garment.id: garment
            for garment in Garment.query.filter(Garment.id.in_(piece_ids)).all()
        }
        pieces = []
        piece_types = []
        for piece_id in piece_ids:
            pieza = pieces_by_id.get(piece_id)
            if pieza is None:
                return _error_response(errors.GARMENT_NOT_FOUND)
            pieza_type = _garment_brand_type(pieza)
            link_error = sets.can_link(
                {"kind": "conjunto", "archived": False, "brand_type": brand_type},
                {
                    "kind": pieza.kind,
                    "archived": pieza.archived,
                    "brand_type": pieza_type,
                },
            )
            if link_error is not None:
                return _error_response(link_error)
            pieces.append(pieza)
            piece_types.append(pieza_type)

        create_error = sets.create_error(brand_type, piece_types)
        if create_error is not None:
            return _error_response(create_error)

        stored = []
        try:
            for upload in uploads:
                filename = images.new_filename()
                destination = Path(app.config["UPLOAD_FOLDER"]) / filename
                upload.stream.seek(0)
                images.compress(upload.stream, destination)
                stored.append((filename, destination))
        except images.InvalidImage:
            for _, destination in stored:
                destination.unlink(missing_ok=True)
            return _error_response(errors.INVALID_IMAGE)

        conjunto = Garment(
            name=name,
            name_key=key,
            kind="conjunto",
            description=_garment_text(_field_value("description")),
            fabric="",
            folder_id=folder_id,
            archived=False,
        )
        db.session.add(conjunto)
        db.session.flush()
        for position, pieza in enumerate(pieces, start=1):
            db.session.add(
                SetPiece(
                    conjunto_id=conjunto.id,
                    pieza_id=pieza.id,
                    position=position,
                )
            )
        photo_rows = []
        for position, (filename, _) in enumerate(stored, start=1):
            photo = Photo(
                garment_id=conjunto.id,
                variant_id=None,
                filename=filename,
                position=position,
            )
            db.session.add(photo)
            photo_rows.append(photo)
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            for _, destination in stored:
                destination.unlink(missing_ok=True)
            raise
        return (
            jsonify(
                {
                    "set": _garment_json(
                        conjunto, [], photo_rows, [], _set_pieces_json(conjunto.id)
                    )
                }
            ),
            201,
        )

    @app.get("/api/garments/<int:garment_id>")
    def open_garment(garment_id):
        garment, error = _garment_or_none(garment_id)
        if error is not None:
            return error

        folder = db.session.get(Folder, garment.folder_id)
        brand = db.session.get(Brand, folder.brand_id)
        folders = _brand_folders(folder.brand_id)
        talles = _garment_talles([garment.id]).get(garment.id, [])
        photos_ = _garment_photos(garment.id)
        pieces = _set_pieces_json(garment.id) if garment.kind == "conjunto" else []
        return jsonify(
            {
                "garment": _garment_json(
                    garment, talles, photos_, _variants_json(garment, brand), pieces
                ),
                "brand": _brand_json(brand),
                "folder": _folder_json(folder),
                "path": tree.path_labels(
                    folder.id, _folder_map(folders), {brand.id: brand.name}
                ),
                "all_folders": [_folder_json(item) for item in folders],
                "stock": _stock_json(garment, brand),
            }
        )

    @app.put("/api/garments/<int:garment_id>/stock")
    def save_stock_cell(garment_id):
        garment, error = _garment_or_none(garment_id)
        if error is not None:
            return error
        if garment.kind != "prenda":
            return _error_response(errors.STOCK_ON_SET)

        folder = db.session.get(Folder, garment.folder_id)
        brand = db.session.get(Brand, folder.brand_id)
        if brand.type != "propia":
            return _error_response(errors.STOCK_ON_THIRD_PARTY)

        payload = _request_payload()

        talle = payload.get("talle")
        talles = _garment_talles([garment.id]).get(garment.id, [])
        if isinstance(talle, bool) or not isinstance(talle, int):
            return _error_response(errors.STOCK_UNKNOWN_SIZE)
        if garment.size_mode == "unique":
            if talle != stock.UNIQUE_TALLE:
                return _error_response(errors.STOCK_UNKNOWN_SIZE)
        elif talle not in talles:
            return _error_response(errors.STOCK_UNKNOWN_SIZE)

        raw_variant_id = payload.get("variant_id")
        variant = None
        if raw_variant_id is not None:
            if isinstance(raw_variant_id, bool) or not isinstance(
                raw_variant_id, int
            ):
                return _error_response(errors.STOCK_UNKNOWN_VARIANT)
            variant = db.session.get(Variant, raw_variant_id)
            if variant is None or variant.garment_id != garment.id:
                return _error_response(errors.STOCK_UNKNOWN_VARIANT)

        quantity = stock.normalize_quantity(payload.get("cantidad"))
        if isinstance(quantity, errors.Error):
            return _error_response(quantity)

        if variant is None:
            has_variants = bool(_garment_variants(garment.id))
            row = Stock.query.filter_by(
                prenda_id=garment.id, variante_key=0, talle=talle
            ).first()
            if row is None:
                if has_variants:
                    return _error_response(errors.STOCK_NO_UNVARIANT_ROW)
                if not stock.should_create_unvariant_row(has_variants, quantity):
                    # Guardar 0 sin variantes no materializa la fila.
                    return jsonify(
                        {
                            "cell": {
                                "variant_id": None,
                                "talle": talle,
                                "cantidad": quantity,
                            },
                            "stock": _stock_summary(_stock_rows(garment.id)),
                        }
                    )
                row = Stock(
                    prenda_id=garment.id,
                    variante_id=None,
                    variante_key=0,
                    talle=talle,
                    cantidad=quantity,
                )
                db.session.add(row)
            else:
                row.cantidad = quantity
        else:
            row = Stock.query.filter_by(
                prenda_id=garment.id, variante_key=variant.id, talle=talle
            ).first()
            if row is None:
                row = Stock(
                    prenda_id=garment.id,
                    variante_id=variant.id,
                    variante_key=variant.id,
                    talle=talle,
                    cantidad=quantity,
                )
                db.session.add(row)
            else:
                row.cantidad = quantity

        db.session.commit()
        rows = _stock_rows(garment.id)
        return jsonify(
            {
                "cell": {
                    "variant_id": variant.id if variant is not None else None,
                    "talle": talle,
                    "cantidad": quantity,
                },
                "stock": _stock_summary(rows),
            }
        )

    @app.patch("/api/garments/<int:garment_id>")
    def update_garment(garment_id):
        garment, error = _garment_or_none(garment_id)
        if error is not None:
            return error

        payload = request.get_json(silent=True) or {}

        if garment.kind == "conjunto":
            if "talles" in payload or "sizes" in payload:
                return _error_response(errors.SET_TALLES)
            if "size_mode" in payload:
                return _error_response(errors.SET_SIZE_MODE)
            if "variants" in payload:
                return _error_response(errors.SET_VARIANTS)
            if "fabric" in payload:
                return _error_response(errors.SET_FABRIC)

        target_folder_id = garment.folder_id
        if "folder_id" in payload:
            target_folder_id = payload["folder_id"]
            if not isinstance(target_folder_id, int) or isinstance(
                target_folder_id, bool
            ):
                return _error_response(errors.GARMENT_FOLDER_REQUIRED)
        target_folder = db.session.get(Folder, target_folder_id)
        if target_folder is None:
            return _error_response(errors.FOLDER_NOT_FOUND)
        target_brand = db.session.get(Brand, target_folder.brand_id)

        source_type = _garment_brand_type(garment)
        target_type = target_brand.type
        if source_type != target_type:
            if garment.kind == "conjunto":
                piece_count = SetPiece.query.filter_by(
                    conjunto_id=garment.id
                ).count()
                move_error = sets.move_error(
                    "conjunto", piece_count, False, source_type, target_type
                )
            else:
                is_piece = (
                    SetPiece.query.filter_by(pieza_id=garment.id).first() is not None
                )
                move_error = sets.move_error(
                    "prenda", 0, is_piece, source_type, target_type
                )
            if move_error is not None:
                return _error_response(move_error)

            if garment.kind == "prenda":
                stored_variants = len(_garment_variants(garment.id))
                if source_type == "propia":
                    move_error = stock.move_to_third_party_error(
                        garment.kind,
                        _stock_total_for_garment(garment.id),
                        stored_variants > 0,
                    )
                else:
                    move_error = stock.move_from_third_party_error(
                        garment.kind,
                        stored_variants,
                        target_type,
                        _stock_has_rows_for_garment(garment.id),
                    )
                if move_error is not None:
                    return _error_response(move_error)

        name, key = garment.name, garment.name_key
        if "name" in payload:
            result = names.validate(payload.get("name"))
            if isinstance(result, errors.Error):
                return _error_response(result)
            name, key = result

        new_mode = garment.size_mode or "numeric"
        mode_changed = False
        if garment.kind == "prenda" and "size_mode" in payload:
            parsed_mode = sizes.normalize_mode(payload.get("size_mode"))
            if isinstance(parsed_mode, errors.Error):
                return _error_response(parsed_mode)
            new_mode = parsed_mode
            mode_changed = new_mode != (garment.size_mode or "numeric")
            if mode_changed:
                plan = stock.mode_change_plan(
                    _stock_rows_json(_stock_rows(garment.id))
                )
                if not _is_confirmed(request.args.get("confirm")):
                    return _error_response(
                        errors.CONFIRMATION_REQUIRED,
                        counts={"stock": plan["loss"]},
                    )

        talles = None
        removed_sizes = []
        if mode_changed:
            # El cambio de modo siempre deja la ficha sin talles: los del mismo
            # pedido se ignoran (RF-66).
            pass
        elif "talles" in payload or "sizes" in payload:
            raw_sizes = payload.get("talles", payload.get("sizes"))
            if new_mode == "unique":
                if _has_size_values(raw_sizes):
                    return _error_response(errors.SIZES_ON_UNIQUE)
                talles = []
            else:
                talles = sizes.normalize(raw_sizes)
                if isinstance(talles, errors.Error):
                    return _error_response(talles)
                current_sizes = _garment_talles([garment.id]).get(garment.id, [])
                removed_sizes = stock.removed_sizes(current_sizes, talles)
                loss = stock.loss_for_sizes(
                    _stock_rows_json(_stock_rows(garment.id)), removed_sizes
                )
                if loss > 0 and not _is_confirmed(request.args.get("confirm")):
                    return _error_response(
                        errors.CONFIRMATION_REQUIRED, counts={"stock": loss}
                    )

        garment.name = name
        garment.name_key = key
        garment.folder_id = target_folder_id
        if "description" in payload:
            garment.description = _garment_text(payload.get("description"))
        if "fabric" in payload:
            garment.fabric = _garment_text(payload.get("fabric"))

        if mode_changed:
            Stock.query.filter(Stock.prenda_id == garment.id).delete(
                synchronize_session=False
            )
            Size.query.filter_by(garment_id=garment.id).delete(
                synchronize_session=False
            )
            garment.size_mode = new_mode
        elif talles is not None:
            if removed_sizes:
                Stock.query.filter(
                    Stock.prenda_id == garment.id,
                    Stock.talle.in_(removed_sizes),
                ).delete(synchronize_session=False)
            Size.query.filter_by(garment_id=garment.id).delete(
                synchronize_session=False
            )
            for value in talles:
                db.session.add(Size(garment_id=garment.id, value=value))

        db.session.commit()
        current = _garment_talles([garment.id]).get(garment.id, [])
        pieces = _set_pieces_json(garment.id) if garment.kind == "conjunto" else []
        return jsonify(
            {
                "garment": _garment_json(
                    garment,
                    current,
                    variants=_variants_json(garment, target_brand),
                    pieces=pieces,
                )
            }
        )

    @app.get("/api/garments/<int:garment_id>/deletion-preview")
    def preview_garment_deletion(garment_id):
        garment, error = _garment_or_none(garment_id)
        if error is not None:
            return error
        return jsonify({"counts": _garment_counts(garment)})

    @app.delete("/api/garments/<int:garment_id>")
    def delete_garment(garment_id):
        garment, error = _garment_or_none(garment_id)
        if error is not None:
            return error

        counts = _garment_counts(garment)
        if not _is_confirmed(request.args.get("confirm")):
            return _error_response(errors.CONFIRMATION_REQUIRED, counts=counts)

        emptied_sets = _empty_sets_after_removing_pieces([garment.id])
        _delete_piece_links([garment.id])
        variants = _garment_variants(garment.id)
        variant_ids = [variant.id for variant in variants]
        photos_ = _garment_photos(garment.id) + _photos_for_variants(variant_ids)
        failed_files = _delete_photo_files(photos_)
        if photos_:
            Photo.query.filter(
                Photo.id.in_([photo.id for photo in photos_])
            ).delete(synchronize_session=False)
        Stock.query.filter_by(prenda_id=garment.id).delete(
            synchronize_session=False
        )
        if variant_ids:
            Variant.query.filter(Variant.id.in_(variant_ids)).delete(
                synchronize_session=False
            )
        Size.query.filter_by(garment_id=garment.id).delete(
            synchronize_session=False
        )
        db.session.delete(garment)
        db.session.commit()
        payload = {"deleted": True}
        if emptied_sets:
            payload["emptied_sets"] = emptied_sets
        if failed_files:
            payload["photo_file_errors"] = failed_files
        return jsonify(payload)

    @app.post("/api/garments/<int:garment_id>/archive")
    def archive_garment(garment_id):
        garment, error = _garment_or_none(garment_id)
        if error is not None:
            return error
        garment.archived = True
        db.session.commit()
        return jsonify({"garment": _garment_json(garment)})

    @app.post("/api/garments/<int:garment_id>/unarchive")
    def unarchive_garment(garment_id):
        garment, error = _garment_or_none(garment_id)
        if error is not None:
            return error
        garment.archived = False
        db.session.commit()
        return jsonify({"garment": _garment_json(garment)})

    @app.get("/api/archived")
    def list_archived():
        garments = (
            Garment.query.filter_by(archived=True)
            .order_by(Garment.name_key, Garment.id)
            .all()
        )
        stock_map = _stock_summaries(garments)
        return jsonify(
            {
                "garments": [
                    {
                        **_garment_summary(garment),
                        "path": _garment_path(garment),
                        "stock": stock_map.get(garment.id),
                    }
                    for garment in garments
                ]
            }
        )

    @app.get("/api/search")
    def search_garments():
        """Búsqueda global de Inicio con un snapshot nuevo en cada pedido.

        Hace siempre las mismas consultas planas —marcas, carpetas, prendas no
        archivadas, totales de stock, totales de conjuntos, variantes, talles y
        primeras fotos— y delega el filtrado en el servicio puro. No hay caché
        entre pedidos: una prenda creada, editada, archivada o borrada desde
        otro celular se ve en la búsqueda siguiente (RF-18, RF-28, RNF-3).
        """
        filters, error = _search_filters()
        if error is not None:
            return _error_response(error)

        brands = Brand.query.all()
        folders = Folder.query.all()
        garments = Garment.query.filter_by(archived=False).all()
        garment_ids = [garment.id for garment in garments]

        brand_type_by_id = {brand.id: brand.type for brand in brands}
        brand_types = {
            folder.id: brand_type_by_id.get(folder.brand_id)
            for folder in folders
        }
        stock_summaries = _stock_summaries(garments, brand_types)

        own_garment_ids = [
            garment.id
            for garment in garments
            if brand_types.get(garment.folder_id) == "propia"
        ]
        variants = [
            {"id": variant.id, "garment_id": variant.garment_id, "name": variant.name}
            for variant in _variants_for_garments(own_garment_ids)
        ]
        sizes = (
            [
                {"garment_id": row.garment_id, "value": row.value}
                for row in Size.query.filter(Size.garment_id.in_(garment_ids)).all()
            ]
            if garment_ids
            else []
        )
        photo_map = _first_garment_photo_map(garment_ids)
        garment_names = {garment.id: garment.name for garment in garments}
        photos = {
            garment_id: _search_photo(photo, garment_names[garment_id])
            for garment_id, photo in photo_map.items()
        }

        return jsonify(
            search.search(
                garments=[
                    {
                        "id": garment.id,
                        "name": garment.name,
                        "kind": garment.kind,
                        "description": garment.description,
                        "fabric": garment.fabric,
                        "folder_id": garment.folder_id,
                        "archived": garment.archived,
                        "size_mode": garment.size_mode or "numeric",
                    }
                    for garment in garments
                ],
                brands=[
                    {"id": brand.id, "name": brand.name, "type": brand.type}
                    for brand in brands
                ],
                folders=[
                    {
                        "id": folder.id,
                        "name": folder.name,
                        "parent_id": folder.parent_id,
                        "brand_id": folder.brand_id,
                    }
                    for folder in folders
                ],
                variants=variants,
                sizes=sizes,
                stock_summaries=stock_summaries,
                photos=photos,
                filters=filters,
            )
        )

    @app.get("/api/garments/<int:garment_id>/sets")
    def garment_sets(garment_id):
        garment, error = _garment_or_none(garment_id)
        if error is not None:
            return error

        links = (
            SetPiece.query.filter_by(pieza_id=garment.id)
            .order_by(SetPiece.id)
            .all()
        )
        set_ids = [link.conjunto_id for link in links]
        rows = (
            Garment.query.filter(Garment.id.in_(set_ids))
            .order_by(Garment.name_key, Garment.id)
            .all()
            if set_ids
            else []
        )
        return jsonify(
            {
                "sets": [
                    {"id": row.id, "name": row.name, "folder_id": row.folder_id}
                    for row in rows
                ]
            }
        )

    @app.post("/api/sets/<int:set_id>/pieces")
    def add_set_piece(set_id):
        conjunto, error = _set_or_none(set_id)
        if error is not None:
            return error

        payload = request.get_json(silent=True) or {}
        piece_id = payload.get("garment_id", payload.get("piece_id"))
        if not isinstance(piece_id, int) or isinstance(piece_id, bool):
            return _error_response(errors.GARMENT_NOT_FOUND)
        pieza = db.session.get(Garment, piece_id)
        if pieza is None:
            return _error_response(errors.GARMENT_NOT_FOUND)

        conjunto_type = _garment_brand_type(conjunto)
        pieza_type = _garment_brand_type(pieza)
        link_error = sets.can_link(
            {
                "kind": conjunto.kind,
                "archived": conjunto.archived,
                "brand_type": conjunto_type,
            },
            {"kind": pieza.kind, "archived": pieza.archived, "brand_type": pieza_type},
        )
        if link_error is not None:
            return _error_response(link_error)

        existing = SetPiece.query.filter_by(
            conjunto_id=conjunto.id, pieza_id=pieza.id
        ).first()
        if existing is not None:
            return _error_response(errors.SET_PIECE_DUPLICATE)

        position = (
            db.session.query(db.func.max(SetPiece.position))
            .filter(SetPiece.conjunto_id == conjunto.id)
            .scalar()
            or 0
        )
        db.session.add(
            SetPiece(
                conjunto_id=conjunto.id,
                pieza_id=pieza.id,
                position=position + 1,
            )
        )
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return _error_response(errors.SET_PIECE_DUPLICATE)
        photo = _first_garment_photo_map([pieza.id]).get(pieza.id)
        return jsonify({"piece": _piece_json(pieza, photo, pieza_type)}), 201

    @app.delete("/api/sets/<int:set_id>/pieces/<int:garment_id>")
    def remove_set_piece(set_id, garment_id):
        conjunto, error = _set_or_none(set_id)
        if error is not None:
            return error

        link = SetPiece.query.filter_by(
            conjunto_id=conjunto.id, pieza_id=garment_id
        ).first()
        if link is None:
            return _error_response(errors.SET_PIECE_NOT_FOUND)

        piece_ids = [
            row.pieza_id
            for row in SetPiece.query.filter_by(conjunto_id=conjunto.id).all()
        ]
        result = sets.remove_piece_result(piece_ids, garment_id)
        db.session.delete(link)
        db.session.commit()
        payload = {"removed": True, **result}
        if result["empty"]:
            payload["message"] = "el conjunto quedó vacío"
        return jsonify(payload)

    @app.post("/api/garments/<int:garment_id>/photos")
    def upload_garment_photo(garment_id):
        garment, error = _garment_or_none(garment_id)
        if error is not None:
            return error

        existing = _garment_photos(garment.id)
        existing_dicts = _photo_dicts(existing)
        if not photos.can_add("garment", existing_dicts):
            return _error_response(errors.PHOTO_LIMIT)

        upload = _uploaded_photo()
        if upload is None:
            return _error_response(errors.PHOTO_REQUIRED)

        filename = images.new_filename()
        destination = Path(app.config["UPLOAD_FOLDER"]) / filename
        try:
            upload.stream.seek(0)
            images.compress(upload.stream, destination)
        except images.InvalidImage:
            return _error_response(errors.INVALID_IMAGE)

        photo = Photo(
            garment_id=garment.id,
            variant_id=None,
            filename=filename,
            position=photos.next_position(existing_dicts),
        )
        db.session.add(photo)
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            destination.unlink(missing_ok=True)
            raise
        return jsonify({"photo": _photo_json(photo)}), 201

    @app.put("/api/photos/<int:photo_id>")
    def replace_photo(photo_id):
        photo = db.session.get(Photo, photo_id)
        if photo is None:
            return _error_response(errors.PHOTO_NOT_FOUND)

        upload = _uploaded_photo()
        if upload is None:
            return _error_response(errors.PHOTO_REQUIRED)

        filename = images.new_filename()
        destination = Path(app.config["UPLOAD_FOLDER"]) / filename
        try:
            upload.stream.seek(0)
            images.compress(upload.stream, destination)
        except images.InvalidImage:
            return _error_response(errors.INVALID_IMAGE)

        old_filename = photo.filename
        photo.filename = filename
        try:
            db.session.commit()
        except Exception:
            db.session.rollback()
            destination.unlink(missing_ok=True)
            raise
        _remove_photo_file(old_filename)
        return jsonify({"photo": _photo_json(photo)})

    @app.delete("/api/photos/<int:photo_id>")
    def delete_photo(photo_id):
        photo = db.session.get(Photo, photo_id)
        if photo is None:
            return _error_response(errors.PHOTO_NOT_FOUND)

        if not _is_confirmed(request.args.get("confirm")):
            return _error_response(errors.CONFIRMATION_REQUIRED)

        if not _remove_photo_file(photo.filename):
            return _error_response(errors.PHOTO_FILE_DELETE_FAILED)

        db.session.delete(photo)
        db.session.commit()
        return jsonify({"deleted": True})

    @app.post("/api/garments/<int:garment_id>/variants")
    def create_variant(garment_id):
        garment, error = _garment_or_none(garment_id)
        if error is not None:
            return error
        if garment.kind != "prenda":
            return _error_response(errors.VARIANT_ON_SET)
        if _garment_brand_type(garment) != "propia":
            return _error_response(errors.VARIANT_ON_THIRD_PARTY)

        existing_keys = {
            variant.name_key for variant in _garment_variants(garment.id)
        }
        result = names.validate(
            _field_value("name"),
            existing_keys=existing_keys,
            duplicate_error=errors.VARIANT_DUPLICATE,
        )
        if isinstance(result, errors.Error):
            return _error_response(result)
        name, key = result

        filename, destination, upload_error = _store_uploaded_photo()
        if upload_error is not None:
            return _error_response(upload_error)

        variant = Variant(garment_id=garment.id, name=name, name_key=key)
        db.session.add(variant)
        db.session.flush()

        photo = None
        if filename is not None:
            photo = Photo(
                garment_id=None,
                variant_id=variant.id,
                filename=filename,
                position=1,
            )
            db.session.add(photo)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            if destination is not None:
                destination.unlink(missing_ok=True)
            return _error_response(errors.VARIANT_DUPLICATE)
        except Exception:
            db.session.rollback()
            if destination is not None:
                destination.unlink(missing_ok=True)
            raise
        return jsonify({"variant": _variant_json(variant, photo)}), 201

    @app.patch("/api/variants/<int:variant_id>")
    def update_variant(variant_id):
        variant = db.session.get(Variant, variant_id)
        if variant is None:
            return _error_response(errors.VARIANT_NOT_FOUND)
        garment = db.session.get(Garment, variant.garment_id)
        if garment is None or _garment_brand_type(garment) != "propia":
            return _error_response(errors.VARIANT_ON_THIRD_PARTY)

        name, key = variant.name, variant.name_key
        if _field_present("name"):
            existing_keys = {
                other.name_key
                for other in _garment_variants(variant.garment_id)
                if other.id != variant.id
            }
            result = names.validate(
                _field_value("name"),
                existing_keys=existing_keys,
                allow_self_key=variant.name_key,
                duplicate_error=errors.VARIANT_DUPLICATE,
            )
            if isinstance(result, errors.Error):
                return _error_response(result)
            name, key = result

        filename, destination, upload_error = _store_uploaded_photo()
        if upload_error is not None:
            return _error_response(upload_error)

        variant.name = name
        variant.name_key = key

        photo = None
        old_filename = None
        if filename is not None:
            current = _photos_for_variants([variant.id])
            photo = current[0] if current else None
            if photo is not None:
                old_filename = photo.filename
                photo.filename = filename
            else:
                photo = Photo(
                    garment_id=None,
                    variant_id=variant.id,
                    filename=filename,
                    position=1,
                )
                db.session.add(photo)
        else:
            current = _photos_for_variants([variant.id])
            photo = current[0] if current else None

        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            if destination is not None:
                destination.unlink(missing_ok=True)
            return _error_response(errors.VARIANT_DUPLICATE)
        except Exception:
            db.session.rollback()
            if destination is not None:
                destination.unlink(missing_ok=True)
            raise

        if old_filename is not None:
            _remove_photo_file(old_filename)
        return jsonify({"variant": _variant_json(variant, photo)})

    @app.get("/api/variants/<int:variant_id>/deletion-preview")
    def preview_variant_deletion(variant_id):
        variant = db.session.get(Variant, variant_id)
        if variant is None:
            return _error_response(errors.VARIANT_NOT_FOUND)
        garment = db.session.get(Garment, variant.garment_id)
        if garment is None or _garment_brand_type(garment) != "propia":
            return _error_response(errors.VARIANT_ON_THIRD_PARTY)
        return jsonify({"counts": _variant_counts(variant)})

    @app.delete("/api/variants/<int:variant_id>")
    def delete_variant(variant_id):
        variant = db.session.get(Variant, variant_id)
        if variant is None:
            return _error_response(errors.VARIANT_NOT_FOUND)
        garment = db.session.get(Garment, variant.garment_id)
        if garment is None or _garment_brand_type(garment) != "propia":
            return _error_response(errors.VARIANT_ON_THIRD_PARTY)

        counts = _variant_counts(variant)
        if not _is_confirmed(request.args.get("confirm")):
            return _error_response(errors.CONFIRMATION_REQUIRED, counts=counts)

        photos_ = _photos_for_variants([variant.id])
        for photo in photos_:
            if not _remove_photo_file(photo.filename):
                return _error_response(errors.PHOTO_FILE_DELETE_FAILED)
        if photos_:
            Photo.query.filter(
                Photo.id.in_([photo.id for photo in photos_])
            ).delete(synchronize_session=False)
        Stock.query.filter_by(
            prenda_id=variant.garment_id, variante_key=variant.id
        ).delete(synchronize_session=False)
        db.session.delete(variant)
        db.session.commit()
        return jsonify({"deleted": True})

    @app.get("/api/supplies")
    def list_supplies():
        """Lista única del taller: pendientes primero y conteos (RF-2, RF-14, RF-43)."""
        rows = Supply.query.all()
        return jsonify(
            {
                "supplies": [
                    _supply_json(supply)
                    for supply in supplies.sort_supplies(rows)
                ],
                "counts": _supply_counts(rows),
            }
        )

    @app.post("/api/supplies")
    def create_supply():
        payload = _request_payload()
        result = supplies.normalize(payload.get("name"), payload.get("quantity"))
        if isinstance(result, errors.Error):
            return _error_response(result)

        name, quantity = result
        supply = Supply(
            name=name,
            quantity=quantity,
            bought=False,
            position=supplies.next_position(Supply.query.all()),
        )
        db.session.add(supply)
        db.session.commit()
        return jsonify({"supply": _supply_json(supply)}), 201

    @app.get("/api/supplies/clear-preview")
    def preview_supplies_clear():
        """Cuántos comprados borraría «Limpiar comprados» (RF-13, RF-14)."""
        bought = supplies.bought_count(Supply.query.all())
        return jsonify({"counts": {"bought": bought}})

    @app.delete("/api/supplies/bought")
    def clear_bought_supplies():
        """Borra solo los comprados; sin `confirm` avisa y no borra (RF-13)."""
        bought = supplies.bought_count(Supply.query.all())
        if not _is_confirmed(request.args.get("confirm")):
            return _error_response(
                errors.CONFIRMATION_REQUIRED, counts={"bought": bought}
            )

        Supply.query.filter_by(bought=True).delete(synchronize_session=False)
        db.session.commit()
        return jsonify({"deleted": True})

    @app.patch("/api/supplies/<int:supply_id>")
    def update_supply(supply_id):
        """Edita nombre y cantidad o cambia la tilde, sin confirmación.

        Si viene `name` o `quantity`, la pareja completa se valida antes de
        guardar: un error no deja media edición (RF-45 a RF-51, RF-59).
        """
        supply = db.session.get(Supply, supply_id)
        if supply is None:
            return _error_response(errors.SUPPLY_NOT_FOUND)

        payload = _request_payload()

        bought = supply.bought
        if "bought" in payload:
            if not isinstance(payload["bought"], bool):
                return _error_response(errors.SUPPLY_INVALID_BOUGHT)
            bought = payload["bought"]

        name, quantity = supply.name, supply.quantity
        if "name" in payload or "quantity" in payload:
            result = supplies.normalize(
                payload.get("name", supply.name),
                payload.get("quantity", supply.quantity),
            )
            if isinstance(result, errors.Error):
                return _error_response(result)
            name, quantity = result

        supply.name = name
        supply.quantity = quantity
        supply.bought = bought
        db.session.commit()
        return jsonify({"supply": _supply_json(supply)})

    @app.delete("/api/supplies/<int:supply_id>")
    def delete_supply(supply_id):
        """Borra un insumo solo con `confirm=true` (RF-12)."""
        supply = db.session.get(Supply, supply_id)
        if supply is None:
            return _error_response(errors.SUPPLY_NOT_FOUND)

        if not _is_confirmed(request.args.get("confirm")):
            return _error_response(errors.CONFIRMATION_REQUIRED)

        db.session.delete(supply)
        db.session.commit()
        return jsonify({"deleted": True})

    @app.get("/api/notes")
    def list_notes():
        """Lista de notas con la miniatura de la primera foto (RF-17, RF-44)."""
        ordered = notes.sort_notes(Note.query.all())
        photo_map = _note_photos_map([note.id for note in ordered])
        return jsonify(
            {
                "notes": [
                    _note_list_json(note, photo_map.get(note.id, []))
                    for note in ordered
                ]
            }
        )

    @app.get("/api/notes/<int:note_id>")
    def open_note(note_id):
        """Detalle con título, texto completo y fotos ordenadas (RF-23)."""
        note = db.session.get(Note, note_id)
        if note is None:
            return _error_response(errors.NOTE_NOT_FOUND)
        return jsonify({"note": _note_json(note)})

    @app.patch("/api/notes/<int:note_id>")
    def update_note(note_id):
        """Edita título y texto sin tocar fotos, fecha de alta ni orden.

        Reutiliza `notes.normalize`: recorta, exige el título, acepta el texto
        vacío, normaliza los finales de línea y aplica los mismos máximos
        (RF-52 a RF-59).
        """
        note = db.session.get(Note, note_id)
        if note is None:
            return _error_response(errors.NOTE_NOT_FOUND)

        payload = _request_payload()
        result = notes.normalize(
            payload.get("title", note.title),
            payload.get("text", note.text),
        )
        if isinstance(result, errors.Error):
            return _error_response(result)

        note.title, note.text = result
        db.session.commit()
        return jsonify({"note": _note_json(note)})

    @app.post("/api/notes")
    def create_note():
        """Crea la nota y guarda las fotos válidas; informa las que fallaron."""
        result = notes.normalize(
            request.form.get("title"), request.form.get("text")
        )
        if isinstance(result, errors.Error):
            return _error_response(result)

        title, text = result
        note = Note(title=title, text=text)
        db.session.add(note)
        # La nota se guarda antes de las fotos: un fallo no pierde lo escrito.
        db.session.commit()

        saved = 0
        photo_errors = []
        for upload in _uploaded_photos():
            if not notes.can_add_photo(saved):
                photo_errors.append(_photo_error(upload, errors.PHOTO_LIMIT))
                continue
            _, error = _save_note_photo(note.id, upload, saved + 1)
            if error is not None:
                photo_errors.append(_photo_error(upload, error))
                continue
            saved += 1

        return (
            jsonify({"note": _note_json(note), "photo_errors": photo_errors}),
            201,
        )

    @app.get("/api/notes/<int:note_id>/deletion-preview")
    def preview_note_deletion(note_id):
        """Cuántas fotos se pierden al borrar la nota (RF-24)."""
        note = db.session.get(Note, note_id)
        if note is None:
            return _error_response(errors.NOTE_NOT_FOUND)
        photos_ = _note_photos(note.id)
        return jsonify({"counts": {"photos": notes.photo_count(photos_)}})

    @app.delete("/api/notes/<int:note_id>")
    def delete_note(note_id):
        """Borra la nota, sus fotos y luego los archivos (RF-24)."""
        note = db.session.get(Note, note_id)
        if note is None:
            return _error_response(errors.NOTE_NOT_FOUND)

        photos_ = _note_photos(note.id)
        count = notes.photo_count(photos_)
        if not _is_confirmed(request.args.get("confirm")):
            return _error_response(
                errors.CONFIRMATION_REQUIRED, counts={"photos": count}
            )

        filenames = [photo.filename for photo in photos_]
        db.session.delete(note)
        db.session.commit()

        payload = {"deleted": True}
        failed = [
            filename
            for filename in filenames
            if not _remove_photo_file(filename)
        ]
        if failed:
            payload["photo_file_errors"] = failed
        return jsonify(payload)

    @app.post("/api/notes/<int:note_id>/photos")
    def add_note_photo(note_id):
        """Agrega una foto comprimida si queda cupo (RF-27 a RF-29)."""
        note = db.session.get(Note, note_id)
        if note is None:
            return _error_response(errors.NOTE_NOT_FOUND)

        existing = _note_photos(note.id)
        if not notes.can_add_photo(len(existing)):
            return _error_response(errors.PHOTO_LIMIT)

        upload = _uploaded_photo()
        if upload is None:
            return _error_response(errors.PHOTO_REQUIRED)

        photo, error = _save_note_photo(
            note.id, upload, notes.next_photo_position(existing)
        )
        if error is not None:
            return _error_response(error)
        return jsonify({"photo": _note_photo_json(photo)}), 201

    @app.delete("/api/notes/<int:note_id>/photos/<int:photo_id>")
    def delete_note_photo(note_id, photo_id):
        """Quita una foto con confirmación y libera su lugar (RF-26)."""
        note = db.session.get(Note, note_id)
        if note is None:
            return _error_response(errors.NOTE_NOT_FOUND)

        photo = NotePhoto.query.filter_by(id=photo_id, note_id=note.id).first()
        if photo is None:
            return _error_response(errors.NOTE_PHOTO_NOT_FOUND)

        if not _is_confirmed(request.args.get("confirm")):
            return _error_response(errors.CONFIRMATION_REQUIRED)

        filename = photo.filename
        db.session.delete(photo)
        db.session.commit()

        payload = {"deleted": True}
        if not _remove_photo_file(filename):
            payload["photo_file_errors"] = [filename]
        return jsonify(payload)

    @app.get("/uploads/<filename>")
    def uploaded_photo(filename):
        return send_from_directory(app.config["UPLOAD_FOLDER"], filename)

    return app
