// Insumos: lista única del taller, alta, tilde de comprado, borrado y limpieza.

import {
  clearBoughtSupplies,
  createSupply,
  deleteSupply,
  listSupplies,
  previewSuppliesClear,
  setSupplyBought,
  updateSupply,
} from "../api.js";
import {
  clearError,
  closeDialog,
  confirmAction,
  el,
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
  toast,
} from "../ui.js";

let activeToken = 0;
let current = null;
let editingSupply = null;

function countsLabel(counts) {
  const parts = [];
  if (counts.pending > 0) {
    parts.push(`${counts.pending} ${counts.pending === 1 ? "pendiente" : "pendientes"}`);
  }
  if (counts.bought > 0) {
    parts.push(`${counts.bought} ${counts.bought === 1 ? "comprado" : "comprados"}`);
  }
  return parts.join(" · ");
}

function supplyRow(supply) {
  const checkbox = el("input", {
    className: "supply-check",
    attrs: {
      type: "checkbox",
      checked: supply.bought,
      "aria-label": `Comprado: ${supply.name}`,
    },
  });

  checkbox.addEventListener("change", () => toggleBought(supply, checkbox));

  return el(
    "li",
    { className: `list-row supply-row${supply.bought ? " is-bought" : ""}` },
    [
      el("label", { className: "supply-toggle" }, [
        el("span", { className: "supply-check-hit" }, [checkbox]),
        el("span", { className: "supply-text" }, [
          el("span", { className: "row-title supply-name", text: supply.name }),
          el("span", {
            className: "row-subtitle",
            text: supply.quantity,
          }),
        ]),
      ]),
      iconButton(`Acciones de ${supply.name}`, "more", () =>
        openActions(supply.name, [
          {
            label: "Editar",
            onSelect: () => openEdit(supply),
          },
          {
            label: "Borrar insumo",
            danger: true,
            onSelect: () => openDelete(supply),
          },
        ]),
      ),
    ],
  );
}

function render() {
  const rows = current.supplies;
  const counts = current.counts;

  if (rows.length === 0) {
    renderView(
      emptyState(
        "Todavía no hay insumos",
        "Anotá lo que falta comprar con la cantidad tal como la decís.",
        el("button", {
          className: "button",
          attrs: { type: "button" },
          text: "Agregar insumo",
          onClick: openCreate,
        }),
      ),
    );
    return;
  }

  const toolbar = el("div", { className: "list-toolbar" }, [
    el("p", { className: "hint", text: countsLabel(counts) }),
    counts.bought > 0
      ? el("button", {
          className: "text-button",
          attrs: { type: "button" },
          text: "Limpiar comprados",
          onClick: openClear,
        })
      : null,
  ]);

  renderView(
    toolbar,
    el(
      "ul",
      { className: "list", attrs: { "aria-label": "Lista de insumos" } },
      rows.map(supplyRow),
    ),
    el(
      "button",
      {
        className: "add-button",
        attrs: { type: "button" },
        onClick: openCreate,
      },
      [icon("plus", 20), el("span", { text: "Agregar insumo" })],
    ),
  );
}

async function reload() {
  const result = await listSupplies();
  if (!isRouteActive(activeToken)) {
    return;
  }
  current = result;
  render();
}

export async function showSuppliesView(token) {
  activeToken = token;
  current = null;
  setShell({ title: "Insumos", active: "insumos" });
  renderView(loadingView("Cargando insumos…"));

  try {
    const result = await listSupplies();
    if (!isRouteActive(token)) {
      return;
    }
    current = result;
    render();
  } catch (error) {
    if (!isRouteActive(token)) {
      return;
    }
    renderView(errorView(error.message));
  }
}

async function toggleBought(supply, checkbox) {
  if (!current) {
    return;
  }
  checkbox.disabled = true;
  try {
    await setSupplyBought(supply.id, checkbox.checked);
    await reload();
  } catch (error) {
    checkbox.checked = supply.bought;
    checkbox.disabled = false;
    toast(error.message);
  }
}

function openCreate() {
  const form = document.getElementById("supply-create-form");
  form.reset();
  clearError("supply-create-error");
  openSheet("supply-create-sheet");
  document.getElementById("supply-create-name").focus();
}

function openEdit(supply) {
  editingSupply = supply;
  const form = document.getElementById("supply-edit-form");
  form.reset();
  document.getElementById("supply-edit-name").value = supply.name;
  document.getElementById("supply-edit-quantity").value = supply.quantity;
  clearError("supply-edit-error");
  openSheet("supply-edit-sheet");
  document.getElementById("supply-edit-name").focus();
}

function openDelete(supply) {
  confirmAction({
    title: "Borrar insumo",
    message: `¿Borrar «${supply.name}» de la lista? Se eliminará definitivamente.`,
    confirmLabel: "Borrar insumo",
    onConfirm: async () => {
      await deleteSupply(supply.id, { confirm: true });
      await reload();
      toast("Se borró el insumo.");
    },
  });
}

async function openClear() {
  try {
    const { counts } = await previewSuppliesClear();
    if (counts.bought === 0) {
      await reload();
      return;
    }
    const message =
      counts.bought === 1
        ? "Se eliminará 1 insumo comprado. Los pendientes se conservan."
        : `Se eliminarán ${counts.bought} insumos comprados. Los pendientes se conservan.`;

    confirmAction({
      title: "Limpiar comprados",
      message,
      confirmLabel: "Limpiar comprados",
      onConfirm: async () => {
        await clearBoughtSupplies();
        await reload();
        toast("Se limpiaron los insumos comprados.");
      },
    });
  } catch (error) {
    toast(error.message);
  }
}

document
  .getElementById("supply-create-form")
  .addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const button = form.querySelector('button[type="submit"]');
    clearError("supply-create-error");
    setBusy(button, true);

    try {
      await createSupply({
        name: document.getElementById("supply-create-name").value,
        quantity: document.getElementById("supply-create-quantity").value,
      });
      closeDialog("supply-create-sheet");
      form.reset();
      await reload();
    } catch (error) {
      showError("supply-create-error", error.message);
    } finally {
      setBusy(button, false);
    }
  });

document
  .getElementById("supply-edit-form")
  .addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!editingSupply) {
      return;
    }

    const form = event.currentTarget;
    const button = form.querySelector('button[type="submit"]');
    clearError("supply-edit-error");
    setBusy(button, true);

    try {
      await updateSupply(editingSupply.id, {
        name: document.getElementById("supply-edit-name").value,
        quantity: document.getElementById("supply-edit-quantity").value,
      });
      closeDialog("supply-edit-sheet");
      editingSupply = null;
      await reload();
      toast("Se guardaron los cambios.");
    } catch (error) {
      showError("supply-edit-error", error.message);
    } finally {
      setBusy(button, false);
    }
  });
