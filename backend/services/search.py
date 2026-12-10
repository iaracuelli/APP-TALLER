"""Búsqueda y filtros: texto, seis filtros, orden y opciones (RF-2 a RF-28).

Funciones puras: reciben listas y diccionarios en memoria (marcas, carpetas,
prendas, variantes, talles, resúmenes de stock y fotos), sin Flask, SQLAlchemy
ni acceso a la base. Las rutas solo arman el snapshot y serializan el resultado.
"""

import unicodedata

from backend.services import stock, tree

# Estados que se ofrecen en el filtro; «Ficha técnica» no es un estado de stock.
FILTER_STATES = tuple(
    state for state in stock.STATE_LABELS if state != "ficha_tecnica"
)

# Valor del filtro de talle para la columna «Único» (nunca un talle 0).
UNIQUE_SIZE = "unico"

_UNSET = object()


def normalize_text(value):
    """Minúsculas, sin tildes, ñ ni diéresis y con espacios colapsados (RF-2).

    Se descompone con NFKD y se descartan las marcas combinantes: «Bebé» da
    «bebe», «Niño» da «nino» y «Agüero» da «aguero». `None` es texto vacío.
    """
    if value is None:
        return ""
    decomposed = unicodedata.normalize("NFKD", str(value))
    without_marks = "".join(
        char for char in decomposed if not unicodedata.combining(char)
    )
    return " ".join(without_marks.lower().split())


def tokens(text):
    """Palabras normalizadas del texto; solo espacios (o `None`) da lista vacía (RF-5)."""
    return normalize_text(text).split()


def matches_text(fields, words):
    """Cada palabra debe ser un fragmento de al menos un campo (RF-2, RF-3).

    Las palabras se comparan contra cada campo por separado, nunca contra la
    concatenación: así «sarojo» no se arma con «Blusa» + «Rojo». Todas las
    palabras son obligatorias y el orden no importa.
    """
    normalized_fields = [normalize_text(field) for field in fields or ()]
    required = [
        word for word in (normalize_text(word) for word in words or ()) if word
    ]
    if not required:
        return True
    return all(
        any(word in field for field in normalized_fields) for word in required
    )


def item_fields(garment):
    """Campos donde busca el texto: nombre, descripción y tela (RF-2, RF-25).

    Un conjunto no tiene tela, así que su tercer campo queda vacío.
    """
    fabric = (
        "" if garment.get("kind") == "conjunto" else garment.get("fabric") or ""
    )
    return [
        garment.get("name") or "",
        garment.get("description") or "",
        fabric,
    ]


def _folder_map(folders):
    return {
        folder["id"]: {
            "name": folder["name"],
            "parent_id": folder.get("parent_id"),
            "brand_id": folder["brand_id"],
        }
        for folder in folders
    }


def _children_map(folders):
    """Mapa `parent_id → hijos` que consume `tree.subtree_ids` (skill folder-tree)."""
    children = {}
    for folder in folders:
        children.setdefault(folder.get("parent_id"), []).append(folder["id"])
    return children


def _as_list(value):
    if value is None:
        return []
    if isinstance(value, (list, tuple, set, frozenset)):
        return list(value)
    return [value]


def _number_set(value):
    return {int(item) for item in _as_list(value) if item is not None}


def _size_filter(value):
    """Separa «Único» de los talles numéricos del filtro (RF-12).

    Devuelve `(quiere_unico, talles)`. El valor `unico` no se convierte a número
    y una prenda de talle único no tiene talles numéricos con los que coincidir.
    """
    wants_unique = False
    numeric = set()
    for item in _as_list(value):
        if item is None:
            continue
        if isinstance(item, str) and item.strip().lower() == UNIQUE_SIZE:
            wants_unique = True
            continue
        numeric.add(int(item))
    return wants_unique, numeric


def _folder_scope(folder_ids, children_map):
    """Una carpeta y todos sus descendientes, sin recursión propia (RF-10)."""
    scope = set()
    for folder_id in folder_ids:
        scope.add(folder_id)
        scope.update(tree.subtree_ids(folder_id, children_map))
    return scope


