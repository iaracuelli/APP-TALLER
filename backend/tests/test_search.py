"""Tests del servicio puro de búsqueda y filtros (RF-2, 3, 5-13, 17, 19, 21, 25-28).

Todo corre con listas y diccionarios en memoria: el servicio no conoce Flask,
SQLAlchemy ni la base de datos.
"""

from backend.services import search, stock


def brand(brand_id, name, brand_type="propia"):
    return {"id": brand_id, "name": name, "type": brand_type}


def folder(folder_id, name, parent_id=None, brand_id=1):
    return {
        "id": folder_id,
        "name": name,
        "parent_id": parent_id,
        "brand_id": brand_id,
    }


def garment(
    garment_id,
    name,
    *,
    kind="prenda",
    description="",
    fabric="",
    folder_id=1,
    archived=False,
    size_mode="numeric",
):
    return {
        "id": garment_id,
        "name": name,
        "kind": kind,
        "description": description,
        "fabric": fabric,
        "folder_id": folder_id,
        "archived": archived,
        "size_mode": size_mode,
    }


def variant(variant_id, garment_id, name):
    return {"id": variant_id, "garment_id": garment_id, "name": name}


def size(garment_id, value):
    return {"garment_id": garment_id, "value": value}


def ficha_tecnica():
    return {
        "total": 0,
        "state": "ficha_tecnica",
        "label": stock.STATE_LABELS["ficha_tecnica"],
    }


def ids(items):
    return [item["id"] for item in items]


# --- Normalización y búsqueda por texto --------------------------------------


def test_normalize_text_removes_case_and_diacritics():
    assert search.normalize_text("Bebé") == "bebe"
    assert search.normalize_text("VESTIDO") == "vestido"
    assert search.normalize_text("Niño") == "nino"
    assert search.normalize_text("Agüero") == "aguero"
    assert search.normalize_text("ÑANDÚ") == "nandu"


def test_normalize_text_trims_and_handles_none():
    assert search.normalize_text("  ROJO  ") == "rojo"
    assert search.normalize_text("  rojo   vestido ") == "rojo vestido"
    assert search.normalize_text(None) == ""
    assert search.normalize_text("") == ""


def test_tokens_split_and_ignore_blank_text():
    assert search.tokens("   ") == []
    assert search.tokens(None) == []
    assert search.tokens(" rojo   vestido ") == ["rojo", "vestido"]


def test_matches_text_uses_substrings_in_any_order():
    assert search.matches_text(["Vestidos"], ["vestido"]) is True
    assert search.matches_text(["Vestido"], ["vestidos"]) is False
    assert search.matches_text(["Bebés"], ["bebe"]) is True
    assert search.matches_text(["Bebés"], ["Bebé"]) is True
    assert search.matches_text(["Vestido", "Rojo"], ["rojo", "vestido"]) is True
    assert search.matches_text(["Vestido", "Rojo"], ["vestido", "rojo"]) is True


def test_matches_text_requires_every_word():
    assert search.matches_text(["Blusa", "Rojo"], ["rojo", "vestido"]) is False
    assert search.matches_text([], []) is True
    assert search.matches_text(["Blusa"], ["   "]) is True


def test_matches_text_does_not_join_words_across_fields():
    assert search.matches_text(["Blusa", "Rojo"], ["sarojo"]) is False
    assert search.matches_text(["Blusa", "Rojo"], ["blusa", "rojo"]) is True


def test_item_fields_for_a_set_does_not_include_fabric():
    entry = garment(1, "Look", kind="conjunto", description="Verano", fabric="Lino")

    assert search.item_fields(entry) == ["Look", "Verano", ""]

    items = search.build_items([entry], [brand(1, "Taller")], [folder(1, "Vestidos")])
    assert search.filter_items(items, {"q": "lino"}) == []


