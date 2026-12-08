// Marcas: listado con tipo visible, alta, renombrado y borrado con conteos.

import {
  createBrand,
  deleteBrand,
  previewBrandDeletion,
  renameBrand,
} from "../api.js";
import { invalidateAll, loadBrands } from "../data.js";
import {
  choiceValue,
  clearError,
  closeDialog,
  confirmAction,
  el,
  emptiedSetsMessage,
  emptyState,
  errorView,
  icon,
  iconButton,
  isRouteActive,
  loadingView,
  openActions,
  openSheet,
  renderView,
  setBusy,
  setShell,
  showError,
  stockQuantityLabel,
  tag,
  toast,
} from "../ui.js";

let activeToken = 0;
let renameTarget = null;

function typeLabel(type) {
  return type === "propia" ? "Propia" : "Terceros";
}

function typeHint(type) {
  return type === "propia" ? "Marca propia" : "Solo ficha técnica";
}

function brandRow(brand) {
  return el("li", { className: "list-row" }, [
    el(
      "a",
      {
        className: "row-main",
        attrs: { href: `#/marcas/${brand.id}` },
      },
      [
        el("span", { className: "row-icon" }, [icon("tag", 22)]),
        el("span", { className: "row-text" }, [
          el("span", { className: "row-title", text: brand.name }),
          el("span", { className: "row-subtitle", text: typeHint(brand.type) }),
        ]),
        tag(
          typeLabel(brand.type),
          brand.type === "propia" ? "propia" : "terceros",
        ),
        el("span", { className: "row-chevron" }, [icon("chevron", 20)]),
      ],
    ),
    iconButton(`Acciones de ${brand.name}`, "more", () =>
      openBrandActions(brand),
    ),
  ]);
}

function renderBrands(brands) {
  if (brands.length === 0) {
    return [
      emptyState(
        "Todavía no hay marcas",
        "Creá la primera marca para empezar a armar sus carpetas y fichas.",
        el("button", {
          className: "button",
          attrs: { type: "button" },
          text: "Crear la primera marca",
          onClick: openCreate,
        }),
      ),
    ];
  }

  return [
    el(
      "ul",
      { className: "list", attrs: { "aria-label": "Lista de marcas" } },
      brands.map(brandRow),
    ),
    el("button", {
      className: "add-button",
      attrs: { type: "button" },
      onClick: openCreate,
    }, [icon("plus", 20), el("span", { text: "Nueva marca" })]),
  ];
}

async function reload() {
  const brands = await loadBrands();
  if (!isRouteActive(activeToken)) {
    return;
  }
  renderView(...renderBrands(brands));
}

export async function showBrandsView(token) {
  activeToken = token;
  setShell({ title: "Marcas", active: "brands" });
  renderView(loadingView("Cargando marcas…"));

  try {
    const brands = await loadBrands();
    if (!isRouteActive(token)) {
      return;
    }
    renderView(...renderBrands(brands));
  } catch (error) {
    if (!isRouteActive(token)) {
      return;
    }
    renderView(errorView(error.message));
  }
}

function openCreate() {
  const form = document.getElementById("brand-create-form");
  form.reset();
  document.querySelector(
    '#brand-create-form input[name="brand-type"][value="propia"]',
  ).checked = true;
  clearError("brand-create-error");
  openSheet("brand-create-sheet");
  document.getElementById("brand-create-name").focus();
}

function openRename(brand) {
  renameTarget = brand;
  document.getElementById("brand-rename-name").value = brand.name;
  clearError("brand-rename-error");
  openSheet("brand-rename-sheet");
  document.getElementById("brand-rename-name").focus();
}

function deletionMessage(brand, counts) {
  const add = (amount, singular, plural) =>
    `${amount} ${amount === 1 ? singular : plural}`;

  const stock = counts.stock || 0;
  const parts = [
    add(counts.folders, "carpeta", "carpetas"),
    add(counts.garments, "prenda", "prendas"),
    add(counts.variants, "variante", "variantes"),
    add(counts.photos, "foto", "fotos"),
  ];
  if (stock > 0) {
    parts.push(stockQuantityLabel(stock));
  }
  const total =
    counts.folders + counts.garments + counts.variants + counts.photos + stock;

  if (total === 0) {
    return `¿Eliminar «${brand.name}»? La marca está vacía: ${parts.join(", ")}. Igual hay que confirmar.`;
  }
  return `¿Eliminar «${brand.name}»? Se eliminará este contenido: ${parts.join(", ")}.`;
}

async function openDelete(brand) {
  try {
    const { counts } = await previewBrandDeletion(brand.id);
    confirmAction({
      title: "Eliminar marca",
      message: deletionMessage(brand, counts),
      confirmLabel: "Eliminar marca",
      onConfirm: async () => {
        const result = await deleteBrand(brand.id, { confirm: true });
        invalidateAll();
        if (result.emptied_sets?.length) {
          toast(emptiedSetsMessage(result.emptied_sets));
        }
        await showBrandsView(activeToken);
      },
    });
  } catch (error) {
    toast(error.message);
  }
}

function openBrandActions(brand) {
  openActions(brand.name, [
    { label: "Renombrar", onSelect: () => openRename(brand) },
    {
      label: "Eliminar marca",
      danger: true,
      onSelect: () => openDelete(brand),
    },
  ]);
}

document
  .getElementById("brand-create-form")
  .addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const button = form.querySelector('button[type="submit"]');
    clearError("brand-create-error");
    setBusy(button, true);

    try {
      await createBrand(
        document.getElementById("brand-create-name").value,
        choiceValue(form, "brand-type"),
      );
      invalidateAll();
      closeDialog("brand-create-sheet");
      form.reset();
      await showBrandsView(activeToken);
    } catch (error) {
      showError("brand-create-error", error.message);
    } finally {
      setBusy(button, false);
    }
  });

document
  .getElementById("brand-rename-form")
  .addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const button = form.querySelector('button[type="submit"]');
    clearError("brand-rename-error");
    setBusy(button, true);

    try {
      await renameBrand(
        renameTarget.id,
        document.getElementById("brand-rename-name").value,
      );
      invalidateAll();
      closeDialog("brand-rename-sheet");
      await showBrandsView(activeToken);
    } catch (error) {
      showError("brand-rename-error", error.message);
    } finally {
      setBusy(button, false);
    }
  });
