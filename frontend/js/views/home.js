// Inicio: buscador global, filtros, chips y lista de prendas y conjuntos.

import { loadHome } from "../data.js";
import {
  activeFilterCount,
  emptyFilters,
  filterChips,
  hasActiveSearch,
  openFiltersSheet,
} from "../filters.js";
import {
  el,
  emptyState,
  errorView,
  icon,
  isRouteActive,
  loadingView,
  renderView,
  setShell,
  stockTag,
  tag,
  thumbnail,
} from "../ui.js";

const SEARCH_DELAY = 250;

let filters = emptyFilters();
let options = null;
let optionsLoaded = false;
let searchSeq = 0;
let searchTimer = null;
let viewToken = 0;
let loaded = false;
let nodes = null;

function garmentRow(data) {
  const { garment } = data;
  const path = (data.path || []).join(" > ");
  const photo = data.photo || garment.photos?.[0] || null;
  const alt = photo?.alt || `Foto de ${garment.name}`;
  const stock = stockTag(data.stock ?? garment.stock);
  const tags = [];

  if (garment.kind === "conjunto") {
    tags.push(tag("Conjunto", "conjunto"));
  }
  if (stock) {
    tags.push(stock);
  }

  return el("li", {}, [
    el(
      "a",
      {
        className: "list-row row-main",
        attrs: { href: `#/prendas/${garment.id}` },
      },
      [
        thumbnail(photo, alt, "", 48),
        el("span", { className: "row-text" }, [
          el("span", { className: "row-title", text: garment.name }),
          el("span", { className: "row-subtitle", text: path }),
          tags.length ? el("span", { className: "row-tags" }, tags) : null,
        ]),
        el("span", { className: "row-chevron" }, [icon("chevron", 20)]),
      ],
    ),
  ]);
}

function archivedAccess() {
  return el(
    "ul",
    { className: "list", attrs: { "aria-label": "Archivadas" } },
    [
      el("li", {}, [
        el(
          "a",
          {
            className: "list-row row-main",
            attrs: { href: "#/archivadas" },
          },
          [
            el("span", { className: "row-icon" }, [icon("archive", 22)]),
            el("span", { className: "row-text" }, [
              el("span", { className: "row-title", text: "Archivadas" }),
              el("span", {
                className: "row-subtitle",
                text: "Prendas y conjuntos fuera de las carpetas",
              }),
            ]),
            el("span", { className: "row-chevron" }, [icon("chevron", 20)]),
          ],
        ),
      ]),
    ],
  );
}

function paramsFrom(current) {
  return {
    q: String(current.q || "").trim(),
    brands: current.brands,
    brandTypes: current.brandTypes,
    folders: current.folders,
    variants: current.variants,
    sizes: current.sizes,
    states: current.states,
  };
}

function emptyResult(data) {
  if (hasActiveSearch(filters)) {
    return emptyState(
      "Ningún resultado",
      "Probá con otra palabra o quitá los filtros.",
      el("button", {
        className: "button secondary",
        attrs: { type: "button" },
        text: "Limpiar todo",
        onClick: resetAll,
      }),
    );
  }

  const noBrands = (data.filters?.brands || []).length === 0;
  return emptyState(
    noBrands ? "Todavía no hay marcas" : "Todavía no hay prendas",
    noBrands
      ? "Creá una marca, una carpeta y tu primera prenda."
      : "Abrí una marca, creá una carpeta y agregá tu primera prenda.",
    el("a", {
      className: "button secondary",
      attrs: { href: "#/marcas" },
      text: noBrands ? "Crear la primera marca" : "Ir a Marcas",
    }),
  );
}

function renderResults(data) {
  const total = data.total ?? data.results.length;
  nodes.countStrong.textContent = String(total);
  nodes.countWord.textContent = total === 1 ? "prenda" : "prendas";

  if (data.results.length === 0) {
    nodes.results.replaceChildren(emptyResult(data));
    return;
  }

  nodes.results.replaceChildren(
    el(
      "ul",
      { className: "list", attrs: { "aria-label": "Lista de prendas" } },
      data.results.map(garmentRow),
    ),
  );
}

function updateChrome() {
  const count = activeFilterCount(filters);
  nodes.filterButton.textContent = count > 0 ? `Filtros (${count})` : "Filtros";
  nodes.filterButton.classList.toggle("is-active", count > 0);
  nodes.filterButton.setAttribute(
    "aria-label",
    count > 0
      ? `Filtros, ${count} ${count === 1 ? "activo" : "activos"}`
      : "Filtros",
  );
  nodes.filterButton.disabled = !optionsLoaded;
  nodes.clearSearch.hidden = String(filters.q || "").trim() === "";
  nodes.clearAll.hidden = !hasActiveSearch(filters);
  nodes.chips.replaceChildren(...filterChips(filters, options || {}));
}