def build_items(
    garments,
    brands=(),
    folders=(),
    variants=(),
    sizes=(),
    stock_summaries=None,
    photos=None,
):
    """Arma un ítem por prenda o conjunto con ruta, campos y estado (RF-8, RF-13, RF-21).

    Los conjuntos y las prendas archivadas se reciben en las listas, pero solo
    las no archivadas se convierten en ítems (RF-28). El resumen de stock ya
    viene calculado con `stock.py`, incluido el mínimo de piezas de un conjunto;
    el filtro no vuelve a contar umbrales.
    """
    stock_summaries = stock_summaries or {}
    photos = photos or {}
    brands_map = {brand["id"]: brand for brand in brands}
    folder_map = _folder_map(folders)
    brand_names = {brand["id"]: brand["name"] for brand in brands}

    variant_names = {}
    for variant in variants:
        variant_names.setdefault(variant["garment_id"], []).append(variant["name"])

    size_values = {}
    for row in sizes:
        size_values.setdefault(row["garment_id"], []).append(int(row["value"]))

    items = []
    for garment in garments:
        if garment.get("archived"):
            continue

        kind = garment.get("kind", "prenda")
        current_folder = folder_map.get(garment["folder_id"])
        brand_id = current_folder["brand_id"] if current_folder is not None else None
        brand = brands_map.get(brand_id, {})
        brand_type = brand.get("type")
        path = (
            tree.path_labels(garment["folder_id"], folder_map, brand_names)
            if current_folder is not None
            else []
        )

        keys = []
        # Las variantes de una marca de terceros se conservan guardadas pero se
        # ignoran: no coinciden con el filtro ni se ofrecen como opción (RF-6, RF-11).
        names = (
            variant_names.get(garment["id"], [])
            if kind == "prenda" and brand_type == "propia"
            else []
        )
        for name in names:
            key = normalize_text(name)
            if key and key not in keys:
                keys.append(key)

        current_sizes = (
            sorted(set(size_values.get(garment["id"], [])))
            if kind == "prenda"
            else []
        )
        summary = stock_summaries.get(garment["id"])
        fields = item_fields(garment)

        items.append(
            {
                "id": garment["id"],
                "name": garment["name"],
                "kind": kind,
                "description": garment.get("description") or "",
                "fabric": fields[2],
                "folder_id": garment["folder_id"],
                "brand_id": brand_id,
                "brand_type": brand.get("type"),
                "path": path,
                "fields": fields,
                "variants": keys,
                "variant_names": list(names),
                "sizes": current_sizes,
                "size_mode": garment.get("size_mode") or "numeric",
                "stock": summary,
                "state": summary["state"] if summary else None,
                "photo": photos.get(garment["id"]),
            }
        )
    return items


def item_matches(
    item,
    filters=None,
    *,
    words=None,
    folder_scope=_UNSET,
    children_map=None,
):
    """Indica si un ítem cumple texto y filtros: OR dentro, AND entre (RF-7).

    Un ítem archivado nunca coincide. El filtro de variante y el de talle
    excluyen a los conjuntos; el de estado solo coincide con un estado de stock
    calculado, así que deja afuera a terceros y a conjuntos sin estado
    (RF-12, RF-25, RF-26, RF-27).
    """
    filters = filters or {}
    if item.get("archived"):
        return False

    if words is None:
        words = tokens(filters.get("q"))
    fields = item.get("fields") or item_fields(item)
    if not matches_text(fields, words):
        return False

    brand_ids = _number_set(filters.get("brands"))
    if brand_ids and item.get("brand_id") not in brand_ids:
        return False

    brand_types = set(_as_list(filters.get("brand_types")))
    if brand_types and item.get("brand_type") not in brand_types:
        return False

    folder_ids = _number_set(filters.get("folders"))
    if folder_ids:
        if folder_scope is _UNSET:
            folder_scope = _folder_scope(folder_ids, children_map or {})
        if item.get("folder_id") not in folder_scope:
            return False

    variant_keys = {
        normalize_text(value) for value in _as_list(filters.get("variants"))
    }
    variant_keys.discard("")
    if variant_keys:
        if item.get("kind") != "prenda":
            return False
        if not variant_keys.intersection(item.get("variants") or ()):
            return False

    wants_unique, size_values = _size_filter(filters.get("sizes"))
    if wants_unique or size_values:
        if item.get("kind") != "prenda":
            return False
        matches_numeric = bool(size_values.intersection(item.get("sizes") or ()))
        matches_unique = (
            wants_unique and item.get("size_mode") == "unique"
        )
        if not (matches_numeric or matches_unique):
            return False

    states = set(_as_list(filters.get("states")))
    if states:
        summary = item.get("stock")
        if summary is None or summary.get("state") not in states:
            return False

    return True


def filter_items(items, filters=None, children_map=None):
    """Aplica texto y filtros a los ítems; las carpetas suman sus subcarpetas (RF-10).

    `children_map` es el mapa `parent_id → hijos` de las carpetas del snapshot.
    Sin él, el filtro de carpeta solo compara el id exacto; `search()` lo arma
    una vez por pedido.
    """
    filters = filters or {}
    words = tokens(filters.get("q"))
    folder_ids = _number_set(filters.get("folders"))
    scope = _folder_scope(folder_ids, children_map or {}) if folder_ids else None

    return [
        item
        for item in items
        if item_matches(
            item,
            filters,
            words=words,
            folder_scope=scope,
            children_map=children_map,
        )
    ]


def sort_items(items):
    """Orden alfabético por nombre normalizado y desempate por ruta e id (RF-19)."""
    return sorted(
        items,
        key=lambda item: (
            normalize_text(item.get("name")),
            normalize_text(" > ".join(item.get("path") or ())),
            item.get("id"),
        ),
    )


