// Ficha de prenda: fotos, datos, variantes y acciones.

import {
  archiveGarment,
  createVariant,
  deleteGarment,
  deletePhoto,
  deleteVariant,
  listGarmentSets,
  previewGarmentDeletion,
  previewVariantDeletion,
  replacePhoto,
  unarchiveGarment,
  updateGarment,
  updateStock,
  updateVariant,
  uploadGarmentPhoto,
} from "../api.js";
import { invalidateAll, loadGarment } from "../data.js";
import { openPhotoViewer } from "../photo-viewer.js";
import { renderMemberships, renderSetPieces } from "./sets.js";
import {
  bindSizeEditor,
  bindPhotoPicker,
  clearError,
  clickPhotoInput,
  closeDialog,
  confirmAction,
  el,
  emptiedSetsMessage,
  errorView,
  icon,
  isRouteActive,
  loadingView,
  photoChoiceButtons,
  pickedPhoto,
  renderView,
  resetPhotoPicker,
  setBusy,
  setShell,
  showError,
  stockQuantityLabel,
  stockTag,
  tag,
  thumbnail,
  toast,
} from "../ui.js";

let activeToken = 0;
let data = null;
let replaceTarget = null;
let variantEditTarget = null;
const editSizeEditor = bindSizeEditor(
  document.querySelector('[data-size-editor="garment-edit"]'),
);

// La columna «Único» viaja con `talle = 0` (stock.UNIQUE_TALLE en el backend).
const UNIQUE_TALLE = 0;

function kindLabel(kind) {
  return kind === "conjunto" ? "Conjunto" : "Prenda";
}

function kindTone(kind) {
  return kind === "conjunto" ? "conjunto" : "tecnica";
}

function folderLabel(detail, folderId) {
  const byId = new Map(detail.all_folders.map((folder) => [folder.id, folder]));
  const labels = [];
  const seen = new Set();
  let node = byId.get(folderId);

  while (node && !seen.has(node.id)) {
    seen.add(node.id);
    labels.unshift(node.name);
    node = byId.get(node.parent_id);
  }

  labels.unshift(detail.brand.name);
  return labels.join(" > ");
}

function detailRow(label, value, className = "") {
  return el("div", { className: `detail-row ${className}`.trim() }, [
    el("dt", { text: label }),
    el("dd", { text: value }),
  ]);
}

function photoCard(garment, photo) {
  const photos = garment.photos || [];
  const index = photos.findIndex((item) => item.id === photo.id);
  const image = el("img", {
    attrs: {
      src: photo.url,
      alt: `Foto ${photo.position} de ${garment.name}`,
      loading: "lazy",
    },
  });

  return el("figure", { className: "photo-card" }, [
    el(
      "button",
      {
        className: "photo-open",
        attrs: {
          type: "button",
          "aria-label": `Ver foto ${index + 1} de ${photos.length} a pantalla completa`,
        },
        onClick: () =>
          openPhotoViewer(
            photos.map((item) => ({
              url: item.url,
              alt: `Foto ${item.position} de ${garment.name}`,
            })),
            index,
          ),
      },
      [image],
    ),
    el("figcaption", { className: "photo-actions" }, [
      el("button", {
        className: "secondary",
        attrs: { type: "button" },
        text: "Sacar foto",
        onClick: () => {
          replaceTarget = photo;
          clickPhotoInput("photo-replace-camera");
        },
      }),
      el("button", {
        className: "secondary",
        attrs: { type: "button" },
        text: "Elegir de la galería",
        onClick: () => {
          replaceTarget = photo;
          clickPhotoInput("photo-replace-gallery");
        },
      }),
      el("button", {
        className: "danger",
        attrs: { type: "button" },
        text: "Eliminar",
        onClick: () => openPhotoDelete(photo),
      }),
    ]),
  ]);
}

