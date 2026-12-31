// Inicio: buscador y filtros; sin búsqueda, tarjetas de marcas, Archivadas y últimas 4.

import { isAuthenticated, isPasswordMode, logout } from "../auth.js";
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
  toast,
} from "../ui.js";
import {
  getViewMode,
  onViewModeChange,
  viewModeControl,
} from "../view-mode.js";

const SEARCH_DELAY = 250;

let filters = emptyFilters();
let options = null;
let optionsLoaded = false;
let searchSeq = 0;
let searchTimer = null;
let viewToken = 0;
let loaded = false;
let nodes = null;
let lastData = null;

function garmentTags(data) {
  const stock = stockTag(data.stock ?? data.garment.stock);
  const tags = [];

  if (data.garment.kind === "conjunto") {
    tags.push(tag("Conjunto", "conjunto"));
  }
  if (stock) {
    tags.push(stock);
  }
  return tags;
}

function garmentRow(data) {
  const { garment } = data;
  const path = (data.path || []).join(" > ");
  const photo = data.photo || garment.photos?.[0] || null;
  const alt = photo?.alt || `Foto de ${garment.name}`;
  const tags = garmentTags(data);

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

function garmentCard(data) {
  const { garment } = data;
  const photo = data.photo || garment.photos?.[0] || null;
  const alt = photo?.alt || `Foto de ${garment.name}`;
  const tags = garmentTags(data);

  return el("li", {}, [
    el(
      "a",
      {
        className: "garment-card",
        attrs: { href: `#/prendas/${garment.id}` },
      },
      [
        thumbnail(photo, alt, "card-thumb", 200),
        el("span", { className: "card-text" }, [
          el("span", { className: "card-title", text: garment.name }),
          tags.length ? el("span", { className: "row-tags" }, tags) : null,
        ]),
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

function emptyResult() {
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

function brandCards(brands) {
  return el(
    "ul",
    { className: "card-grid brand-grid", attrs: { "aria-label": "Marcas" } },
    brands.map((brand) =>
      el("li", {}, [
        el(
          "a",
          {
            className: "brand-card",
            attrs: { href: `#/marcas/${brand.id}` },
          },
          [
            el("span", { className: "brand-card-icon" }, [icon("tag", 22)]),
            el("span", { className: "brand-card-name", text: brand.name }),
          ],
        ),
      ]),
    ),
  );
}

function latestSection(latest) {
  // Siempre miniaturas: la preferencia de vista no se aplica a este bloque.
  return el("section", { className: "home-section" }, [
    el("h2", { className: "section-label", text: "Últimas agregadas" }),
    el(
      "ul",
      {
        className: "card-grid",
        attrs: { "aria-label": "Últimas prendas agregadas" },
      },
      latest.map(garmentCard),
    ),
  ]);
}

function renderDefault(data) {
  const brands = data.filters?.brands || [];
  const latest = data.latest || [];
  const children = [];

  if (brands.length === 0) {
    children.push(
      emptyState(
        "Todavía no hay marcas",
        "Creá una marca, una carpeta y tu primera prenda.",
        el("a", {
          className: "button secondary",
          attrs: { href: "#/marcas" },
          text: "Crear la primera marca",
        }),
      ),
    );
  } else {
    children.push(el("h2", { className: "section-label", text: "Marcas" }));
    children.push(brandCards(brands));
  }

  // Archivadas se ofrece también en los dos estados vacíos (RF-18, 001 RF-50).
  children.push(archivedAccess());

  if (brands.length > 0) {
    children.push(
      latest.length > 0
        ? latestSection(latest)
        : emptyState(
            "Todavía no hay prendas",
            "Abrí una marca, creá una carpeta y agregá tu primera prenda.",
            el("a", {
              className: "button secondary",
              attrs: { href: "#/marcas" },
              text: "Ir a Marcas",
            }),
          ),
    );
  }

  nodes.defaultArea.replaceChildren(...children);
}

function renderResults(data) {
  lastData = data;
  const total = data.total ?? data.results.length;
  nodes.countStrong.textContent = String(total);
  nodes.countWord.textContent = total === 1 ? "prenda" : "prendas";

  if (data.results.length === 0) {
    nodes.results.replaceChildren(emptyResult());
    return;
  }

  const grid = getViewMode() === "grid";
  nodes.results.replaceChildren(
    el(
      "ul",
      {
        className: grid ? "card-grid" : "list",
        attrs: { "aria-label": "Lista de prendas" },
      },
      data.results.map(grid ? garmentCard : garmentRow),
    ),
  );
}

function updateChrome() {
  const searching = hasActiveSearch(filters);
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
  nodes.clearAll.hidden = !searching;
  nodes.defaultArea.hidden = searching;
  nodes.summary.hidden = !searching;
  nodes.viewModeBar.hidden = !searching;
  nodes.results.hidden = !searching;
  nodes.viewMode.sync();
  nodes.chips.replaceChildren(...filterChips(filters, options || {}));
}

onViewModeChange(() => {
  if (!nodes || !isRouteActive(viewToken)) {
    return;
  }
  nodes.viewMode.sync();
  // Solo se vuelve a dibujar la misma lista: las últimas 4 son siempre miniaturas.
  if (lastData && hasActiveSearch(filters)) {
    renderResults(lastData);
  }
});

function visibleResults() {
  return hasActiveSearch(filters) ? nodes.results : nodes.defaultArea;
}

async function runSearch() {
  if (!isRouteActive(viewToken)) {
    return;
  }

  const current = ++searchSeq;
  nodes.results.setAttribute("aria-busy", "true");
  if (!loaded) {
    visibleResults().replaceChildren(loadingView("Buscando prendas…"));
  }

  try {
    const data = await loadHome(paramsFrom(filters));
    if (current !== searchSeq || !isRouteActive(viewToken)) {
      return;
    }
    loaded = true;
    options = data.filters || {};
    optionsLoaded = true;
    lastData = data;
    if (hasActiveSearch(filters)) {
      renderResults(data);
    } else {
      renderDefault(data);
    }
    updateChrome();
  } catch (error) {
    if (current !== searchSeq || !isRouteActive(viewToken)) {
      return;
    }
    visibleResults().replaceChildren(errorView(error.message));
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

async function handleLogout() {
  try {
    await logout();
  } catch (error) {
    toast(error.message);
  }
}

function logoutArea() {
  if (!isPasswordMode() || !isAuthenticated()) {
    return null;
  }
  return el("div", { className: "logout-area" }, [
    el("button", {
      className: "secondary",
      attrs: { type: "button" },
      text: "Cerrar sesión",
      onClick: handleLogout,
    }),
  ]);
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

  const viewMode = viewModeControl();
  const viewModeBar = el("div", { className: "view-mode-bar" }, [viewMode]);

  const defaultArea = el("div", {
    className: "home-default",
    attrs: { "aria-label": "Inicio" },
  });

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
    viewMode,
    viewModeBar,
    summary,
    defaultArea,
    results,
  };

  updateChrome();
  return [searchRow, chips, defaultArea, summary, viewModeBar, results, logoutArea()];
}

export async function showHomeView(token) {
  viewToken = token;
  setShell({ title: "Inicio", active: "home" });

  if (searchTimer) {
    clearTimeout(searchTimer);
    searchTimer = null;
  }
  loaded = false;
  lastData = null;

  renderView(...buildHome());
  runSearch();
}
