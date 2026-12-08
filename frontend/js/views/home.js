// Inicio: contador y lista de prendas con su ruta.

import { loadHome } from "../data.js";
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
  thumbnail,
} from "../ui.js";

function garmentRow(data) {
  const { garment } = data;
  const path = (data.path || []).join(" > ");
  const photo = garment.photos?.[0] || null;
  const stock = stockTag(data.stock ?? garment.stock);

  return el("li", {}, [
    el(
      "a",
      {
        className: "list-row row-main",
        attrs: { href: `#/prendas/${garment.id}` },
      },
      [
        thumbnail(photo, `Foto de ${garment.name}`),
        el("span", { className: "row-text" }, [
          el("span", { className: "row-title", text: garment.name }),
          el("span", { className: "row-subtitle", text: path }),
          stock ? el("span", { className: "row-tags" }, [stock]) : null,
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

function renderHome({ brands, garments }) {
  const count = garments.length;
  const access = archivedAccess();
  const summary = el("div", { className: "home-summary" }, [
    el("p", { className: "section-label", text: "Prendas" }),
    el("p", { className: "home-count" }, [
      el("strong", { text: String(count) }),
      el("span", { text: count === 1 ? "prenda" : "prendas" }),
    ]),
  ]);

  if (count === 0) {
    const action = el("a", {
      className: "button secondary",
      attrs: { href: "#/marcas" },
      text: brands.length === 0 ? "Crear la primera marca" : "Ir a Marcas",
    });

    return [
      access,
      summary,
      emptyState(
        brands.length === 0 ? "Todavía no hay marcas" : "Todavía no hay prendas",
        brands.length === 0
          ? "Creá una marca, una carpeta y tu primera prenda."
          : "Abrí una marca, creá una carpeta y agregá tu primera prenda.",
        action,
      ),
    ];
  }

  const list = el(
    "ul",
    { className: "list", attrs: { "aria-label": "Lista de prendas" } },
    garments.map(garmentRow),
  );

  return [access, summary, list];
}

export async function showHomeView(token) {
  setShell({ title: "Inicio", active: "home" });
  renderView(loadingView("Cargando prendas…"));

  try {
    const data = await loadHome();
    if (!isRouteActive(token)) {
      return;
    }
    renderView(...renderHome(data));
  } catch (error) {
    if (!isRouteActive(token)) {
      return;
    }
    renderView(errorView(error.message));
  }
}