def _spanish_order_key(name):
    """Clave de orden alfabético en español, sin depender del locale (RF-6).

    `normalize_text` da el orden de las letras del alfabeto —minúsculas y sin
    tildes, ñ ni diéresis—, así que «Ámbar» va antes que «Zapato». Cuando dos
    grafías empatan, como «Bebé» y «Bebe», se muestra la que conserva los
    diacríticos (la forma completa en español) y, si siguen empatando, el texto
    tal cual: la etiqueta no depende del orden de llegada ni del id.
    """
    decomposed = unicodedata.normalize("NFKD", name)
    diacritics = sum(1 for char in decomposed if unicodedata.combining(char))
    return (normalize_text(name), -diacritics, name)


def _variant_options(items):
    """Una opción por forma normalizada; el texto es la grafía alfabética (RF-6, RF-11)."""
    labels = {}
    for item in items:
        for key in item.get("variants") or ():
            labels.setdefault(key, [])
        for name in item.get("variant_names") or ():
            key = normalize_text(name)
            if key:
                labels.setdefault(key, []).append(name)

    return [
        {
            "key": key,
            "label": min(labels[key], key=_spanish_order_key) if labels[key] else key,
        }
        for key in sorted(labels)
    ]


def build_options(items, brands=(), folders=()):
    """Opciones de los seis filtros, calculadas del mismo snapshot (RF-6).

    Las marcas incluyen a las que todavía no tienen carpetas. Las carpetas
    llevan su ruta completa. Las variantes salen de las prendas no archivadas
    (los ítems ya las excluyeron) y los estados y sus textos vienen de
    `stock.STATE_LABELS`.
    """
    items = list(items)
    brands = list(brands)
    folders = list(folders)
    folder_map = _folder_map(folders)
    brand_names = {brand["id"]: brand["name"] for brand in brands}

    brand_rows = [
        {"id": brand["id"], "name": brand["name"], "type": brand.get("type")}
        for brand in brands
    ]
    brand_rows.sort(key=lambda row: (normalize_text(row["name"]), row["id"]))

    folder_rows = [
        {
            "id": folder["id"],
            "label": " > ".join(
                tree.path_labels(folder["id"], folder_map, brand_names)
            ),
            "brand_id": folder["brand_id"],
        }
        for folder in folders
    ]
    folder_rows.sort(key=lambda row: (normalize_text(row["label"]), row["id"]))

    numeric_sizes = sorted(
        {size for item in items for size in item.get("sizes") or ()}
    )
    sizes = [
        {"value": size, "label": str(size)} for size in numeric_sizes
    ]
    if any(
        item.get("kind") == "prenda" and item.get("size_mode") == "unique"
        for item in items
    ):
        sizes.append({"value": UNIQUE_SIZE, "label": "Único"})

    return {
        "brands": brand_rows,
        "brand_types": [
            {"value": "propia", "label": "Propias"},
            {"value": "terceros", "label": "De terceros"},
        ],
        "folders": folder_rows,
        "variants": _variant_options(items),
        "sizes": sizes,
        "states": [
            {"value": state, "label": stock.STATE_LABELS[state]}
            for state in FILTER_STATES
        ],
    }


def _result_json(item):
    """Un resultado listo para serializar (RF-21)."""
    return {
        "garment": {
            "id": item["id"],
            "name": item["name"],
            "kind": item["kind"],
            "folder_id": item["folder_id"],
            "size_mode": item.get("size_mode") or "numeric",
        },
        "path": list(item.get("path") or ()),
        "photo": item.get("photo"),
        "stock": item.get("stock"),
    }


def home_latest(items, limit=4):
    """Hasta 4 prendas y conjuntos no archivados, del alta más nueva a la más vieja (RF-30).

    El alta es el `id` de creación: editar, mover, archivar o desarchivar no lo
    cambia. Los ítems ya vienen sin archivadas de `build_items`; se descartan
    igual por si llegan de otra fuente. No depende del texto ni de los filtros,
    y sale de los ítems ya armados, así que no agrega consultas.
    """
    ordered = sorted(
        (item for item in items if not item.get("archived")),
        key=lambda item: item["id"],
        reverse=True,
    )
    return [_result_json(item) for item in ordered[:limit]]


def search(
    garments=(),
    brands=(),
    folders=(),
    variants=(),
    sizes=(),
    stock_summaries=None,
    photos=None,
    query=None,
    filters=None,
):
    """Compone snapshot → ítems → filtros → orden y devuelve la respuesta (RF-17, RF-20).

    `filters` acepta `q`, `brands`, `brand_types`, `folders`, `variants`,
    `sizes` y `states`. `query` pisa el texto si se pasa. Las opciones de los
    filtros salen de todos los ítems, no de los resultados.
    """
    filters = dict(filters or {})
    if query is not None:
        filters["q"] = query

    items = build_items(
        garments,
        brands,
        folders,
        variants,
        sizes,
        stock_summaries=stock_summaries,
        photos=photos,
    )
    matched = sort_items(filter_items(items, filters, _children_map(folders)))
    results = [_result_json(item) for item in matched]

    return {
        "results": results,
        "total": len(results),
        "latest": home_latest(items),
        "filters": build_options(items, brands, folders),
    }