function photoStrip(garment) {
  const photos = garment.photos || [];
  const canAdd = photos.length < 5;
  const add = el("div", { className: "photo-add" }, [
    photoChoiceButtons({
      className: "photo-add-choices",
      disabled: !canAdd,
      onCamera: () => clickPhotoInput("photo-add-camera"),
      onGallery: () => clickPhotoInput("photo-add-gallery"),
    }),
    canAdd
      ? null
      : el("small", { text: "Ya hay cinco fotos" }),
  ]);

  const cards = photos.map((photo) => photoCard(garment, photo));

  if (photos.length === 0) {
    cards.push(
      el("div", { className: "photo-placeholder-card" }, [
        icon("image", 30),
        el("span", { text: "Todavía no hay fotos." }),
      ]),
    );
  }

  const strip = el(
    "div",
    {
      className: "photo-strip",
      attrs: {
        role: "group",
        "aria-label": "Fotos de la prenda",
      },
    },
    [add, ...cards],
  );

  const hint = canAdd
    ? null
    : el("p", {
        className: "hint photo-hint",
        text: "El máximo es cinco. Eliminá una foto para agregar otra.",
      });

  return el("div", { className: "photo-block" }, [strip, hint]);
}

function variantRow(garment, variant) {
  const actions = [
    el("button", {
      className: "secondary",
      attrs: { type: "button" },
      text: "Editar",
      onClick: () => openVariantEdit(variant),
    }),
  ];

  if (variant.photo) {
    actions.push(
      el("button", {
        className: "secondary",
        attrs: { type: "button" },
        text: "Quitar",
        onClick: () => openVariantPhotoDelete(variant),
      }),
    );
  }

  actions.push(
    el("button", {
      className: "danger-outline",
      attrs: { type: "button" },
      text: "Eliminar",
      onClick: () => openVariantDelete(variant),
    }),
  );

  const photo = thumbnail(
    variant.photo,
    `Foto de la variante ${variant.name}`,
    "variant-thumb",
  );
  const photoSlot = variant.photo
    ? el(
        "button",
        {
          className: "thumb-open",
          attrs: {
            type: "button",
            "aria-label": "Ver foto 1 de 1 a pantalla completa",
          },
          onClick: () =>
            openPhotoViewer(
              [
                {
                  url: variant.photo.url,
                  alt: `Foto de la variante ${variant.name}`,
                },
              ],
              0,
            ),
        },
        [photo],
      )
    : photo;

  return el("li", { className: "variant-item" }, [
    photoSlot,
    el("span", { className: "variant-name", text: variant.name }),
    el("div", { className: "variant-actions" }, actions),
  ]);
}

function variantsBlock(garment) {
  const variants = garment.variants || [];

  return el(
    "section",
    {
      className: "garment-block",
      attrs: { "aria-labelledby": "variants-title" },
    },
    [
      el("div", { className: "section-head" }, [
        el("p", {
          className: "section-label",
          attrs: { id: "variants-title" },
          text: "Variantes",
        }),
        el(
          "button",
          {
            className: "add-inline",
            attrs: { type: "button" },
            onClick: openVariantCreate,
          },
          [icon("plus", 18), el("span", { text: "Variante" })],
        ),
      ]),
      variants.length > 0
        ? el(
            "ul",
            {
              className: "variant-list",
              attrs: { "aria-label": "Variantes de la prenda" },
            },
            variants.map((variant) => variantRow(garment, variant)),
          )
        : el("p", {
            className: "empty-inline",
            text: "Todavía no hay variantes.",
          }),
    ],
  );
}

function quantityLabel(quantity) {
  return `${quantity} ${quantity === 1 ? "unidad" : "unidades"}`;
}

function cellKey(variantId, talle) {
  return `${variantId === null || variantId === undefined ? "none" : variantId}:${talle}`;
}

function refreshStock(stock, garmentId) {
  if (!data || data.garment.id !== garmentId) {
    return;
  }
  if (data.stock) {
    data.stock = { ...data.stock, ...stock };
  }

  const previous = document.querySelector("[data-stock-header]");
  const fresh = stockTag(stock);
  if (previous && fresh) {
    fresh.dataset.stockHeader = "";
    previous.replaceWith(fresh);
  }

  const total = document.querySelector("[data-stock-total]");
  if (total) {
    total.textContent = quantityLabel(stock.total);
  }

  const labelSlot = document.querySelector("[data-stock-label]");
  if (labelSlot) {
    labelSlot.replaceChildren(stockTag(stock));
  }

  invalidateAll();
}