def test_text_search_matches_name_description_fabric_and_set_description():
    garments = [
        garment(1, "Vestido", description="Rojo"),
        garment(2, "Blusa", description="Rojo"),
        garment(3, "Pollera", fabric="Lino"),
        garment(4, "Look", kind="conjunto", description="Conjunto de verano"),
    ]
    items = search.build_items(
        garments, [brand(1, "Taller")], [folder(1, "Vestidos")]
    )

    assert ids(search.filter_items(items, {"q": "vestido"})) == [1]
    assert ids(search.filter_items(items, {"q": "rojo"})) == [1, 2]
    assert ids(search.filter_items(items, {"q": "lino"})) == [3]
    assert ids(search.filter_items(items, {"q": "verano"})) == [4]
    assert ids(search.filter_items(items, {"q": "pollera lino"})) == [3]
    assert ids(search.filter_items(items, {"q": "rojo blusa"})) == [2]
    assert ids(search.filter_items(items, {"q": "sarojo"})) == []
    assert ids(search.filter_items(items, {"q": "vestido rojo"})) == ids(
        search.filter_items(items, {"q": "rojo vestido"})
    )


def test_text_search_ignores_brand_folder_and_variant_names():
    items = search.build_items(
        [garment(1, "Blusa")],
        [brand(1, "Taller")],
        [folder(1, "Vestidos")],
        [variant(1, 1, "Rojo")],
    )

    for term in ("taller", "vestidos", "rojo"):
        assert search.filter_items(items, {"q": term}) == []


def test_blank_text_behaves_as_no_text_and_spaces_are_trimmed():
    garments = [garment(1, "Blusa"), garment(2, "Vestido")]
    items = search.build_items(
        garments, [brand(1, "Taller")], [folder(1, "Vestidos")]
    )

    assert ids(search.filter_items(items, {"q": "   "})) == [1, 2]
    assert ids(search.filter_items(items, {"q": "  vestido  "})) == [2]


# --- Filtros: OR dentro, AND entre -------------------------------------------


def items_for_brands():
    brands = [brand(1, "Taller"), brand(2, "Proveedor", "terceros")]
    folders = [
        folder(1, "Vestidos", None, 1),
        folder(4, "Ropa", None, 2),
    ]
    garments = [
        garment(1, "Blusa", folder_id=1),
        garment(2, "Camisa", folder_id=4),
        garment(3, "Pollera", folder_id=1),
    ]
    return search.build_items(garments, brands, folders)


def test_brand_filter_sums_the_chosen_brands():
    items = items_for_brands()

    assert ids(search.filter_items(items, {"brands": [1]})) == [1, 3]
    assert ids(search.filter_items(items, {"brands": [2]})) == [2]
    assert ids(search.filter_items(items, {"brands": [1, 2]})) == [1, 2, 3]


def test_state_filter_sums_the_chosen_states():
    items = search.build_items(
        [garment(1, "Blusa"), garment(2, "Camisa"), garment(3, "Pollera")],
        [brand(1, "Taller")],
        [folder(1, "Vestidos")],
        stock_summaries={
            1: stock.summary(0),
            2: stock.summary(3),
            3: stock.summary(9),
        },
    )

    assert ids(search.filter_items(items, {"states": ["sin_stock"]})) == [1]
    assert ids(search.filter_items(items, {"states": ["poco_stock"]})) == [2]
    assert ids(
        search.filter_items(items, {"states": ["sin_stock", "poco_stock"]})
    ) == [1, 2]


def test_brand_and_size_filters_are_both_required():
    brands = [brand(1, "Taller"), brand(2, "Proveedor", "terceros")]
    folders = [folder(1, "Vestidos", None, 1), folder(4, "Ropa", None, 2)]
    garments = [
        garment(1, "Blusa", folder_id=1),
        garment(2, "Camisa", folder_id=4),
        garment(3, "Pollera", folder_id=1),
    ]
    sizes = [size(1, 90), size(2, 90), size(3, 95)]
    items = search.build_items(garments, brands, folders, sizes=sizes)

    assert ids(search.filter_items(items, {"brands": [1], "sizes": [90]})) == [1]
    assert ids(search.filter_items(items, {"brands": [1, 2], "sizes": [90]})) == [
        1,
        2,
    ]


