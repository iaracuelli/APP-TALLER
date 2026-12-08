"""Árbol de carpetas: ruta, descendientes, ciclos y conteos (RF-4 a RF-14).

Las funciones reciben datos en memoria (diccionarios), sin Flask ni SQLAlchemy:
así se prueban sin base y las rutas solo arman los mapas con una consulta.
"""

from collections import deque


def path_labels(folder_id, parent_map, brands):
    """Etiquetas de la ruta, desde la marca hasta la carpeta.

    `parent_map` asocia cada id de carpeta con `{"name", "parent_id", "brand_id"}`.
    `brands` asocia cada id de marca con su nombre.
    """
    labels = []
    seen = set()
    current = folder_id
    brand_id = None

    while current is not None and current not in seen:
        seen.add(current)
        node = parent_map.get(current)
        if node is None:
            break
        labels.append(node["name"])
        brand_id = node["brand_id"]
        current = node["parent_id"]

    brand_name = brands.get(brand_id)
    if brand_name is not None:
        labels.append(brand_name)
    labels.reverse()
    return labels


def subtree_ids(root_id, children_map):
    """Todos los descendientes de una carpeta, en anchura y sin incluirla."""
    result = []
    seen = {root_id}
    queue = deque(children_map.get(root_id, ()))

    while queue:
        current = queue.popleft()
        if current in seen:
            continue
        seen.add(current)
        result.append(current)
        queue.extend(children_map.get(current, ()))

    return result


def would_create_cycle(folder_id, new_parent_id, parent_map):
    """Indica si mover la carpeta al nuevo padre crearía un ciclo (RF-12)."""
    current = new_parent_id
    seen = set()

    while current is not None and current not in seen:
        if current == folder_id:
            return True
        seen.add(current)
        node = parent_map.get(current)
        if node is None:
            return False
        current = node["parent_id"]

    return False


def count_deletion(folder_ids, garments=(), variants=(), photos=(), *, root_id=None):
    """Cuenta carpetas, prendas, variantes y fotos que se borrarían (RF-4, RF-14).

    `folder_ids` incluye todas las carpetas afectadas. `root_id` es la carpeta
    elegida para borrar: no cuenta como subcarpeta, pero su contenido sí.
    """
    affected = set(folder_ids)
    folders = len(affected)
    if root_id is not None and root_id in affected:
        folders -= 1

    garment_ids = {
        garment["id"] for garment in garments if garment["folder_id"] in affected
    }
    variant_ids = {
        variant["id"]
        for variant in variants
        if variant["garment_id"] in garment_ids
    }
    photos_count = sum(
        1
        for photo in photos
        if photo.get("garment_id") in garment_ids
        or photo.get("variant_id") in variant_ids
    )

    return {
        "folders": folders,
        "garments": len(garment_ids),
        "variants": len(variant_ids),
        "photos": photos_count,
    }