function stockCell(garment, row, size, quantity, errorBox) {
  let saved = quantity;
  let requestId = 0;
  const sizeName = size === UNIQUE_TALLE ? "Único" : `talle ${size}`;

  const input = el("input", {
    className: "stock-input",
    attrs: {
      type: "text",
      inputmode: "numeric",
      autocomplete: "off",
      name: `stock-${row.id ?? "sin-variante"}-${size}`,
      value: String(quantity),
      "aria-label": `Cantidad de ${row.name} en ${sizeName}`,
    },
  });

  const persist = async (raw) => {
    const current = ++requestId;
    try {
      const result = await updateStock(garment.id, {
        variantId: row.id,
        talle: size,
        cantidad: raw,
      });
      if (current !== requestId) {
        return;
      }
      saved = result.cell.cantidad;
      input.value = String(saved);
      errorBox.hidden = true;
      refreshStock(result.stock, garment.id);
    } catch (error) {
      if (current !== requestId) {
        return;
      }
      input.value = String(saved);
      errorBox.textContent = error.message;
      errorBox.hidden = false;
    }
  };

  const step = (delta) => {
    const typed = input.value.trim();
    const base = /^\d+$/.test(typed) ? Number(typed) : saved;
    const next = Math.max(0, base + delta);
    input.value = String(next);
    persist(next);
  };

  input.addEventListener("change", () => persist(input.value));
  input.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      event.preventDefault();
      input.blur();
    }
  });

  return el("td", {}, [
    el("div", { className: "stock-cell" }, [
      el("button", {
        className: "stock-step",
        attrs: {
          type: "button",
          "aria-label": `Restar uno a ${row.name} en ${sizeName}`,
        },
        text: "−",
        onClick: () => step(-1),
      }),
      input,
      el("button", {
        className: "stock-step",
        attrs: {
          type: "button",
          "aria-label": `Sumar uno a ${row.name} en ${sizeName}`,
        },
        text: "+",
        onClick: () => step(1),
      }),
    ]),
  ]);
}

function stockTable(garment, rows, sizes, quantities, errorBox) {
  return el("table", { className: "stock-table" }, [
    el("thead", {}, [
      el("tr", {}, [
        el("th", { attrs: { scope: "col" }, text: "Variante" }),
        ...sizes.map((size) =>
          el("th", {
            attrs: { scope: "col" },
            text: size === UNIQUE_TALLE ? "Único" : String(size),
          }),
        ),
      ]),
    ]),
    el(
      "tbody",
      {},
      rows.map((row) =>
        el("tr", {}, [
          el("th", { attrs: { scope: "row" }, text: row.name }),
          ...sizes.map((size) =>
            stockCell(
              garment,
              row,
              size,
              quantities.get(cellKey(row.id, size)) ?? 0,
              errorBox,
            ),
          ),
        ]),
      ),
    ),
  ]);
}

function stockBlock(garment, stock) {
  const unique = garment.size_mode === "unique";
  const sizes = unique ? [UNIQUE_TALLE] : garment.talles || [];
  const variants = garment.variants || [];
  const savedRows = stock.rows || [];

  // Con variantes, «Sin variante» solo se muestra si ya tiene filas guardadas.
  // Sin variantes siempre se ofrece la fila para poder cargar el stock por talle.
  const rows = variants.map((variant) => ({
    id: variant.id,
    name: variant.name,
  }));
  if (variants.length === 0 || savedRows.some((row) => row.variant_id === null)) {
    rows.push({ id: null, name: "Sin variante" });
  }

  const quantities = new Map();
  for (const row of savedRows) {
    quantities.set(cellKey(row.variant_id, row.talle), row.cantidad);
  }

  const errorBox = el("p", {
    className: "error stock-error",
    attrs: { role: "alert", hidden: true },
  });

  return el(
    "section",
    {
      className: "card stock-block",
      attrs: { "aria-labelledby": "stock-title" },
    },
    [
      el("div", { className: "section-head" }, [
        el("p", {
          className: "section-label",
          attrs: { id: "stock-title" },
          text: "Stock",
        }),
        el("div", { className: "stock-state" }, [
          el("span", {
            className: "stock-total",
            dataset: { stockTotal: "" },
            text: quantityLabel(stock.total),
          }),
          el(
            "span",
            { className: "stock-tag-slot", dataset: { stockLabel: "" } },
            [stockTag(stock)],
          ),
        ]),
      ]),
      sizes.length === 0
        ? el("p", {
            className: "empty-inline",
            text: "Primero agregá talles en la ficha para poder cargar el stock.",
          })
        : el(
            "div",
            {
              className: "stock-scroll",
              attrs: { role: "region", "aria-label": "Tabla de stock" },
            },
            [stockTable(garment, rows, sizes, quantities, errorBox)],
          ),
      sizes.length === 0 ? null : errorBox,
    ],
  );
}

