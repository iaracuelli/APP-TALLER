// Conjuntos: alta con selector de piezas y manejo de las piezas de un conjunto.

import {
  addSetPiece,
  createSet,
  removeSetPiece,
} from "../api.js";
import {
  folderOptions,
  invalidateAll,
  loadHome,
} from "../data.js";
import {
  clearError,
  clickPhotoInput,
  closeDialog,
  confirmAction,
  el,
  icon,
  openSheet,
  setBusy,
  showError,
  tag,
  thumbnail,
  toast,
} from "../ui.js";

let createContext = null;
let pieceContext = null;

const MAX_PHOTOS = 5;

// Con cinco fotos elegidas no se ofrecen cámara ni galería (RF-21).
function setCreatePhotoChoice(full) {
  document.getElementById("set-create-photos-camera-pick").hidden = full;
  document.getElementById("set-create-photos-gallery-pick").hidden = full;
}

async function loadPieceOptions(brandType) {
  let data = null;
  try {
    data = await loadHome({ brandTypes: [brandType] });
  } catch {
    // La lista de prendas no disponible se trata como «no hay prendas» (RF-70).
    return [];
  }
  const results = Array.isArray(data?.results) ? data.results : [];
  return results.filter((item) => item.garment?.kind === "prenda");
}

function pieceLabel(item) {
  return `${item.garment.name} — ${(item.path || []).join(" > ")}`;
}

function pieceChecks(items) {
  const list = Array.isArray(items) ? items : [];

  if (list.length === 0) {
    return [
      el("p", {
        className: "empty-inline",
        text: "No hay prendas para elegir",
      }),
    ];
  }

  return list.map((item) =>
    el("label", { className: "choice pick-row" }, [
      el("input", {
        attrs: { type: "checkbox", name: "piece", value: String(item.garment.id) },
      }),
      thumbnail(item.photo, `Foto de ${item.garment.name}`),
      el("span", {}, [
        el("strong", { text: item.garment.name }),
        el("small", { text: (item.path || []).join(" > ") }),
      ]),
    ]),
  );
}

export async function openSetCreate({ snapshot, folderId, onCreated }) {
  const brandType = snapshot.brand.type;
  createContext = { onCreated, brandType };
  const form = document.getElementById("set-create-form");
  form.reset();
  clearError("set-create-error");

  // «Crear sin piezas» solo existe en una marca de terceros (RF-39).
  document.getElementById("set-create-empty").hidden = brandType !== "terceros";
  document.getElementById("set-create-hint").textContent =
    brandType === "terceros"
      ? "Enlaza prendas de marcas de terceros. No lleva talles, stock ni variantes."
      : "Enlaza prendas de marcas propias. No lleva talles, stock ni variantes.";

  const select = document.getElementById("set-create-folder");
  select.replaceChildren();
  for (const option of folderOptions(snapshot).filter(
    (item) => item.id !== null,
  )) {
    select.add(new Option(option.label, String(option.id)));
  }
  select.value = String(folderId);

  document.getElementById("set-create-photos-camera").value = "";
  document.getElementById("set-create-photos-gallery").value = "";
  const chosen = document.getElementById("set-create-photos-chosen");
  chosen.textContent = "";
  chosen.hidden = true;
  setCreatePhotoChoice(false);

  const container = document.getElementById("set-create-pieces");
  container.replaceChildren(
    el("p", { className: "hint", text: "Cargando prendas…" }),
  );

  document.getElementById("set-create-sheet").showModal();
  document.getElementById("set-create-name").focus();

  try {
    const items = await loadPieceOptions(brandType);
    container.replaceChildren(...pieceChecks(items));
  } catch (error) {
    container.replaceChildren(
      el("p", { className: "error", text: error.message }),
    );
  }
}

function photoCountLabel(count) {
  return `${count} ${count === 1 ? "foto elegida" : "fotos elegidas"}`;
}