def test_brand_type_filter_separates_propias_and_terceros():
    items = items_for_brands()

    assert ids(search.filter_items(items, {"brand_types": ["propia"]})) == [1, 3]
    assert ids(search.filter_items(items, {"brand_types": ["terceros"]})) == [2]
    assert ids(
        search.filter_items(items, {"brand_types": ["propia", "terceros"]})
    ) == [1, 2, 3]


# --- Carpetas ---------------------------------------------------------------


def folder_tree_items():
    brands = [brand(1, "Taller"), brand(2, "Proveedor", "terceros")]
    folders = [
        folder(1, "Vestidos", None, 1),
        folder(2, "Largos", 1, 1),
        folder(3, "Verano", 2, 1),
        folder(4, "Ropa", None, 2),
    ]
    garments = [
        garment(1, "Blusa", folder_id=1),
        garment(2, "Camisa", folder_id=2),
        garment(3, "Pollera", folder_id=3),
        garment(4, "Saco", folder_id=4),
    ]
    items = search.build_items(garments, brands, folders)
    children = {None: [1, 4], 1: [2], 2: [3]}
    return items, children


def test_folder_filter_includes_all_subfolders_at_three_levels():
    items, children = folder_tree_items()

    assert ids(search.filter_items(items, {"folders": [1]}, children)) == [1, 2, 3]
    assert ids(search.filter_items(items, {"folders": [2]}, children)) == [2, 3]
    assert ids(search.filter_items(items, {"folders": [3]}, children)) == [3]


def test_overlapping_folders_do_not_repeat_results():
    items, children = folder_tree_items()

    matched = search.filter_items(items, {"folders": [1, 2]}, children)

    assert ids(matched) == [1, 2, 3]
    assert len(matched) == 3


# --- Variante ---------------------------------------------------------------


def test_variant_filter_is_exact_on_the_normalized_name():
    garments = [
        garment(1, "Blusa"),
        garment(2, "Camisa"),
        garment(3, "Pollera"),
    ]
    variants = [
        variant(1, 1, "Rojo"),
        variant(2, 2, "Rojito"),
        variant(3, 3, "Rojo"),
    ]
    items = search.build_items(
        garments, [brand(1, "Taller")], [folder(1, "Vestidos")], variants
    )

    assert ids(search.filter_items(items, {"variants": ["rojo"]})) == [1, 3]
    assert ids(search.filter_items(items, {"variants": ["Rojo"]})) == [1, 3]
    assert ids(search.filter_items(items, {"variants": ["rojito"]})) == [2]


def test_variant_filter_matches_both_spellings_once():
    garments = [
        garment(1, "Blusa"),
        garment(2, "Camisa"),
    ]
    variants = [
        variant(1, 1, "Bebé"),
        variant(2, 1, "Bebe"),
        variant(3, 2, "Bebé"),
    ]
    items = search.build_items(
        garments, [brand(1, "Taller")], [folder(1, "Vestidos")], variants
    )

    assert items[0]["variants"] == ["bebe"]
    assert ids(search.filter_items(items, {"variants": ["bebe"]})) == [1, 2]
    assert ids(search.filter_items(items, {"variants": ["Bebé"]})) == [1, 2]


def test_variant_filter_excludes_garments_without_variants_and_sets():
    garments = [
        garment(1, "Blusa"),
        garment(2, "Look", kind="conjunto", description="Verano"),
    ]
    items = search.build_items(
        garments,
        [brand(1, "Taller")],
        [folder(1, "Vestidos")],
        [variant(1, 1, "Rojo")],
    )

    assert ids(search.filter_items(items, {"variants": ["rojo"]})) == [1]
    assert ids(search.filter_items(items, {"variants": ["bebe"]})) == []


# --- Talle ------------------------------------------------------------------