function setStockRow(stock) {
  return el("div", { className: "detail-row" }, [
    el("dt", { text: "Stock calculado" }),
    el("dd", {}, [
      el("span", {
        text: `Se pueden armar ${stock.total} ${
          stock.total === 1 ? "conjunto completo" : "conjuntos completos"
        }.`,
      }),
      el("span", { className: "detail-tag" }, [stockTag(stock)]),
    ]),
  ]);
}

function render() {
  const { garment } = data;
  const isSet = garment.kind === "conjunto";
  // En una marca de terceros la ficha es solo técnica: sin sección de variantes (RF-26).
  const showVariants = !isSet && data.brand.type === "propia";

  const rows = isSet
    ? [
        detailRow(
          "Descripción",
          garment.description || "Sin descripción.",
          "detail-description",
        ),
        data.stock ? setStockRow(data.stock) : null,
      ].filter(Boolean)
    : [
        detailRow("Tela", garment.fabric || "Sin tela."),
        detailRow(
          "Descripción",
          garment.description || "Sin descripción.",
          "detail-description",
        ),
        detailRow(
          "Talles",
          garment.size_mode === "unique"
            ? "Talle único."
            : garment.talles.length > 0
              ? garment.talles.join(", ")
              : "Sin talles.",
        ),
      ];

  const details = el(
    "section",
    {
      className: "card",
      attrs: { "aria-labelledby": "details-title" },
    },
    [
      el("div", { className: "card-head" }, [
        el("p", {
          className: "section-label",
          attrs: { id: "details-title" },
          text: "Ficha",
        }),
        el("button", {
          className: "text-button",
          attrs: { type: "button" },
          text: "Editar",
          onClick: openGarmentEdit,
        }),
      ]),
      el("dl", { className: "details" }, rows),
    ],
  );

  const archived = garment.archived;
  const actions = el("div", { className: "garment-actions" }, [
    el(
      "button",
      {
        className: "secondary",
        attrs: {
          type: "button",
          "aria-label": archived ? "Desarchivar" : "Archivar",
        },
        onClick: openArchiveToggle,
      },
      [
        icon("archive", 20),
        el("span", { text: archived ? "Desarchivar" : "Archivar" }),
      ],
    ),
    el("button", {
      className: "danger",
      attrs: { type: "button" },
      text: isSet ? "Eliminar conjunto" : "Eliminar prenda",
      onClick: openGarmentDelete,
    }),
  ]);

  const headerStock = stockTag(data.stock);
  if (headerStock) {
    headerStock.dataset.stockHeader = "";
  }

  renderView(
    el("article", { className: "garment" }, [
      photoStrip(garment),
      el("header", { className: "garment-head" }, [
        el("div", { className: "garment-meta" }, [
          tag(kindLabel(garment.kind), kindTone(garment.kind)),
          garment.archived ? tag("Archivada", "tecnica") : null,
          headerStock,
        ]),
        el("h2", { className: "garment-name", text: garment.name }),
        el("p", { className: "path", text: (data.path || []).join(" > ") }),
      ]),
      details,
      isSet
        ? renderSetPieces(garment, {
            onChange: reload,
            brandType: data.brand.type,
          })
        : showVariants
          ? variantsBlock(garment)
          : null,
      isSet ? null : data.stock?.editable ? stockBlock(garment, data.stock) : null,
      isSet ? null : renderMemberships(data.sets),
      actions,
    ]),
  );
}

async function reload() {
  if (!data) {
    return;
  }
  await showGarmentView(activeToken, data.garment.id);
}

export async function showGarmentView(token, garmentId) {
  activeToken = token;
  setShell({ title: "Prenda", back: "#/marcas", active: "brands" });
  renderView(loadingView("Cargando ficha…"));

  try {
    const detail = await loadGarment(Number(garmentId));
    const sets =
      detail.garment.kind === "prenda"
        ? (await listGarmentSets(detail.garment.id)).sets
        : [];
    if (!isRouteActive(token)) {
      return;
    }
    data = { ...detail, sets };
    setShell({
      title: detail.garment.name,
      back: detail.garment.archived
        ? "#/archivadas"
        : `#/marcas/${detail.brand.id}/carpeta/${detail.folder.id}`,
      active: "brands",
    });
    render();
  } catch (error) {
    if (!isRouteActive(token)) {
      return;
    }
    renderView(errorView(error.message));
  }
}

