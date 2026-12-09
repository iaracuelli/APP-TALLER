// Archivadas: prendas y conjuntos fuera de las carpetas, con desarchivar.

import { listArchived, unarchiveGarment } from "../api.js";
import { invalidateAll } from "../data.js";
import {
  el,
  emptyState,
  errorView,
  icon,
  isRouteActive,
  loadingView,
  renderView,
  setBusy,
  setShell,
  stockTag,
  toast,
} from "../ui.js";

let activeToken = 0;
let items = [];

function kindLabel(kind) {
  return kind === "conjunto" ? "Conjunto" : "Prenda";
}

function archivedRow(garment) {
  const path = (garment.path || []).join(" > ");
  const subtitle = [kindLabel(garment.kind), path].filter(Boolean).join(" · ");
  const stock = stockTag(garment.stock);

  return el("li", {}, [
    el("div", { className: "list-row" }, [
      el(
        "a",
        {
          className: "row-main",
          attrs: { href: `#/prendas/${garment.id}` },
        },
        [
          el("span", { className: "row-icon" }, [
            icon(garment.kind === "conjunto" ? "tag" : "hanger", 22),
          ]),
          el("span", { className: "row-text" }, [
            el("span", { className: "row-title", text: garment.name }),
            el("span", { className: "row-subtitle", text: subtitle }),
            stock ? el("span", { className: "row-tags" }, [stock]) : null,
          ]),
          el("span", { className: "row-chevron" }, [icon("chevron", 20)]),
        ],
      ),
      el("button", {
        className: "secondary archive-row-action",
        attrs: {
          type: "button",
          "aria-label": `Desarchivar ${garment.name}`,
        },
        text: "Desarchivar",
        onClick: (event) => restore(garment, event.currentTarget),
      }),
    ]),
  ]);
}

function render() {
  if (items.length === 0) {
    renderView(
      emptyState(
        "No hay prendas archivadas",
        "Cuando archives una prenda o un conjunto, va a aparecer acá para poder recuperar la ficha.",
      ),
    );
    return;
  }

  renderView(
    el("p", {
      className: "hint",
      text: "Las prendas y conjuntos archivados no se ven en sus carpetas.",
    }),
    el(
      "ul",
      {
        className: "list",
        attrs: { "aria-label": "Prendas archivadas" },
      },
      items.map(archivedRow),
    ),
  );
}

async function restore(garment, button) {
  setBusy(button, true);
  try {
    await unarchiveGarment(garment.id);
    invalidateAll();
    toast(`«${garment.name}» volvió a su carpeta.`);
    const { garments } = await listArchived();
    if (!isRouteActive(activeToken)) {
      return;
    }
    items = garments;
    render();
  } catch (error) {
    toast(error.message);
    setBusy(button, false);
  }
}

export async function showArchivedView(token) {
  activeToken = token;
  setShell({ title: "Archivadas", back: "#/", active: "brands" });
  renderView(loadingView("Cargando archivadas…"));

  try {
    const { garments } = await listArchived();
    if (!isRouteActive(token)) {
      return;
    }
    items = garments;
    render();
  } catch (error) {
    if (!isRouteActive(token)) {
      return;
    }
    renderView(errorView(error.message));
  }
}