def test_size_filter_uses_the_sheet_even_without_stock():
    garments = [garment(1, "Blusa"), garment(2, "Camisa")]
    sizes = [size(1, 90), size(1, 95), size(2, 85)]
    items = search.build_items(
        garments,
        [brand(1, "Taller")],
        [folder(1, "Vestidos")],
        sizes=sizes,
        stock_summaries={1: stock.summary(0), 2: stock.summary(0)},
    )

    assert ids(search.filter_items(items, {"sizes": [90]})) == [1]
    assert ids(search.filter_items(items, {"sizes": [85]})) == [2]
    assert ids(search.filter_items(items, {"sizes": [90, 85]})) == [1, 2]


def test_size_filter_works_for_third_party_and_excludes_sets():
    brands = [brand(1, "Taller"), brand(2, "Proveedor", "terceros")]
    folders = [folder(1, "Vestidos", None, 1), folder(4, "Ropa", None, 2)]
    garments = [
        garment(1, "Blusa", folder_id=1),
        garment(2, "Camisa", folder_id=4),
        garment(3, "Look", kind="conjunto", folder_id=1),
    ]
    sizes = [size(1, 90), size(2, 90), size(3, 90)]
    items = search.build_items(
        garments,
        brands,
        folders,
        sizes=sizes,
        stock_summaries={
            1: stock.summary(0),
            2: ficha_tecnica(),
            3: stock.summary(5),
        },
    )

    assert ids(search.filter_items(items, {"sizes": [90]})) == [1, 2]
    assert ids(
        search.filter_items(items, {"sizes": [90], "states": ["sin_stock"]})
    ) == [1]


def test_the_unique_size_filter_matches_only_unique_garments_in_any_brand_type():
    brands = [brand(1, "Taller"), brand(2, "Proveedor", "terceros")]
    folders = [folder(1, "Vestidos", None, 1), folder(4, "Ropa", None, 2)]
    garments = [
        garment(1, "Blusa"),
        garment(2, "Camisa", folder_id=4, size_mode="unique"),
        garment(3, "Pollera", size_mode="unique"),
        garment(4, "Look", kind="conjunto", size_mode="unique"),
    ]
    items = search.build_items(
        garments,
        brands,
        folders,
        sizes=[size(1, 90)],
        stock_summaries={
            1: stock.summary(0),
            2: ficha_tecnica(),
            3: stock.summary(2),
        },
    )

    assert ids(search.filter_items(items, {"sizes": ["unico"]})) == [2, 3]
    assert ids(search.filter_items(items, {"sizes": [90]})) == [1]
    assert ids(search.filter_items(items, {"sizes": [90, "unico"]})) == [1, 2, 3]
    assert ids(
        search.filter_items(items, {"sizes": ["unico"], "brand_types": ["propia"]})
    ) == [3]



# --- Estado de stock --------------------------------------------------------


def test_state_filter_uses_the_stock_thresholds_0_1_6_7():
    garments = [
        garment(1, "Cero"),
        garment(2, "Uno"),
        garment(3, "Seis"),
        garment(4, "Siete"),
    ]
    items = search.build_items(
        garments,
        [brand(1, "Taller")],
        [folder(1, "Vestidos")],
        stock_summaries={
            1: stock.summary(0),
            2: stock.summary(1),
            3: stock.summary(6),
            4: stock.summary(7),
        },
    )

    assert [item["state"] for item in items] == [
        "sin_stock",
        "poco_stock",
        "poco_stock",
        "con_stock",
    ]
    assert ids(search.filter_items(items, {"states": ["sin_stock"]})) == [1]
    assert ids(search.filter_items(items, {"states": ["poco_stock"]})) == [2, 3]
    assert ids(search.filter_items(items, {"states": ["con_stock"]})) == [4]


def test_set_state_uses_the_minimum_of_own_pieces_counting_archived():
    garments = [
        garment(10, "Pieza archivada", archived=True),
        garment(20, "Look", kind="conjunto", description="Verano"),
    ]
    summary = stock.summary(stock.set_total([8, 3]))
    items = search.build_items(
        garments,
        [brand(1, "Taller")],
        [folder(1, "Vestidos")],
        stock_summaries={20: summary, 10: stock.summary(3)},
    )

    assert ids(items) == [20]
    assert items[0]["stock"]["total"] == 3
    assert items[0]["state"] == "poco_stock"
    assert ids(search.filter_items(items, {"states": ["poco_stock"]})) == [20]