function openGarmentEdit() {
  if (data.garment.kind === "conjunto") {
    openSetEdit();
    return;
  }
  const form = document.getElementById("garment-edit-form");
  const garment = data.garment;
  form.reset();
  document.getElementById("garment-edit-name").value = garment.name;
  document.getElementById("garment-edit-description").value =
    garment.description;
  document.getElementById("garment-edit-fabric").value = garment.fabric;
  editSizeEditor.set(garment.talles, garment.size_mode || "numeric");

  const select = document.getElementById("garment-edit-folder");
  select.replaceChildren();
  const folders = [...data.all_folders]
    .map((folder) => ({
      id: folder.id,
      label: folderLabel(data, folder.id),
    }))
    .sort((a, b) => a.label.localeCompare(b.label, "es"));

  for (const folder of folders) {
    select.add(new Option(folder.label, String(folder.id)));
  }
  select.value = String(garment.folder_id);

  clearError("garment-edit-error");
  document.getElementById("garment-edit-sheet").showModal();
  document.getElementById("garment-edit-name").focus();
}

function openSetEdit() {
  const garment = data.garment;
  document.getElementById("set-edit-name").value = garment.name;
  document.getElementById("set-edit-description").value = garment.description;

  const select = document.getElementById("set-edit-folder");
  select.replaceChildren();
  const folders = [...data.all_folders]
    .map((folder) => ({
      id: folder.id,
      label: folderLabel(data, folder.id),
    }))
    .sort((a, b) => a.label.localeCompare(b.label, "es"));

  for (const folder of folders) {
    select.add(new Option(folder.label, String(folder.id)));
  }
  select.value = String(garment.folder_id);

  clearError("set-edit-error");
  document.getElementById("set-edit-sheet").showModal();
  document.getElementById("set-edit-name").focus();
}

function openVariantCreate() {
  const form = document.getElementById("variant-create-form");
  form.reset();
  document.getElementById("variant-create-photo-camera").value = "";
  document.getElementById("variant-create-photo-gallery").value = "";
  const chosen = document.getElementById("variant-create-photo-chosen");
  chosen.textContent = "";
  chosen.hidden = true;
  clearError("variant-create-error");
  document.getElementById("variant-create-sheet").showModal();
  document.getElementById("variant-create-name").focus();
}

function openVariantEdit(variant) {
  variantEditTarget = variant;
  document.getElementById("variant-edit-name").value = variant.name;
  document.getElementById("variant-edit-photo-camera").value = "";
  document.getElementById("variant-edit-photo-gallery").value = "";
  const chosen = document.getElementById("variant-edit-photo-chosen");
  chosen.textContent = "";
  chosen.hidden = true;
  clearError("variant-edit-error");
  document.getElementById("variant-edit-sheet").showModal();
  document.getElementById("variant-edit-name").focus();
}

function openPhotoDelete(photo) {
  confirmAction({
    title: "Eliminar foto",
    message: `¿Eliminar esta foto de «${data.garment.name}»? Se borrará definitivamente.`,
    confirmLabel: "Eliminar foto",
    onConfirm: async () => {
      await deletePhoto(photo.id, { confirm: true });
      invalidateAll();
      await reload();
    },
  });
}

function openVariantPhotoDelete(variant) {
  confirmAction({
    title: "Quitar foto",
    message: `¿Quitar la foto de la variante «${variant.name}»? La variante queda sin foto.`,
    confirmLabel: "Quitar foto",
    onConfirm: async () => {
      await deletePhoto(variant.photo.id, { confirm: true });
      invalidateAll();
      await reload();
    },
  });
}

async function openVariantDelete(variant) {
  try {
    const { counts } = await previewVariantDeletion(variant.id);
    const extra = variant.photo ? " y su foto" : "";
    const stock =
      counts.stock > 0
        ? ` Se ${counts.stock === 1 ? "eliminará" : "eliminarán"} ${stockQuantityLabel(counts.stock)}.`
        : "";
    confirmAction({
      title: "Eliminar variante",
      message: `¿Eliminar la variante «${variant.name}»${extra}?${stock} Se borrará definitivamente.`,
      confirmLabel: "Eliminar variante",
      onConfirm: async () => {
        await deleteVariant(variant.id, { confirm: true });
        invalidateAll();
        await reload();
      },
    });
  } catch (error) {
    toast(error.message);
  }
}

