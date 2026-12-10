// Carpetas: ruta tocable, subcarpetas con cantidad, prendas y acciones del árbol.

import {
  createFolder,
  createGarment,
  deleteFolder,
  openFolder,
  previewFolderDeletion,
  updateFolder,
} from "../api.js";
import {
  folderById,
  folderOptions,
  garmentCountInFolder,
  invalidateAll,
  loadBrandSnapshot,
  pathForFolder,
  subfoldersOf,
} from "../data.js";
import {
  bindSizeEditor,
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
  stockTag,
  tag,
  thumbnail,
  toast,
} from "../ui.js";
import { openSetCreate } from "./sets.js";
import {
  getViewMode,
  onViewModeChange,
  viewModeControl,
} from "../view-mode.js";

let activeToken = 0;
let current = null;
let renameTarget = null;
let moveTarget = null;
let viewControl = null;
let garmentPages = { items: [], pagination: null, loading: false };
const createSizeEditor = bindSizeEditor(
  document.querySelector('[data-size-editor="garment-create"]'),
);

function countLabel(count) {
  return `${count} ${count === 1 ? "prenda" : "prendas"}`;
}

function breadcrumb(snapshot, folderId) {
  const nav = el("nav", {
    className: "breadcrumb",
    attrs: { "aria-label": "Ruta de la carpeta" },
  });

  if (folderId === null) {
    nav.append(
      el("span", {
        attrs: { "aria-current": "page" },
        text: snapshot.brand.name,
      }),
    );
    return nav;
  }

  nav.append(
    el("a", {
      attrs: { href: `#/marcas/${snapshot.brand.id}` },
      text: snapshot.brand.name,
    }),
  );

  const byId = new Map(snapshot.folders.map((folder) => [folder.id, folder]));
  const chain = [];
  const seen = new Set();
  let node = byId.get(folderId);

  while (node && !seen.has(node.id)) {
    seen.add(node.id);
    chain.unshift(node);
    node = byId.get(node.parent_id);
  }

  for (const folder of chain) {
    nav.append(
      el("span", {
        className: "breadcrumb-sep",
        attrs: { "aria-hidden": "true" },
        text: ">",
      }),
    );

    if (folder.id === folderId) {
      nav.append(
        el("span", {
          attrs: { "aria-current": "page" },
          text: folder.name,
        }),
      );
    } else {
      nav.append(
        el("a", {
          attrs: {
            href: `#/marcas/${snapshot.brand.id}/carpeta/${folder.id}`,
          },
          text: folder.name,
        }),
      );
    }
  }

  return nav;
}

function folderRow(snapshot, folder) {
  const count = garmentCountInFolder(snapshot, folder.id);

  return el("li", { className: "list-row" }, [
    el(
      "a",
      {
        className: "row-main",
        attrs: {
          href: `#/marcas/${snapshot.brand.id}/carpeta/${folder.id}`,
        },
      },
      [
        el("span", { className: "row-icon" }, [icon("folder", 22)]),
        el("span", { className: "row-text" }, [
          el("span", { className: "row-title", text: folder.name }),
          el("span", { className: "row-subtitle", text: countLabel(count) }),
        ]),
        el("span", { className: "row-chevron" }, [icon("chevron", 20)]),
      ],
    ),
    iconButton(`Acciones de ${folder.name}`, "more", () =>
      openFolderActions(folder),
    ),
  ]);
}

function garmentTags(garment) {
  const stock = stockTag(garment.stock);
  const tags = [];

  if (garment.kind === "conjunto") {
    tags.push(tag("Conjunto", "conjunto"));
  }
  if (stock) {
    tags.push(stock);
  }
  return tags;
}