async function runSearch() {
  if (!isRouteActive(viewToken)) {
    return;
  }

  const current = ++searchSeq;
  nodes.results.setAttribute("aria-busy", "true");
  if (!loaded) {
    nodes.results.replaceChildren(loadingView("Buscando prendas…"));
  }

  try {
    const data = await loadHome(paramsFrom(filters));
    if (current !== searchSeq || !isRouteActive(viewToken)) {
      return;
    }
    loaded = true;
    options = data.filters || {};
    optionsLoaded = true;
    renderResults(data);
    updateChrome();
  } catch (error) {
    if (current !== searchSeq || !isRouteActive(viewToken)) {
      return;
    }
    nodes.results.replaceChildren(errorView(error.message));
  } finally {
    if (current === searchSeq) {
      nodes.results.removeAttribute("aria-busy");
    }
  }
}

function scheduleSearch() {
  // Invalida cualquier respuesta en vuelo antes de esperar el debounce.
  searchSeq += 1;
  if (searchTimer) {
    clearTimeout(searchTimer);
  }
  searchTimer = setTimeout(() => {
    searchTimer = null;
    runSearch();
  }, SEARCH_DELAY);
}

function resetAll() {
  filters = emptyFilters();
  nodes.input.value = "";
  if (searchTimer) {
    clearTimeout(searchTimer);
    searchTimer = null;
  }
  updateChrome();
  runSearch();
}

function clearSearch() {
  filters.q = "";
  nodes.input.value = "";
  if (searchTimer) {
    clearTimeout(searchTimer);
    searchTimer = null;
  }
  updateChrome();
  runSearch();
  nodes.input.focus();
}

function applyDraft(next) {
  filters = { ...filters, ...next };
  if (searchTimer) {
    clearTimeout(searchTimer);
    searchTimer = null;
  }
  updateChrome();
  runSearch();
}

function openFilters() {
  openFiltersSheet(filters, options || {}, applyDraft);
}

function buildHome() {
  const input = el("input", {
    attrs: {
      type: "search",
      id: "home-search-input",
      placeholder: "Buscar prendas",
      autocomplete: "off",
      enterkeyhint: "search",
    },
  });
  input.value = filters.q;

  const clearSearchButton = el(
    "button",
    {
      className: "icon-button search-clear",
      attrs: { type: "button", "aria-label": "Borrar texto" },
      onClick: clearSearch,
    },
    [el("span", { className: "search-clear-glyph", attrs: { "aria-hidden": "true" }, text: "×" })],
  );

  const filterButton = el("button", {
    className: "secondary filter-button",
    attrs: { type: "button" },
    text: "Filtros",
    onClick: openFilters,
  });

  const searchRow = el("div", { className: "search-row" }, [
    el("label", {
      className: "sr-only",
      attrs: { for: "home-search-input" },
      text: "Buscar prendas",
    }),
    el("div", { className: "search-field" }, [input, clearSearchButton]),
    filterButton,
  ]);

  const chips = el("div", { className: "chips", attrs: { "aria-label": "Filtros activos" } });

  const countStrong = el("strong", { text: "0" });
  const countWord = el("span", { text: "prendas" });
  const clearAll = el("button", {
    className: "text-button",
    attrs: { type: "button" },
    text: "Limpiar todo",
    onClick: resetAll,
  });

  const summary = el("div", { className: "home-head" }, [
    el("div", { className: "home-summary" }, [
      el("p", { className: "section-label", text: "Prendas" }),
      el("p", { className: "home-count" }, [countStrong, countWord]),
    ]),
    clearAll,
  ]);

  const results = el("div", {
    className: "home-results",
    attrs: { id: "home-results", "aria-label": "Resultados" },
  });

  input.addEventListener("input", () => {
    filters.q = input.value;
    updateChrome();
    scheduleSearch();
  });

  nodes = {
    input,
    clearSearch: clearSearchButton,
    filterButton,
    chips,
    countStrong,
    countWord,
    clearAll,
    results,
  };

  updateChrome();
  return [searchRow, chips, summary, results, archivedAccess()];
}

export async function showHomeView(token) {
  viewToken = token;
  setShell({ title: "Inicio", active: "home" });

  if (searchTimer) {
    clearTimeout(searchTimer);
    searchTimer = null;
  }
  loaded = false;

  renderView(...buildHome());
  runSearch();
}