# --- Conjuntos --------------------------------------------------------------


def set_items(with_state=True):
    garments = [
        garment(10, "Look", kind="conjunto", description="Conjunto de verano"),
    ]
    return search.build_items(
        garments,
        [brand(1, "Taller")],
        [folder(1, "Vestidos")],
        stock_summaries={10: stock.summary(7) if with_state else None},
    )


def test_sets_are_found_by_description_and_support_most_filters():
    items = set_items()

    assert ids(search.filter_items(items, {"q": "verano"})) == [10]
    assert ids(search.filter_items(items, {"q": "look"})) == [10]
    assert ids(search.filter_items(items, {"brands": [1]})) == [10]
    assert ids(search.filter_items(items, {"brand_types": ["propia"]})) == [10]
    assert ids(search.filter_items(items, {"folders": [1]})) == [10]
    assert ids(search.filter_items(items, {"states": ["con_stock"]})) == [10]


def test_sets_are_excluded_with_variant_or_size_filters():
    items = set_items()

    assert search.filter_items(items, {"variants": ["bebe"]}) == []
    assert search.filter_items(items, {"sizes": [90]}) == []
    assert search.filter_items(items, {"sizes": ["unico"]}) == []
    assert search.filter_items(items, {"variants": ["bebe"], "sizes": [90]}) == []


def test_set_without_state_is_outside_the_stock_filter():
    items = set_items(with_state=False)

    assert ids(search.filter_items(items, {})) == [10]
    assert items[0]["stock"] is None
    assert items[0]["state"] is None
    assert search.filter_items(items, {"states": ["sin_stock"]}) == []
    assert search.filter_items(items, {"states": ["poco_stock"]}) == []
    assert search.filter_items(items, {"states": ["con_stock"]}) == []


# --- Terceros y archivadas --------------------------------------------------


def test_third_party_is_outside_the_stock_filter_but_there_without_it():
    brands = [brand(1, "Taller"), brand(2, "Proveedor", "terceros")]
    folders = [folder(1, "Vestidos", None, 1), folder(4, "Ropa", None, 2)]
    items = search.build_items(
        [garment(1, "Camisa", folder_id=4)],
        brands,
        folders,
        stock_summaries={1: ficha_tecnica()},
    )

    assert ids(search.filter_items(items, {})) == [1]
    assert items[0]["stock"]["label"] == "Ficha técnica"
    assert ids(search.filter_items(items, {"brands": [2]})) == [1]
    assert search.filter_items(items, {"states": ["sin_stock"]}) == []
    assert search.filter_items(items, {"states": ["poco_stock"]}) == []
    assert search.filter_items(items, {"states": ["con_stock"]}) == []


def test_archived_garments_never_appear():
    garments = [
        garment(1, "Blusa"),
        garment(2, "Camisa", archived=True),
        garment(3, "Conjunto viejo", kind="conjunto", archived=True),
    ]
    items = search.build_items(
        garments,
        [brand(1, "Taller")],
        [folder(1, "Vestidos")],
        stock_summaries={
            1: stock.summary(2),
            2: stock.summary(0),
            3: stock.summary(0),
        },
    )

    assert ids(items) == [1]
    assert ids(search.filter_items(items, {"q": "camisa"})) == []
    assert ids(search.filter_items(items, {"brands": [1]})) == [1]
    assert ids(search.filter_items(items, {"states": ["sin_stock"]})) == []


# --- Orden, vacío y resultado único -----------------------------------------


