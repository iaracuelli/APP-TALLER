"""Tests del árbol de carpetas como funciones puras (RF-4 a RF-14)."""

from backend.services import tree


def folder(folder_id, name, parent_id=None, brand_id=1):
    return {
        "name": name,
        "parent_id": parent_id,
        "brand_id": brand_id,
    }


def build_brand_maps(depth):
    """Devuelve `parent_map` y `children_map` de una cadena de `depth` carpetas."""
    parent_map = {}
    children_map = {}
    for folder_id in range(1, depth + 1):
        parent_id = folder_id - 1 if folder_id > 1 else None
        parent_map[folder_id] = folder(folder_id, f"Nivel {folder_id}", parent_id)
        children_map.setdefault(parent_id, []).append(folder_id)
    return parent_map, children_map


def test_path_of_three_levels_starts_with_the_brand():
    parent_map = {
        1: folder(1, "Vestidos"),
        2: folder(2, "Largos", 1),
        3: folder(3, "Verano", 2),
    }

    assert tree.path_labels(3, parent_map, {1: "Taller"}) == [
        "Taller",
        "Vestidos",
        "Largos",
        "Verano",
    ]
    assert tree.path_labels(1, parent_map, {1: "Taller"}) == [
        "Taller",
        "Vestidos",
    ]


def test_path_of_twenty_levels_is_complete():
    parent_map, _ = build_brand_maps(20)

    labels = tree.path_labels(20, parent_map, {1: "Taller"})

    assert len(labels) == 21
    assert labels[0] == "Taller"
    assert labels[-1] == "Nivel 20"
    assert labels[19] == "Nivel 19"


def test_subtree_ids_returns_every_descendant_in_breadth_order():
    children_map = {
        1: [2, 3],
        2: [4],
        3: [5, 6],
        4: [7],
    }

    assert tree.subtree_ids(1, children_map) == [2, 3, 4, 5, 6, 7]
    assert tree.subtree_ids(4, children_map) == [7]
    assert tree.subtree_ids(7, children_map) == []


def test_subtree_of_twenty_levels_contains_all_children():
    _, children_map = build_brand_maps(20)

    assert tree.subtree_ids(1, children_map) == list(range(2, 21))


def test_would_create_cycle_with_itself():
    parent_map, _ = build_brand_maps(3)

    assert tree.would_create_cycle(3, 3, parent_map) is True


def test_would_create_cycle_with_a_subfolder():
    parent_map, _ = build_brand_maps(3)
    parent_map[8] = folder(8, "Otra rama", None)

    assert tree.would_create_cycle(1, 3, parent_map) is True
    assert tree.would_create_cycle(2, 3, parent_map) is True


def test_moving_to_an_unrelated_folder_or_to_the_root_is_allowed():
    parent_map, _ = build_brand_maps(3)
    parent_map[8] = folder(8, "Otra rama", None)

    assert tree.would_create_cycle(1, 8, parent_map) is False
    assert tree.would_create_cycle(3, 1, parent_map) is False
    assert tree.would_create_cycle(1, None, parent_map) is False


def test_count_deletion_includes_folders_garments_variants_and_photos():
    garments = [
        {"id": 1, "folder_id": 10},
        {"id": 2, "folder_id": 12},
        {"id": 3, "folder_id": 99},
    ]
    variants = [
        {"id": 4, "garment_id": 1},
        {"id": 5, "garment_id": 2},
        {"id": 6, "garment_id": 3},
    ]
    photos = [
        {"id": 7, "garment_id": 1, "variant_id": None},
        {"id": 8, "garment_id": 2, "variant_id": None},
        {"id": 9, "garment_id": None, "variant_id": 4},
        {"id": 10, "garment_id": None, "variant_id": 6},
        {"id": 11, "garment_id": 99, "variant_id": None},
    ]

    counts = tree.count_deletion([10, 11, 12], garments, variants, photos)

    assert counts == {
        "folders": 3,
        "garments": 2,
        "variants": 2,
        "photos": 3,
    }


def test_count_deletion_does_not_count_the_selected_folder_as_subfolder():
    garments = [{"id": 1, "folder_id": 10}]

    counts = tree.count_deletion([10, 11, 12], garments, [], [], root_id=10)

    assert counts == {
        "folders": 2,
        "garments": 1,
        "variants": 0,
        "photos": 0,
    }


def test_count_deletion_of_an_empty_folder_is_zero():
    counts = tree.count_deletion([10], [], [], [], root_id=10)

    assert counts == {
        "folders": 0,
        "garments": 0,
        "variants": 0,
        "photos": 0,
    }