export function renderSetPieces(garment, { onChange, brandType }) {
  const pieces = garment.pieces || [];

  const rows = pieces.map((piece) =>
    el("li", { className: "piece-item" }, [
      thumbnail(piece.photo, `Foto de ${piece.name}`, "piece-thumb"),
      el("div", { className: "piece-text" }, [
        el("span", { className: "piece-name", text: piece.name }),
        el("span", {
          className: "piece-path",
          text: (piece.path || []).join(" > "),
        }),
        piece.archived ? tag("Archivada", "tecnica") : null,
      ]),
      el("div", { className: "piece-actions" }, [
        el("button", {
          className: "secondary",
          attrs: { type: "button" },
          text: "Quitar",
          onClick: () => confirmRemovePiece(garment, piece, onChange),
        }),
      ]),
    ]),
  );

  return el(
    "section",
    {
      className: "garment-block",
      attrs: { "aria-labelledby": "pieces-title" },
    },
    [
      el("div", { className: "section-head" }, [
        el("p", {
          className: "section-label",
          attrs: { id: "pieces-title" },
          text: "Piezas",
        }),
        el(
          "button",
          {
            className: "add-inline",
            attrs: { type: "button" },
            onClick: () => openPieceAdd(garment, { onChange, brandType }),
          },
          [icon("plus", 18), el("span", { text: "Pieza" })],
        ),
      ]),
      pieces.length > 0
        ? el(
            "ul",
            {
              className: "piece-list",
              attrs: { "aria-label": "Piezas del conjunto" },
            },
            rows,
          )
        : el("p", {
            className: "empty-inline",
            text: "Este conjunto está vacío. Agregá una pieza para completarlo.",
          }),
    ],
  );
}

function confirmRemovePiece(garment, piece, onChange) {
  confirmAction({
    title: "Quitar pieza",
    message: `¿Quitar «${piece.name}» del conjunto «${garment.name}»? La prenda no se borra.`,
    confirmLabel: "Quitar pieza",
    onConfirm: async () => {
      const result = await removeSetPiece(garment.id, piece.id);
      invalidateAll();
      toast(
        result.empty
          ? "El conjunto quedó vacío."
          : "Pieza quitada del conjunto.",
      );
      await onChange();
    },
  });
}

async function openPieceAdd(garment, { onChange, brandType }) {
  pieceContext = { garment, onChange };
  const form = document.getElementById("set-piece-form");
  form.reset();
  clearError("set-piece-error");

  const typeLabel = brandType === "terceros" ? "marcas de terceros" : "marcas propias";
  document.getElementById("set-piece-context").textContent =
    `Se agregará al conjunto «${garment.name}». Solo se ofrecen prendas de ${typeLabel}.`;

  const select = document.getElementById("set-piece-select");
  select.replaceChildren();
  const existing = new Set((garment.pieces || []).map((piece) => piece.id));
  const submit = form.querySelector('button[type="submit"]');

  openSheet("set-piece-sheet");

  try {
    const items = (await loadPieceOptions(brandType)).filter(
      (item) => !existing.has(item.garment.id),
    );
    for (const item of items) {
      select.add(new Option(pieceLabel(item), String(item.garment.id)));
    }

    const empty = items.length === 0;
    submit.disabled = empty;
    if (empty) {
      select.add(new Option("No hay prendas disponibles", ""));
      document.getElementById("set-piece-context").textContent =
        `No quedan prendas de ${typeLabel} para agregar a este conjunto.`;
    }
  } catch (error) {
    showError("set-piece-error", error.message);
    submit.disabled = true;
  }
}