def test_results_are_sorted_by_name_then_path_and_stay_stable():
    brands = [brand(1, "Taller"), brand(2, "Proveedor", "terceros")]
    folders = [
        folder(1, "B", None, 1),
        folder(2, "A", None, 1),
        folder(4, "Ropa", None, 2),
    ]
    garments = [
        garment(1, "Vestido", folder_id=1),
        garment(2, "Blusa", folder_id=1),
        garment(3, "Blusa", folder_id=2),
        garment(4, "Pollera", folder_id=4),
    ]
    items = search.build_items(garments, brands, folders)

    first = search.sort_items(items)
    second = search.sort_items(items)

    assert [item["name"] for item in first] == [
        "Blusa",
        "Blusa",
        "Pollera",
        "Vestido",
    ]
    assert [item["path"][-1] for item in first[:2]] == ["A", "B"]
    assert ids(first) == ids(second)


def test_no_matches_returns_an_empty_list_and_zero_total():
    result = search.search(
        garments=[garment(1, "Blusa")],
        brands=[brand(1, "Taller")],
        folders=[folder(1, "Vestidos")],
        query="inexistente",
    )

    assert result["results"] == []
    assert result["total"] == 0
    assert result["filters"]["brands"][0]["name"] == "Taller"


def test_a_garment_matching_several_values_appears_once():
    garments = [garment(1, "Blusa")]
    variants = [variant(1, 1, "Bebé"), variant(2, 1, "Bebe")]
    items = search.build_items(
        garments,
        [brand(1, "Taller")],
        [folder(1, "Vestidos"), folder(2, "Largos", 1)],
        variants,
    )

    matched = search.filter_items(
        items,
        {"variants": ["bebe"], "folders": [1, 2]},
        {None: [1], 1: [2]},
    )

    assert ids(matched) == [1]
    assert len(matched) == 1


# --- Opciones de los filtros ------------------------------------------------


def test_options_include_brands_without_folders():
    options = search.build_options(
        [],
        [brand(1, "Taller"), brand(2, "Sola")],
        [folder(1, "Vestidos", None, 1)],
    )

    assert {item["name"] for item in options["brands"]} == {"Taller", "Sola"}


def test_options_deduplicate_variants_and_exclude_unvariant():
    garments = [
        garment(1, "Blusa"),
        garment(2, "Camisa"),
        garment(3, "Pollera"),
        garment(4, "Archivada", archived=True),
    ]
    variants = [
        variant(1, 1, "Bebé"),
        variant(2, 1, "Bebe"),
        variant(3, 2, "Rojito"),
        variant(4, 4, "Oculto"),
    ]
    items = search.build_items(
        garments, [brand(1, "Taller")], [folder(1, "Vestidos")], variants
    )
    options = search.build_options(
        items, [brand(1, "Taller")], [folder(1, "Vestidos")]
    )

    assert [item["key"] for item in options["variants"]] == ["bebe", "rojito"]
    assert options["variants"][0]["label"] == "Bebé"
    assert all(item["label"] != "Sin variante" for item in options["variants"])
    assert all(item["label"] != "Oculto" for item in options["variants"])


def test_variant_option_uses_the_spanish_alphabetical_spelling():
    garments = [garment(1, "Blusa"), garment(2, "Camisa")]
    variants = [
        variant(1, 1, "Bebe"),
        variant(2, 1, "Bebé"),
        variant(3, 2, "Bebé"),
    ]
    items = search.build_items(
        garments, [brand(1, "Taller")], [folder(1, "Vestidos")], variants
    )
    options = search.build_options(
        items, [brand(1, "Taller")], [folder(1, "Vestidos")]
    )

    assert options["variants"] == [{"key": "bebe", "label": "Bebé"}]


def test_options_include_sizes_from_the_sheet_even_without_stock():
    brands = [brand(1, "Taller"), brand(2, "Proveedor", "terceros")]
    folders = [folder(1, "Vestidos", None, 1), folder(4, "Ropa", None, 2)]
    garments = [garment(1, "Blusa"), garment(2, "Camisa", folder_id=4)]
    sizes = [size(1, 95), size(1, 90), size(2, 90)]
    items = search.build_items(
        garments,
        brands,
        folders,
        sizes=sizes,
        stock_summaries={1: stock.summary(0), 2: ficha_tecnica()},
    )

    options = search.build_options(items, brands, folders)

    assert options["sizes"] == [
        {"value": 90, "label": "90"},
        {"value": 95, "label": "95"},
    ]


