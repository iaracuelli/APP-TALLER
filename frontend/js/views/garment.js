// Ficha de prenda: fotos, datos, variantes y acciones.

import {
  archiveGarment,
  createVariant,
  deleteGarment,
  deletePhoto,
  deleteVariant,
  listGarmentSets,
  previewGarmentDeletion,
  replacePhoto,
  unarchiveGarment,
  updateGarment,
  updateVariant,
  uploadGarmentPhoto,
} from "../api.js";
import { invalidateAll, loadGarment } from "../data.js";
import { openPhotoViewer } from "../photo-viewer.js";
import { renderMemberships, renderSetPieces } from "./sets.js";
import {
  clearError,
  closeDialog,
  confirmAction,
  el,
  emptiedSetsMessage,
  errorView,
  icon,
  isRouteActive,
  loadingView,
  parseSizes,
  renderView,
  setBusy,
  setShell,
  showError,
  tag,
  thumbnail,
  toast,
} from "../ui.js";

let activeToken = 0;
let data = null;
let replaceTarget = null;
let variantEditTarget = null;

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
        text: "Reemplazar",
        onClick: () => {
          replaceTarget = photo;
          const input = document.getElementById("photo-replace-input");
          input.value = "";
          input.click();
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
  const add = el(
    "button",
    {
      className: "photo-add",
      attrs: {
        type: "button",
        "aria-label": "Agregar foto con la cámara o la galería",
        disabled: !canAdd,
      },
      onClick: () => {
        if (canAdd) {
          const input = document.getElementById("photo-add-input");
          input.value = "";
          input.click();
        }
      },
    },
    [
      icon("camera", 30),
      el("span", { text: "Cámara o galería" }),
      canAdd
        ? null
        : el("small", { text: "Ya hay cinco fotos" }),
    ],
  );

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

function render() {
  const { garment } = data;
  const isSet = garment.kind === "conjunto";

  const rows = isSet
    ? [
        detailRow(
          "Descripción",
          garment.description || "Sin descripción.",
          "detail-description",
        ),
      ]
    : [
        detailRow("Tela", garment.fabric || "Sin tela."),
        detailRow(
          "Descripción",
          garment.description || "Sin descripción.",
          "detail-description",
        ),
        detailRow(
          "Talles",
          garment.talles.length > 0 ? garment.talles.join(", ") : "Sin talles.",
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

  renderView(
    el("article", { className: "garment" }, [
      photoStrip(garment),
      el("header", { className: "garment-head" }, [
        el("div", { className: "garment-meta" }, [
          tag(kindLabel(garment.kind), kindTone(garment.kind)),
          garment.archived ? tag("Archivada", "tecnica") : null,
        ]),
        el("h2", { className: "garment-name", text: garment.name }),
        el("p", { className: "path", text: (data.path || []).join(" > ") }),
      ]),
      details,
      isSet ? renderSetPieces(garment, { onChange: reload }) : variantsBlock(garment),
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
  setShell({ title: "Prenda", back: "#/marcas", active: null });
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
      active: null,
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
  document.getElementById("garment-edit-sizes").value = garment.talles.join(", ");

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
  document.getElementById("variant-create-photo").value = "";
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
  document.getElementById("variant-edit-photo").value = "";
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

function openVariantDelete(variant) {
  const extra = variant.photo ? " y su foto" : "";
  confirmAction({
    title: "Eliminar variante",
    message: `¿Eliminar la variante «${variant.name}»${extra}? Se borrará definitivamente.`,
    confirmLabel: "Eliminar variante",
    onConfirm: async () => {
      await deleteVariant(variant.id, { confirm: true });
      invalidateAll();
      await reload();
    },
  });
}

function deletionMessage(garment, counts) {
  const variants = `${counts.variants} ${
    counts.variants === 1 ? "variante" : "variantes"
  }`;
  const photos = `${counts.photos} ${counts.photos === 1 ? "foto" : "fotos"}`;
  if (garment.kind === "conjunto") {
    return `¿Eliminar «${garment.name}»? Se eliminarán ${photos}. Las piezas no se borran.`;
  }
  return `¿Eliminar «${garment.name}»? Se eliminarán ${variants} y ${photos}.`;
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

function showChosenPhoto(inputId, labelId) {
  const file = document.getElementById(inputId).files[0];
  const label = document.getElementById(labelId);

  if (file) {
    label.textContent = `Foto elegida: ${file.name}`;
    label.hidden = false;
  } else {
    label.textContent = "";
    label.hidden = true;
  }
}

document
  .getElementById("garment-edit-form")
  .addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const button = form.querySelector('button[type="submit"]');
    clearError("garment-edit-error");
    setBusy(button, true);

    try {
      await updateGarment(data.garment.id, {
        name: document.getElementById("garment-edit-name").value,
        description: document.getElementById("garment-edit-description").value,
        fabric: document.getElementById("garment-edit-fabric").value,
        talles: parseSizes(document.getElementById("garment-edit-sizes").value),
        folderId: Number(document.getElementById("garment-edit-folder").value),
      });
      invalidateAll();
      closeDialog("garment-edit-sheet");
      await reload();
    } catch (error) {
      showError("garment-edit-error", error.message);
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

document
  .getElementById("photo-add-input")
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

document
  .getElementById("photo-replace-input")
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

document
  .getElementById("variant-create-photo-pick")
  .addEventListener("click", () => {
    document.getElementById("variant-create-photo").click();
  });

document
  .getElementById("variant-create-photo")
  .addEventListener("change", () => {
    showChosenPhoto("variant-create-photo", "variant-create-photo-chosen");
  });

document
  .getElementById("variant-edit-photo-pick")
  .addEventListener("click", () => {
    document.getElementById("variant-edit-photo").click();
  });

document
  .getElementById("variant-edit-photo")
  .addEventListener("change", () => {
    showChosenPhoto("variant-edit-photo", "variant-edit-photo-chosen");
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
        file: document.getElementById("variant-create-photo").files[0],
      });
      invalidateAll();
      closeDialog("variant-create-sheet");
      form.reset();
      await reload();
    } catch (error) {
      showError("variant-create-error", error.message);
    } finally {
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
        file: document.getElementById("variant-edit-photo").files[0],
      });
      invalidateAll();
      closeDialog("variant-edit-sheet");
      await reload();
    } catch (error) {
      showError("variant-edit-error", error.message);
    } finally {
      setBusy(button, false);
    }
  });