function garmentRow(garment, path) {
  const tags = garmentTags(garment);

  return el("li", {}, [
    el(
      "a",
      {
        className: "list-row row-main",
        attrs: { href: `#/prendas/${garment.id}` },
      },
      [
        thumbnail(garment.photo || null, `Foto de ${garment.name}`, "", 48),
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

function garmentCard(garment) {
  const tags = garmentTags(garment);

  return el("li", {}, [
    el(
      "a",
      {
        className: "garment-card",
        attrs: { href: `#/prendas/${garment.id}` },
      },
      [
        thumbnail(
          garment.photo || null,
          `Foto de ${garment.name}`,
          "card-thumb",
          200,
        ),
        el("span", { className: "card-text" }, [
          el("span", { className: "card-title", text: garment.name }),
          tags.length ? el("span", { className: "row-tags" }, tags) : null,
        ]),
      ],
    ),
  ]);
}

function garmentNode(garment, path) {
  return getViewMode() === "grid"
    ? garmentCard(garment)
    : garmentRow(garment, path);
}

function renderGarmentList() {
  if (!current || current.folderId === null) {
    return;
  }
  const list = document.getElementById("garment-list");
  if (!list) {
    return;
  }

  const grid = getViewMode() === "grid";
  const path = pathForFolder(current.snapshot, current.folderId).join(" > ");
  list.className = grid ? "card-grid" : "list";
  list.replaceChildren(
    ...garmentPages.items.map((garment) =>
      grid ? garmentCard(garment) : garmentRow(garment, path),
    ),
  );
}

onViewModeChange(() => {
  if (!current || !isRouteActive(activeToken)) {
    return;
  }
  viewControl?.sync();
  renderGarmentList();
});

function moreButton() {
  const button = el("button", {
    className: "more-button",
    attrs: { type: "button" },
    text: "Ver más prendas",
  });
  button.addEventListener("click", () => loadMoreGarments(button));
  return button;
}

async function loadMoreGarments(button) {
  if (
    !current ||
    current.folderId === null ||
    garmentPages.loading ||
    !garmentPages.pagination?.has_more
  ) {
    return;
  }

  garmentPages.loading = true;
  setBusy(button, true);

  try {
    const next = await openFolder(current.folderId, {
      page: garmentPages.pagination.next_page,
      withPhotos: true,
    });
    if (!isRouteActive(activeToken)) {
      return;
    }

    const path = pathForFolder(current.snapshot, current.folderId).join(" > ");
    const list = document.getElementById("garment-list");
    for (const garment of next.garments) {
      list?.append(garmentNode(garment, path));
    }

    garmentPages.items.push(...next.garments);
    garmentPages.pagination = next.pagination;

    if (next.pagination?.has_more) {
      setBusy(button, false);
    } else {
      button.remove();
    }
  } catch (error) {
    toast(error.message);
    setBusy(button, false);
  } finally {
    garmentPages.loading = false;
  }
}

function addButton(label, onClick) {
  return el(
    "button",
    {
      className: "add-button",
      attrs: { type: "button" },
      onClick,
    },
    [icon("plus", 20), el("span", { text: label })],
  );
}

async function renderCurrent() {
  const snapshot = current.snapshot;
  const folderId = current.folderId;
  const children = subfoldersOf(snapshot, folderId);
  const page = folderId === null ? null : snapshot.byFolder.get(folderId);
  garmentPages = {
    items: [...(page?.garments || [])],
    pagination: page?.pagination ?? null,
    loading: false,
  };
  const path =
    folderId === null ? "" : pathForFolder(snapshot, folderId).join(" > ");

  const parts = [breadcrumb(snapshot, folderId)];

  if (children.length > 0) {
    parts.push(el("p", { className: "section-label", text: "Subcarpetas" }));
    parts.push(
      el(
        "ul",
        { className: "list", attrs: { "aria-label": "Subcarpetas" } },
        children.map((folder) => folderRow(snapshot, folder)),
      ),
    );
  }

  viewControl = null;

  if (garmentPages.items.length > 0) {
    const grid = getViewMode() === "grid";
    parts.push(el("p", { className: "section-label", text: "Prendas" }));
    viewControl = viewModeControl();
    parts.push(el("div", { className: "view-mode-bar" }, [viewControl]));
    parts.push(
      el(
        "ul",
        {
          className: grid ? "card-grid" : "list",
          attrs: {
            id: "garment-list",
            "aria-label": "Prendas de la carpeta",
          },
        },
        garmentPages.items.map((garment) =>
          grid ? garmentCard(garment) : garmentRow(garment, path),
        ),
      ),
    );
    if (garmentPages.pagination?.has_more) {
      parts.push(moreButton());
    }
  }

  if (children.length === 0 && garmentPages.items.length === 0) {
    parts.push(
      folderId === null
        ? emptyState(
            "Esta marca todavía no tiene carpetas",
            "Creá la primera carpeta para empezar a guardar prendas.",
          )
        : emptyState(
            "Esta carpeta está vacía",
            "Agregá una carpeta o una prenda con los botones de abajo.",
          ),
    );
  } else if (
    folderId !== null &&
    children.length > 0 &&
    garmentPages.items.length === 0
  ) {
    parts.push(
      el("p", {
        className: "empty-inline",
        text: "No hay prendas en esta carpeta.",
      }),
    );
  }

  const actions = [addButton("Carpeta", openFolderCreate)];
  if (folderId !== null) {
    actions.push(addButton("Prenda", openGarmentCreate));
    actions.push(addButton("Conjunto", openConjuntoCreate));
  }
  parts.push(el("div", { className: "add-actions" }, actions));

  renderView(...parts);
}

async function reloadCurrent() {
  if (!current) {
    return;
  }
  if (current.folderId === null) {
    await showBrandView(activeToken, current.brandId);
  } else {
    await showFolderView(activeToken, current.brandId, current.folderId);
  }
}

export async function showBrandView(token, brandId) {
  activeToken = token;
  setShell({ title: "Carpeta", back: "#/marcas", active: "brands" });
  renderView(loadingView("Cargando carpetas…"));

  try {
    const snapshot = await loadBrandSnapshot(Number(brandId));
    if (!isRouteActive(token)) {
      return;
    }
    current = { brandId: snapshot.brand.id, folderId: null, snapshot };
    setShell({
      title: snapshot.brand.name,
      back: "#/marcas",
      active: "brands",
    });
    await renderCurrent();
  } catch (error) {
    if (!isRouteActive(token)) {
      return;
    }
    renderView(errorView(error.message));
  }
}

export async function showFolderView(token, brandId, folderId) {
  activeToken = token;
  setShell({ title: "Carpeta", back: "#/marcas", active: "brands" });
  renderView(loadingView("Cargando carpeta…"));

  try {
    const snapshot = await loadBrandSnapshot(Number(brandId));
    const folder = folderById(snapshot, Number(folderId));

    if (!folder) {
      throw new Error("La carpeta no existe.");
    }
    if (!isRouteActive(token)) {
      return;
    }

    current = {
      brandId: snapshot.brand.id,
      folderId: folder.id,
      snapshot,
    };
    setShell({
      title: folder.name,
      back:
        folder.parent_id === null
          ? `#/marcas/${snapshot.brand.id}`
          : `#/marcas/${snapshot.brand.id}/carpeta/${folder.parent_id}`,
      active: "brands",
    });
    await renderCurrent();
  } catch (error) {
    if (!isRouteActive(token)) {
      return;
    }
    renderView(errorView(error.message));
  }
}

function openFolderCreate() {
  const form = document.getElementById("folder-create-form");
  form.reset();
  clearError("folder-create-error");
  document.getElementById("folder-create-context").textContent =
    current.folderId === null
      ? `Se creará dentro de «${current.snapshot.brand.name}».`
      : `Se creará dentro de «${pathForFolder(current.snapshot, current.folderId).join(" > ")}».`;
  openSheet("folder-create-sheet");
  document.getElementById("folder-create-name").focus();
}

function openGarmentCreate() {
  if (current.folderId === null) {
    return;
  }
  const form = document.getElementById("garment-create-form");
  form.reset();
  createSizeEditor.set([], "numeric");
  clearError("garment-create-error");
  document.getElementById("garment-create-context").textContent =
    `Se guardará en «${pathForFolder(current.snapshot, current.folderId).join(" > ")}».`;
  openSheet("garment-create-sheet");
  document.getElementById("garment-create-name").focus();
}

function openConjuntoCreate() {
  if (current.folderId === null) {
    return;
  }
  openSetCreate({
    snapshot: current.snapshot,
    folderId: current.folderId,
    onCreated: (conjunto) => {
      window.location.hash = `#/prendas/${conjunto.id}`;
    },
  });
}

function openRename(folder) {
  renameTarget = folder;
  document.getElementById("folder-rename-name").value = folder.name;
  clearError("folder-rename-error");
  openSheet("folder-rename-sheet");
  document.getElementById("folder-rename-name").focus();
}

function openMove(folder) {
  moveTarget = folder;
  const select = document.getElementById("folder-move-target");
  select.replaceChildren();

  for (const option of folderOptions(current.snapshot, folder.id)) {
    select.add(
      new Option(option.label, option.id === null ? "" : String(option.id)),
    );
  }
  select.value = folder.parent_id === null ? "" : String(folder.parent_id);
  clearError("folder-move-error");
  openSheet("folder-move-sheet");
}

function deletionMessage(folder, counts) {
  const add = (amount, singular, plural) =>
    `${amount} ${amount === 1 ? singular : plural}`;

  const stock = counts.stock || 0;
  const parts = [
    add(counts.folders, "subcarpeta", "subcarpetas"),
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
    return `¿Eliminar «${folder.name}»? La carpeta está vacía: ${parts.join(", ")}. Igual hay que confirmar.`;
  }
  return `¿Eliminar «${folder.name}»? Se eliminará este contenido: ${parts.join(", ")}.`;
}

async function openDelete(folder) {
  try {
    const { counts } = await previewFolderDeletion(folder.id);
    confirmAction({
      title: "Eliminar carpeta",
      message: deletionMessage(folder, counts),
      confirmLabel: "Eliminar carpeta",
      onConfirm: async () => {
        const result = await deleteFolder(folder.id, { confirm: true });
        invalidateAll();
        if (result.emptied_sets?.length) {
          toast(emptiedSetsMessage(result.emptied_sets));
        }
        await reloadCurrent();
      },
    });
  } catch (error) {
    toast(error.message);
  }
}

function openFolderActions(folder) {
  openActions(folder.name, [
    { label: "Renombrar", onSelect: () => openRename(folder) },
    { label: "Mover", onSelect: () => openMove(folder) },
    {
      label: "Eliminar carpeta",
      danger: true,
      onSelect: () => openDelete(folder),
    },
  ]);
}

document
  .getElementById("folder-create-form")
  .addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const button = form.querySelector('button[type="submit"]');
    clearError("folder-create-error");
    setBusy(button, true);

    try {
      await createFolder({
        name: document.getElementById("folder-create-name").value,
        brandId: current.brandId,
        parentId: current.folderId,
      });
      invalidateAll();
      closeDialog("folder-create-sheet");
      form.reset();
      await reloadCurrent();
    } catch (error) {
      showError("folder-create-error", error.message);
    } finally {
      setBusy(button, false);
    }
  });

document
  .getElementById("garment-create-form")
  .addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!current || current.folderId === null) {
      return;
    }
    const form = event.currentTarget;
    const button = form.querySelector('button[type="submit"]');
    clearError("garment-create-error");
    setBusy(button, true);

    try {
      await createGarment({
        name: document.getElementById("garment-create-name").value,
        folderId: current.folderId,
        description: document.getElementById("garment-create-description").value,
        fabric: document.getElementById("garment-create-fabric").value,
        ...createSizeEditor.payload(),
      });
      invalidateAll();
      closeDialog("garment-create-sheet");
      form.reset();
      await reloadCurrent();
    } catch (error) {
      showError("garment-create-error", error.message);
    } finally {
      setBusy(button, false);
    }
  });

document
  .getElementById("folder-rename-form")
  .addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const button = form.querySelector('button[type="submit"]');
    clearError("folder-rename-error");
    setBusy(button, true);

    try {
      await updateFolder(renameTarget.id, {
        name: document.getElementById("folder-rename-name").value,
      });
      invalidateAll();
      closeDialog("folder-rename-sheet");
      await reloadCurrent();
    } catch (error) {
      showError("folder-rename-error", error.message);
    } finally {
      setBusy(button, false);
    }
  });

document
  .getElementById("folder-move-form")
  .addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const button = form.querySelector('button[type="submit"]');
    const value = document.getElementById("folder-move-target").value;
    clearError("folder-move-error");
    setBusy(button, true);

    try {
      await updateFolder(moveTarget.id, {
        parentId: value === "" ? null : Number(value),
      });
      invalidateAll();
      closeDialog("folder-move-sheet");
      await reloadCurrent();
    } catch (error) {
      showError("folder-move-error", error.message);
    } finally {
      setBusy(button, false);
    }
  });