def test_size_options_include_unique_only_when_a_live_garment_uses_it():
    brands = [brand(1, "Taller")]
    folders = [folder(1, "Vestidos")]
    garments = [
        garment(1, "Blusa", size_mode="unique"),
        garment(2, "Camisa"),
        garment(3, "Archivada", archived=True, size_mode="unique"),
    ]
    items = search.build_items(
        garments,
        brands,
        folders,
        sizes=[size(2, 90), size(3, 95)],
        stock_summaries={1: stock.summary(0), 2: stock.summary(0)},
    )

    options = search.build_options(items, brands, folders)

    assert options["sizes"] == [
        {"value": 90, "label": "90"},
        {"value": "unico", "label": "Único"},
    ]


def test_an_archived_unique_garment_does_not_offer_the_unique_option():
    brands = [brand(1, "Taller")]
    folders = [folder(1, "Vestidos")]
    garments = [garment(1, "Guardada", archived=True, size_mode="unique")]
    items = search.build_items(garments, brands, folders)

    assert search.build_options(items, brands, folders)["sizes"] == []


def test_options_have_folders_with_path_and_the_three_states():
    brands = [brand(1, "Taller"), brand(2, "Proveedor", "terceros")]
    folders = [
        folder(1, "Vestidos", None, 1),
        folder(2, "Largos", 1, 1),
        folder(4, "Ropa", None, 2),
    ]
    items = search.build_items(
        [],
        brands,
        folders,
    )

    options = search.build_options(items, brands, folders)

    assert [item["label"] for item in options["folders"]] == [
        "Proveedor > Ropa",
        "Taller > Vestidos",
        "Taller > Vestidos > Largos",
    ]
    assert options["brand_types"] == [
        {"value": "propia", "label": "Propias"},
        {"value": "terceros", "label": "De terceros"},
    ]
    assert options["states"] == [
        {"value": "sin_stock", "label": "Sin stock"},
        {"value": "poco_stock", "label": "Poco stock"},
        {"value": "con_stock", "label": "Con stock"},
    ]


# --- Composición de la búsqueda ---------------------------------------------


def test_search_returns_results_total_and_filters_ready_to_serialize():
    photo = {"url": "/uploads/a.jpg", "alt": "Foto de Blusa"}
    result = search.search(
        garments=[garment(7, "Blusa", description="Rojo", fabric="Lino")],
        brands=[brand(1, "Taller")],
        folders=[folder(1, "Vestidos", None, 1)],
        stock_summaries={7: stock.summary(4)},
        photos={7: photo},
        filters={"q": "rojo"},
    )

    assert result["total"] == 1
    assert result["total"] == len(result["results"])
    assert set(result) == {"results", "total", "latest", "filters"}
    assert result["latest"] == result["results"]
    assert result["results"] == [
        {
            "garment": {
                "id": 7,
                "name": "Blusa",
                "kind": "prenda",
                "folder_id": 1,
                "size_mode": "numeric",
            },
            "path": ["Taller", "Vestidos"],
            "photo": photo,
            "stock": stock.summary(4),
        }
    ]
    assert set(result["filters"]) == {
        "brands",
        "brand_types",
        "folders",
        "variants",
        "sizes",
        "states",
    }


def test_search_treats_a_blank_query_as_no_text():
    snapshot = {
        "garments": [garment(1, "Blusa"), garment(2, "Vestido")],
        "brands": [brand(1, "Taller")],
        "folders": [folder(1, "Vestidos")],
    }

    assert search.search(**snapshot, query="   ")["total"] == 2
    assert search.search(**snapshot, query="  vestido  ")["total"] == 1