function deletionMessage(garment, counts) {
  const variants = `${counts.variants} ${
    counts.variants === 1 ? "variante" : "variantes"
  }`;
  const photos = `${counts.photos} ${counts.photos === 1 ? "foto" : "fotos"}`;
  if (garment.kind === "conjunto") {
    return `¿Eliminar «${garment.name}»? Se eliminarán ${photos}. Las piezas no se borran.`;
  }
  const stock =
    counts.stock > 0 ? ` y ${stockQuantityLabel(counts.stock)}` : "";
  return `¿Eliminar «${garment.name}»? Se eliminarán ${variants}, ${photos}${stock}.`;
}

async function openGarmentDelete() {
  try {
    const target = data;
    const isSet = target.garment.kind === "conjunto";
    const { counts } = await previewGarmentDeletion(target.garment.id);
    confirmAction({
      title: isSet ? "Eliminar conjunto" : "Eliminar prenda",
      message: deletionMessage(target.garment, counts),
      confirmLabel: isSet ? "Eliminar conjunto" : "Eliminar prenda",
      onConfirm: async () => {
        const result = await deleteGarment(target.garment.id, { confirm: true });
        invalidateAll();
        if (result.emptied_sets?.length) {
          toast(emptiedSetsMessage(result.emptied_sets));
        }
        window.location.hash = `#/marcas/${target.brand.id}/carpeta/${target.folder.id}`;
      },
    });
  } catch (error) {
    toast(error.message);
  }
}

function openArchiveToggle() {
  const target = data;
  const garment = target.garment;
  const archiving = !garment.archived;
  const noun = garment.kind === "conjunto" ? "el conjunto" : "la prenda";

  confirmAction({
    title: archiving ? "Archivar" : "Desarchivar",
    message: archiving
      ? `¿Archivar ${noun} «${garment.name}»? Se ocultará de su carpeta y vas a poder recuperar la ficha desde Archivadas.`
      : `¿Desarchivar ${noun} «${garment.name}»? Volverá a su carpeta.`,
    confirmLabel: archiving ? "Archivar" : "Desarchivar",
    danger: false,
    onConfirm: async () => {
      if (archiving) {
        await archiveGarment(garment.id);
        invalidateAll();
        toast("Se archivó. La ficha está en Archivadas.");
        window.location.hash = `#/marcas/${target.brand.id}/carpeta/${target.folder.id}`;
      } else {
        await unarchiveGarment(garment.id);
        invalidateAll();
        toast("Se desarchivó. La ficha volvió a su carpeta.");
        await reload();
      }
    },
  });
}

document
  .getElementById("garment-edit-form")
  .addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const button = form.querySelector('button[type="submit"]');
    clearError("garment-edit-error");
    setBusy(button, true);

    const initialMode = data.garment.size_mode || "numeric";
    const payload = {
      name: document.getElementById("garment-edit-name").value,
      description: document.getElementById("garment-edit-description").value,
      fabric: document.getElementById("garment-edit-fabric").value,
      ...editSizeEditor.payload(),
      folderId: Number(document.getElementById("garment-edit-folder").value),
    };
    const modeChanged = payload.sizeMode !== initialMode;

    const save = async (confirm = false) => {
      await updateGarment(data.garment.id, { ...payload, confirm });
      invalidateAll();
      closeDialog("garment-edit-sheet");
      await reload();
    };

    try {
      await save();
    } catch (error) {
      if (error.code === "CONFIRMATION_REQUIRED" && modeChanged) {
        const stock = stockQuantityLabel(error.counts?.stock || 0);
        confirmAction({
          title: "Cambiar el modo de talles",
          message: `Se eliminarán ${stock} del modo anterior y la tabla quedará vacía. ¿Querés continuar?`,
          confirmLabel: "Cambiar el modo",
          onConfirm: () => save(true),
        });
      } else if (error.code === "CONFIRMATION_REQUIRED" && error.counts?.stock > 0) {
        const stock = stockQuantityLabel(error.counts.stock);
        confirmAction({
          title: "Quitar talles con stock",
          message: `Se ${error.counts.stock === 1 ? "eliminará" : "eliminarán"} ${stock} al quitar esos talles. ¿Querés continuar?`,
          confirmLabel: "Quitar talles",
          onConfirm: () => save(true),
        });
      } else {
        showError("garment-edit-error", error.message);
      }
    } finally {
      setBusy(button, false);
    }
  });