export function renderMemberships(sets) {
  if (!sets || sets.length === 0) {
    return null;
  }

  return el(
    "section",
    {
      className: "garment-block",
      attrs: { "aria-labelledby": "memberships-title" },
    },
    [
      el("p", {
        className: "section-label",
        attrs: { id: "memberships-title" },
        text: "Forma parte de",
      }),
      el(
        "ul",
        {
          className: "list",
          attrs: { "aria-label": "Conjuntos a los que pertenece" },
        },
        sets.map((conjunto) =>
          el("li", {}, [
            el(
              "a",
              {
                className: "list-row row-main",
                attrs: { href: `#/prendas/${conjunto.id}` },
              },
              [
                el("span", { className: "row-icon" }, [icon("tag", 22)]),
                el("span", { className: "row-text" }, [
                  el("span", { className: "row-title", text: conjunto.name }),
                  el("span", {
                    className: "row-subtitle",
                    text: "Conjunto",
                  }),
                ]),
                el("span", { className: "row-chevron" }, [icon("chevron", 20)]),
              ],
            ),
          ]),
        ),
      ),
    ],
  );
}

for (const [buttonId, inputId, otherId] of [
  [
    "set-create-photos-camera-pick",
    "set-create-photos-camera",
    "set-create-photos-gallery",
  ],
  [
    "set-create-photos-gallery-pick",
    "set-create-photos-gallery",
    "set-create-photos-camera",
  ],
]) {
  document
    .getElementById(buttonId)
    .addEventListener("click", () => clickPhotoInput(inputId));

  document.getElementById(inputId).addEventListener("change", (event) => {
    document.getElementById(otherId).value = "";
    const files = event.currentTarget.files;
    const label = document.getElementById("set-create-photos-chosen");
    if (files.length > 0) {
      label.textContent = photoCountLabel(files.length);
      label.hidden = false;
    } else {
      label.textContent = "";
      label.hidden = true;
    }
    setCreatePhotoChoice(files.length >= MAX_PHOTOS);
  });
}

async function saveNewSet({ withPieces }) {
  const form = document.getElementById("set-create-form");
  const button = form.querySelector('button[type="submit"]');
  const emptyButton = document.getElementById("set-create-empty");
  const pieceIds = withPieces
    ? [...form.querySelectorAll('input[name="piece"]:checked')].map((input) =>
        Number(input.value),
      )
    : [];
  const files = [
    ...document.getElementById("set-create-photos-camera").files,
    ...document.getElementById("set-create-photos-gallery").files,
  ];

  if (pieceIds.length === 0 && createContext?.brandType === "propia") {
    showError(
      "set-create-error",
      "Un conjunto de una marca propia necesita al menos una pieza propia.",
    );
    return;
  }
  if (files.length > MAX_PHOTOS) {
    showError("set-create-error", "El máximo es cinco.");
    return;
  }

  clearError("set-create-error");
  setBusy(button, true);
  setBusy(emptyButton, true);
  try {
    const { set } = await createSet({
      name: document.getElementById("set-create-name").value,
      folderId: Number(document.getElementById("set-create-folder").value),
      description: document.getElementById("set-create-description").value,
      pieceIds,
      files,
    });
    invalidateAll();
    closeDialog("set-create-sheet");
    form.reset();
    toast("Conjunto creado.");
    if (createContext?.onCreated) {
      await createContext.onCreated(set);
    }
  } catch (error) {
    showError("set-create-error", error.message);
  } finally {
    setBusy(button, false);
    setBusy(emptyButton, false);
  }
}

document
  .getElementById("set-create-empty")
  .addEventListener("click", () => saveNewSet({ withPieces: false }));

document
  .getElementById("set-create-form")
  .addEventListener("submit", async (event) => {
    event.preventDefault();
    await saveNewSet({ withPieces: true });
  });

document
  .getElementById("set-piece-form")
  .addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!pieceContext) {
      return;
    }
    const form = event.currentTarget;
    const button = form.querySelector('button[type="submit"]');
    const value = document.getElementById("set-piece-select").value;
    if (!value) {
      return;
    }

    clearError("set-piece-error");
    setBusy(button, true);
    try {
      await addSetPiece(pieceContext.garment.id, Number(value));
      invalidateAll();
      closeDialog("set-piece-sheet");
      toast("Pieza agregada.");
      await pieceContext.onChange();
    } catch (error) {
      showError("set-piece-error", error.message);
    } finally {
      setBusy(button, false);
    }
  });