def test_variants_of_third_party_garments_do_not_match_nor_become_options():
    brands = [brand(1, "Taller"), brand(2, "Marca ajena", "terceros")]
    folders = [
        folder(1, "Vestidos", brand_id=1),
        folder(2, "Ajenos", brand_id=2),
    ]
    garments = [
        garment(1, "Blusa", folder_id=1),
        garment(2, "Camisa", folder_id=2),
    ]
    variants = [
        variant(1, 1, "Rojo"),
        variant(2, 2, "Rojo"),
        variant(3, 2, "Verde"),
    ]

    items = search.build_items(garments, brands, folders, variants)

    own, third = items
    assert own["variants"] == ["rojo"]
    assert third["variants"] == []
    assert third["variant_names"] == []
    assert ids(search.filter_items(items, {"variants": ["Rojo"]})) == [1]
    assert ids(search.filter_items(items, {"variants": ["Verde"]})) == []
    options = search.build_options(items, brands, folders)
    assert [option["key"] for option in options["variants"]] == ["rojo"]


# --- Últimas agregadas de Inicio (RF-18, RF-30) -----------------------------


def latest_items(count, archived=()):
    garments = [
        garment(index, f"Prenda {index}", archived=index in archived)
        for index in range(1, count + 1)
    ]
    return search.build_items(
        garments, [brand(1, "Taller")], [folder(1, "Vestidos")]
    )


def latest_garment_ids(result):
    return [item["garment"]["id"] for item in result]


def test_home_latest_returns_zero_one_three_and_four_items():
    assert search.home_latest([]) == []
    assert latest_garment_ids(search.home_latest(latest_items(1))) == [1]
    assert latest_garment_ids(search.home_latest(latest_items(3))) == [3, 2, 1]
    assert latest_garment_ids(search.home_latest(latest_items(5))) == [5, 4, 3, 2]


def test_home_latest_skips_archived_garments_and_promotes_the_next():
    # Las archivadas no entran a los ítems y la siguiente más nueva ocupa su lugar.
    assert latest_garment_ids(
        search.home_latest(latest_items(6, archived={6}))
    ) == [5, 4, 3, 2]
    assert latest_garment_ids(
        search.home_latest(latest_items(3, archived={2, 3}))
    ) == [1]
    assert search.home_latest(latest_items(2, archived={1, 2})) == []


def test_home_latest_orders_by_rising_id_newest_first():
    items = latest_items(4)
    shuffled = [items[2], items[0], items[3], items[1]]

    assert latest_garment_ids(search.home_latest(shuffled)) == [4, 3, 2, 1]
    assert latest_garment_ids(search.home_latest(items, limit=2)) == [4, 3]


def test_home_latest_keeps_the_creation_order_after_editing_or_moving():
    items = latest_items(3)
    # Renombrar o mover no cambia el id: el alta manda y el orden no se altera.
    items[0]["name"] = "Zzz"
    items[0]["path"] = ["Taller", "Otra"]
    items[1]["name"] = "Aaa"

    assert latest_garment_ids(search.home_latest(items)) == [3, 2, 1]


def test_search_returns_latest_independent_of_text_and_filters():
    snapshot = {
        "garments": [
            garment(1, "Blusa", description="Rojo"),
            garment(2, "Vestido", description="Verde"),
            garment(3, "Pollera", description="Azul"),
            garment(4, "Camisa", description="Gris"),
            garment(5, "Saco", description="Negro"),
        ],
        "brands": [brand(1, "Taller")],
        "folders": [folder(1, "Vestidos")],
    }

    plain = search.search(**snapshot)
    filtered = search.search(**snapshot, query="blusa")
    brand_filtered = search.search(**snapshot, filters={"brands": [999]})

    assert latest_garment_ids(plain["latest"]) == [5, 4, 3, 2]
    assert latest_garment_ids(filtered["latest"]) == latest_garment_ids(plain["latest"])
    assert latest_garment_ids(brand_filtered["latest"]) == latest_garment_ids(
        plain["latest"]
    )
    assert filtered["total"] == 1
    assert brand_filtered["total"] == 0