document
  .getElementById("set-edit-form")
  .addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const button = form.querySelector('button[type="submit"]');
    clearError("set-edit-error");
    setBusy(button, true);

    try {
      await updateGarment(data.garment.id, {
        name: document.getElementById("set-edit-name").value,
        description: document.getElementById("set-edit-description").value,
        folderId: Number(document.getElementById("set-edit-folder").value),
      });
      invalidateAll();
      closeDialog("set-edit-sheet");
      await reload();
    } catch (error) {
      showError("set-edit-error", error.message);
    } finally {
      setBusy(button, false);
    }
  });

for (const inputId of ["photo-add-camera", "photo-add-gallery"]) {
  document
    .getElementById(inputId)
    .addEventListener("change", async (event) => {
      const input = event.currentTarget;
      const file = input.files[0];
      if (!file || !data) {
        return;
      }

      try {
        await uploadGarmentPhoto(data.garment.id, file);
        input.value = "";
        invalidateAll();
        await reload();
      } catch (error) {
        input.value = "";
        toast(error.message);
      }
    });
}

for (const inputId of ["photo-replace-camera", "photo-replace-gallery"]) {
  document
    .getElementById(inputId)
    .addEventListener("change", async (event) => {
      const input = event.currentTarget;
      const file = input.files[0];
      if (!file || !replaceTarget) {
        return;
      }

      try {
        await replacePhoto(replaceTarget.id, file);
        input.value = "";
        invalidateAll();
        await reload();
      } catch (error) {
        input.value = "";
        toast(error.message);
      }
    });
}

bindPhotoPicker({
  cameraId: "variant-create-photo-camera",
  galleryId: "variant-create-photo-gallery",
  cameraButtonId: "variant-create-photo-camera-pick",
  galleryButtonId: "variant-create-photo-gallery-pick",
  labelId: "variant-create-photo-chosen",
});

bindPhotoPicker({
  cameraId: "variant-edit-photo-camera",
  galleryId: "variant-edit-photo-gallery",
  cameraButtonId: "variant-edit-photo-camera-pick",
  galleryButtonId: "variant-edit-photo-gallery-pick",
  labelId: "variant-edit-photo-chosen",
});

document
  .getElementById("variant-create-form")
  .addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!data) {
      return;
    }
    const form = event.currentTarget;
    const button = form.querySelector('button[type="submit"]');
    clearError("variant-create-error");
    setBusy(button, true);

    try {
      await createVariant(data.garment.id, {
        name: document.getElementById("variant-create-name").value,
        file: pickedPhoto(
          "variant-create-photo-camera",
          "variant-create-photo-gallery",
        ),
      });
      invalidateAll();
      closeDialog("variant-create-sheet");
      await reload();
    } catch (error) {
      showError("variant-create-error", error.message);
    } finally {
      // Un fallo no puede dejar la foto elegida para la variante siguiente (RF-67).
      form.reset();
      resetPhotoPicker({
        cameraId: "variant-create-photo-camera",
        galleryId: "variant-create-photo-gallery",
        labelId: "variant-create-photo-chosen",
      });
      setBusy(button, false);
    }
  });

document
  .getElementById("variant-edit-form")
  .addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!variantEditTarget || !data) {
      return;
    }
    const form = event.currentTarget;
    const button = form.querySelector('button[type="submit"]');
    clearError("variant-edit-error");
    setBusy(button, true);

    try {
      await updateVariant(variantEditTarget.id, {
        name: document.getElementById("variant-edit-name").value,
        file: pickedPhoto(
          "variant-edit-photo-camera",
          "variant-edit-photo-gallery",
        ),
      });
      invalidateAll();
      closeDialog("variant-edit-sheet");
      await reload();
    } catch (error) {
      showError("variant-edit-error", error.message);
    } finally {
      // Un fallo no puede dejar la foto elegida para la próxima edición (RF-67).
      form.reset();
      resetPhotoPicker({
        cameraId: "variant-edit-photo-camera",
        galleryId: "variant-edit-photo-gallery",
        labelId: "variant-edit-photo-chosen",
      });
      setBusy(button, false);
    }
  });
