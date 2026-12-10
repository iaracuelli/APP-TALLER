// Hoja de filtros de Inicio y resumen de chips de los valores activos.

import { closeDialog, el, openSheet } from "./ui.js";

const FILTER_KEYS = [
  "brands",
  "brandTypes",
  "folders",
  "variants",
  "sizes",
  "states",
];

export function emptyFilters() {
  return {
    q: "",
    brands: [],
    brandTypes: [],
    folders: [],
    variants: [],
    sizes: [],
    states: [],
  };
}

export function activeFilterCount(filters) {
  return FILTER_KEYS.reduce(
    (total, key) => total + (filters?.[key]?.length || 0),
    0,
  );
}

export function hasActiveSearch(filters) {
  return String(filters?.q || "").trim() !== "" || activeFilterCount(filters) > 0;
}

function copyFilters(filters) {
  return {
    q: filters?.q || "",
    brands: [...(filters?.brands || [])],
    brandTypes: [...(filters?.brandTypes || [])],
    folders: [...(filters?.folders || [])],
    variants: [...(filters?.variants || [])],
    sizes: [...(filters?.sizes || [])],
    states: [...(filters?.states || [])],
  };
}

function sameValue(a, b) {
  return String(a) === String(b);
}

function isSelected(values, value) {
  return values.some((current) => sameValue(current, value));
}

function toggleValue(values, value, selected) {
  const index = values.findIndex((current) => sameValue(current, value));
  if (selected && index === -1) {
    values.push(value);
  } else if (!selected && index !== -1) {
    values.splice(index, 1);
  }
}

function optionLabel(items, matches, fallback) {
  const found = (items || []).find(matches);
  return found ? fallback(found) : "";
}

function findLabel(items, key, value, prefix) {
  let label = "";
  if (key === "brands") {
    label = optionLabel(items, (item) => sameValue(item.id, value), (item) => item.name);
  } else if (key === "brandTypes") {
    label = optionLabel(items, (item) => sameValue(item.value, value), (item) => item.label);
  } else if (key === "folders") {
    label = optionLabel(items, (item) => sameValue(item.id, value), (item) => item.label);
  } else if (key === "variants") {
    label = optionLabel(items, (item) => sameValue(item.key, value), (item) => item.label);
  } else if (key === "sizes") {
    label = optionLabel(items, (item) => sameValue(item.value, value), (item) => item.label);
    if (!label && sameValue(value, "unico")) {
      label = "Único";
    }
  } else if (key === "states") {
    label = optionLabel(items, (item) => sameValue(item.value, value), (item) => item.label);
  }
  return label ? `${prefix}: ${label}` : `${prefix}: ${value}`;
}

// Chips de resumen: texto, cada marca, tipo, carpeta, variante, talle y estado.
export function filterChips(filters, options = {}) {
  const chips = [];
  const add = (text, title = text) =>
    chips.push(el("span", { className: "chip", attrs: { title }, text }));

  const text = String(filters?.q || "").trim();
  if (text) {
    add(`Texto: ${text}`);
  }

  const sections = [
    { key: "brands", listKey: "brands", prefix: "Marca" },
    { key: "brandTypes", listKey: "brand_types", prefix: "Tipo de marca" },
    { key: "folders", listKey: "folders", prefix: "Carpeta" },
    { key: "variants", listKey: "variants", prefix: "Variante" },
    { key: "sizes", listKey: "sizes", prefix: "Talle" },
    { key: "states", listKey: "states", prefix: "Estado" },
  ];

  for (const section of sections) {
    const items = options[section.listKey] || [];
    for (const value of filters?.[section.key] || []) {
      add(findLabel(items, section.key, value, section.prefix));
    }
  }

  return chips;
}

const SECTIONS = [
  {
    key: "brands",
    title: "Marca",
    list: (options) => options.brands || [],
    value: (item) => item.id,
    label: (item) => item.name,
  },
  {
    key: "brandTypes",
    title: "Tipo de marca",
    list: (options) => options.brand_types || [],
    value: (item) => item.value,
    label: (item) => item.label,
  },
  {
    key: "folders",
    title: "Carpeta",
    list: (options) => options.folders || [],
    value: (item) => item.id,
    label: (item) => item.label,
    hint: "Incluye sus subcarpetas",
  },
  {
    key: "variants",
    title: "Variante",
    list: (options) => options.variants || [],
    value: (item) => item.key,
    label: (item) => item.label,
  },
  {
    key: "sizes",
    title: "Talle",
    list: (options) => options.sizes || [],
    value: (item) => item.value,
    label: (item) => item.label,
  },
  {
    key: "states",
    title: "Estado",
    list: (options) => options.states || [],
    value: (item) => item.value,
    label: (item) => item.label,
  },
];

let applyHandler = null;
let draft = null;

function updateClearVisibility() {
  document.getElementById("filters-clear").hidden =
    activeFilterCount(draft) === 0;
}

function optionRow(section, item) {
  const value = section.value(item);
  const input = el("input", {
    attrs: { type: "checkbox", value: String(value) },
  });
  input.checked = isSelected(draft[section.key], value);
  input.addEventListener("change", () => {
    toggleValue(draft[section.key], value, input.checked);
    updateClearVisibility();
  });

  return el("label", { className: "choice filter-choice" }, [
    input,
    el("span", {}, [el("strong", { text: section.label(item) })]),
  ]);
}

function buildSection(section, options) {
  const items = section.list(options);
  const children = [el("legend", { text: section.title })];

  if (section.hint) {
    children.push(el("p", { className: "hint", text: section.hint }));
  }

  if (items.length === 0) {
    children.push(el("p", { className: "hint", text: "Sin opciones disponibles." }));
  } else {
    children.push(
      el(
        "div",
        { className: "filter-options" },
        items.map((item) => optionRow(section, item)),
      ),
    );
  }

  return el("fieldset", { className: "filters-section" }, children);
}

export function openFiltersSheet(filters, options, onApply) {
  applyHandler = onApply;
  draft = copyFilters(filters);

  const container = document.getElementById("filters-sections");
  container.replaceChildren(
    ...SECTIONS.map((section) => buildSection(section, options || {})),
  );
  updateClearVisibility();
  openSheet("filters-sheet");
}

function clearDraft() {
  draft = copyFilters(emptyFilters());
  for (const input of document.querySelectorAll(
    "#filters-sections input[type='checkbox']",
  )) {
    input.checked = false;
  }
  updateClearVisibility();
}

document.getElementById("filters-apply").addEventListener("click", () => {
  if (!applyHandler || !draft) {
    return;
  }
  const handler = applyHandler;
  const next = copyFilters(draft);
  applyHandler = null;
  closeDialog("filters-sheet");
  handler(next);
});

document.getElementById("filters-clear").addEventListener("click", clearDraft);

document.getElementById("filters-sheet").addEventListener("close", () => {
  applyHandler = null;
});
