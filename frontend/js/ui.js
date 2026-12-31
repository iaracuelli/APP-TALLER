// Helpers de interfaz: elementos, íconos, hojas, diálogos y estados comunes.

const ICONS = {
  back: '<path d="M15 18l-6-6 6-6"></path>',
  home: '<path d="M3 11l9-8 9 8"></path><path d="M5 10v10h14V10"></path>',
  tag: '<path d="M20.6 13.4l-7.2 7.2a2 2 0 0 1-2.8 0l-7.2-7.2a2 2 0 0 1-.6-1.4V4a1 1 0 0 1 1-1h8a2 2 0 0 1 1.4.6l7.4 7.4a2 2 0 0 1 0 2.4z"></path><circle cx="8" cy="8" r="1.4"></circle>',
  folder: '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V7z"></path>',
  plus: '<path d="M12 5v14M5 12h14"></path>',
  camera: '<path d="M4 8h3l2-3h6l2 3h3v11H4z"></path><circle cx="12" cy="13" r="3.5"></circle>',
  chevron: '<path d="M9 18l6-6-6-6"></path>',
  more: '<circle cx="5" cy="12" r="1.4"></circle><circle cx="12" cy="12" r="1.4"></circle><circle cx="19" cy="12" r="1.4"></circle>',
  image: '<rect x="3" y="5" width="18" height="14" rx="2"></rect><circle cx="8.5" cy="10" r="1.5"></circle><path d="M21 15l-5-5L5 19"></path>',
  edit: '<path d="M12 20h9"></path><path d="M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z"></path>',
  hanger: '<path d="M12 7a2 2 0 1 1 2-2"></path><path d="M12 7v2"></path><path d="M3 17l9-8 9 8H3z"></path>',
  archive: '<rect x="3" y="4" width="18" height="4" rx="1"></rect><path d="M5 8v12h14V8"></path><path d="M10 12h4"></path>',
  list: '<path d="M8 6h13M8 12h13M8 18h13"></path><circle cx="4" cy="6" r="1"></circle><circle cx="4" cy="12" r="1"></circle><circle cx="4" cy="18" r="1"></circle>',
  grid: '<rect x="3" y="3" width="7" height="7" rx="1"></rect><rect x="14" y="3" width="7" height="7" rx="1"></rect><rect x="3" y="14" width="7" height="7" rx="1"></rect><rect x="14" y="14" width="7" height="7" rx="1"></rect>',
};

let routeToken = 0;
let confirmHandler = null;
let toastTimer = null;

export function newRouteToken() {
  routeToken += 1;
  return routeToken;
}

export function isRouteActive(token) {
  return token === routeToken;
}

export function el(tag, props = {}, children = []) {
  const node = document.createElement(tag);

  if (props.className) {
    node.className = props.className;
  }
  if (props.text !== undefined) {
    node.textContent = props.text;
  }
  if (props.attrs) {
    for (const [name, value] of Object.entries(props.attrs)) {
      if (value === false || value === null || value === undefined) {
        continue;
      }
      node.setAttribute(name, value === true ? "" : value);
    }
  }
  if (props.dataset) {
    Object.assign(node.dataset, props.dataset);
  }
  if (props.onClick) {
    node.addEventListener("click", props.onClick);
  }
  if (props.onInput) {
    node.addEventListener("input", props.onInput);
  }

  for (const child of children) {
    if (child !== null && child !== undefined && child !== false) {
      node.append(child);
    }
  }

  return node;
}

export function icon(name, size = 24) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("width", String(size));
  svg.setAttribute("height", String(size));
  svg.setAttribute("fill", "none");
  svg.setAttribute("stroke", "currentColor");
  svg.setAttribute("stroke-width", "2");
  svg.setAttribute("stroke-linecap", "round");
  svg.setAttribute("stroke-linejoin", "round");
  svg.setAttribute("aria-hidden", "true");
  svg.setAttribute("focusable", "false");
  svg.innerHTML = ICONS[name] || "";
  return svg;
}

// Dos botones de foto (cámara y galería) para cada lugar que agrega o reemplaza.
// El input contrario se limpia recién cuando hay un archivo elegido (change),
// así cancelar el selector no borra una foto ya seleccionada.
export function clickPhotoInput(inputId) {
  const input = document.getElementById(inputId);
  input.value = "";
  input.click();
}

export function photoChoiceButtons({
  onCamera,
  onGallery,
  className = "",
  disabled = false,
}) {
  return el("div", { className: `photo-choice-group ${className}`.trim() }, [
    el(
      "button",
      {
        className: "photo-choice",
        attrs: { type: "button", disabled: disabled || null },
        onClick: onCamera,
      },
      [icon("camera", 24), el("span", { text: "Sacar foto" })],
    ),
    el(
      "button",
      {
        className: "photo-choice",
        attrs: { type: "button", disabled: disabled || null },
        onClick: onGallery,
      },
      [icon("image", 24), el("span", { text: "Elegir de la galería" })],
    ),
  ]);
}

export function bindPhotoPicker({
  cameraId,
  galleryId,
  cameraButtonId,
  galleryButtonId,
  labelId = null,
}) {
  const camera = document.getElementById(cameraId);
  const gallery = document.getElementById(galleryId);

  const showChosen = (input) => {
    if (!labelId) {
      return;
    }
    const label = document.getElementById(labelId);
    const file = input.files[0];
    label.textContent = file ? `Foto elegida: ${file.name}` : "";
    label.hidden = !file;
  };

  document
    .getElementById(cameraButtonId)
    .addEventListener("click", () => clickPhotoInput(cameraId));
  document
    .getElementById(galleryButtonId)
    .addEventListener("click", () => clickPhotoInput(galleryId));

  camera.addEventListener("change", () => {
    gallery.value = "";
    showChosen(camera);
  });
  gallery.addEventListener("change", () => {
    camera.value = "";
    showChosen(gallery);
  });
}

export function pickedPhoto(cameraId, galleryId) {
  return (
    document.getElementById(cameraId).files[0] ||
    document.getElementById(galleryId).files[0]
  );
}

// Limpia el selector de foto y la etiqueta «Foto elegida» (RF-67).
export function resetPhotoPicker({ cameraId, galleryId, labelId = null }) {
  document.getElementById(cameraId).value = "";
  document.getElementById(galleryId).value = "";
  if (labelId) {
    const label = document.getElementById(labelId);
    label.textContent = "";
    label.hidden = true;
  }
}

export function iconButton(label, name, onClick) {
  return el(
    "button",
    {
      className: "icon-button",
      attrs: { type: "button", "aria-label": label },
      onClick,
    },
    [icon(name)],
  );
}

export function setShell({ title, back = null, active = null }) {
  document.getElementById("topbar-title").textContent = title;

  const backButton = document.getElementById("back-button");
  backButton.hidden = !back;
  backButton.dataset.href = back || "";

  for (const [id, key] of [
    ["nav-home", "home"],
    ["nav-brands", "brands"],
    ["nav-insumos", "insumos"],
    ["nav-notas", "notas"],
  ]) {
    const item = document.getElementById(id);
    const isActive = key === active;
    item.classList.toggle("is-active", isActive);
    if (isActive) {
      item.setAttribute("aria-current", "page");
    } else {
      item.removeAttribute("aria-current");
    }
  }
}

export function renderView(...nodes) {
  // Mientras se muestra el ingreso no se dibuja ninguna pantalla de la app.
  if (document.body.classList.contains("auth-locked")) {
    return;
  }
  const app = document.getElementById("app");
  app.replaceChildren(...nodes.filter(Boolean));
  window.scrollTo(0, 0);
}

export function loadingView(text = "Cargando…") {
  return el("p", { className: "loading", text });
}

export function errorView(message) {
  return el("div", { className: "empty-state" }, [
    el("strong", { text: "No se pudo cargar" }),
    el("span", { text: message }),
  ]);
}

export function emptyState(title, text, action = null) {
  return el("div", { className: "empty-state" }, [
    el("strong", { text: title }),
    el("span", { text }),
    action,
  ]);
}

export function tag(text, tone = "neutral") {
  return el("span", { className: `tag tag-${tone}`, text });
}

// El estado llega calculado del backend (`state`/`label`); acá solo se elige el tono.
const STOCK_TONES = {
  con_stock: "stock-ok",
  poco_stock: "stock-low",
  sin_stock: "stock-none",
  ficha_tecnica: "tecnica",
};

export function stockTag(stock) {
  if (!stock) {
    return null;
  }
  return tag(stock.label, STOCK_TONES[stock.state] || "neutral");
}

// Texto único para los avisos de pérdida de stock (RF-27 a RF-30).
export function stockQuantityLabel(quantity) {
  return `${quantity} ${quantity === 1 ? "unidad" : "unidades"} de stock`;
}

export function thumbnail(photo, alt, className = "", size = 56) {
  const classes = `thumb ${className}`.trim();
  if (photo?.url) {
    return el("img", {
      className: classes,
      attrs: {
        src: photo.url,
        alt,
        loading: "lazy",
        decoding: "async",
        width: String(size),
        height: String(size),
      },
    });
  }
  return el(
    "span",
    { className: `${classes} thumb-empty`, attrs: { "aria-hidden": "true" } },
    [icon("hanger", 22)],
  );
}

export function showError(id, message) {
  const box = document.getElementById(id);
  box.textContent = message;
  box.hidden = false;
}

export function clearError(id) {
  const box = document.getElementById(id);
  box.textContent = "";
  box.hidden = true;
}

export function openSheet(id) {
  document.getElementById(id).showModal();
}

export function closeDialog(id) {
  const dialog = document.getElementById(id);
  if (dialog?.open) {
    dialog.close();
  }
}

export function setBusy(button, busy) {
  button.disabled = busy;
  button.toggleAttribute("aria-busy", busy);
}

const SIZE_SHORTCUTS = [85, 90, 95, 100, 105, 110, 115];
const SIZE_ERROR = "El talle debe ser un entero positivo.";

function parseSizeInput(raw) {
  const text = String(raw ?? "").trim();
  if (!/^\d+$/.test(text)) {
    return null;
  }
  const value = Number(text);
  return value > 0 ? value : null;
}

// Editor de talles de una ficha: campo + «Agregar», etiquetas quitables,
// atajos 85 a 115 y «Talle único» excluyente (RF-64, RF-65).
export function bindSizeEditor(root) {
  const input = root.querySelector("[data-size-input]");
  const addButton = root.querySelector("[data-size-add]");
  const tags = root.querySelector("[data-size-tags]");
  const shortcuts = root.querySelector("[data-size-shortcuts]");
  const unique = root.querySelector("[data-size-unique]");
  const hint = root.querySelector("[data-size-hint]");
  const errorBox = root.querySelector("[data-size-error]");

  let values = [];
  let mode = "numeric";

  const clearSizeError = () => {
    errorBox.textContent = "";
    errorBox.hidden = true;
  };

  const showSizeError = (message) => {
    errorBox.textContent = message;
    errorBox.hidden = false;
  };

  function renderTags() {
    tags.replaceChildren(
      ...values.map((value) =>
        el("span", { className: "size-tag" }, [
          el("span", { text: String(value) }),
          el("button", {
            className: "size-tag-remove",
            attrs: {
              type: "button",
              "aria-label": `Quitar el talle ${value}`,
            },
            text: "×",
            onClick: () => {
              values = values.filter((current) => current !== value);
              renderTags();
            },
          }),
        ]),
      ),
    );
  }

  function addSize(value) {
    if (mode !== "numeric") {
      return;
    }
    if (!values.includes(value)) {
      values = [...values, value].sort((a, b) => a - b);
      renderTags();
    }
    clearSizeError();
  }

  function addFromInput() {
    const value = parseSizeInput(input.value);
    if (value === null) {
      showSizeError(SIZE_ERROR);
      return;
    }
    addSize(value);
    input.value = "";
    input.focus();
  }

  const shortcutButtons = SIZE_SHORTCUTS.map((value) =>
    el("button", {
      className: "size-shortcut",
      attrs: { type: "button" },
      text: String(value),
      onClick: () => addSize(value),
    }),
  );
  shortcuts.replaceChildren(...shortcutButtons);

  function applyMode() {
    unique.checked = mode === "unique";
    if (mode === "unique") {
      values = [];
    }
    renderTags();
    const disabled = mode === "unique";
    input.disabled = disabled;
    addButton.disabled = disabled;
    for (const button of shortcutButtons) {
      button.disabled = disabled;
    }
    hint.textContent = disabled
      ? "Un talle único no lleva talles numéricos."
      : "Escribí un número y tocá «Agregar». Los atajos solo agregan.";
  }

  addButton.addEventListener("click", addFromInput);
  input.addEventListener("keydown", (event) => {
    if (event.key === "Enter") {
      event.preventDefault();
      addFromInput();
    }
  });
  unique.addEventListener("change", () => {
    mode = unique.checked ? "unique" : "numeric";
    applyMode();
    clearSizeError();
  });

  return {
    set(sizes = [], nextMode = "numeric") {
      values = [...sizes]
        .filter((value) => Number.isInteger(value) && value > 0)
        .sort((a, b) => a - b);
      mode = nextMode === "unique" ? "unique" : "numeric";
      input.value = "";
      applyMode();
      clearSizeError();
    },
    mode: () => mode,
    values: () => [...values],
    payload() {
      return mode === "unique"
        ? { sizeMode: "unique" }
        : { talles: [...values], sizeMode: "numeric" };
    },
  };
}


export function confirmAction({
  title,
  message,
  confirmLabel = "Eliminar",
  danger = true,
  onConfirm,
}) {
  document.getElementById("confirm-title").textContent = title;
  document.getElementById("confirm-text").textContent = message;
  clearError("confirm-error");

  const accept = document.getElementById("confirm-accept");
  accept.textContent = confirmLabel;
  accept.className = danger ? "danger" : "";
  confirmHandler = onConfirm;

  document.getElementById("confirm-dialog").showModal();
}

export function openActions(title, items) {
  document.getElementById("actions-title").textContent = title;
  const list = document.getElementById("actions-list");
  list.replaceChildren();

  for (const item of items) {
    list.append(
      el("button", {
        className: `sheet-action ${item.danger ? "danger" : ""}`.trim(),
        attrs: { type: "button" },
        text: item.label,
        onClick: () => {
          closeDialog("actions-sheet");
          item.onSelect();
        },
      }),
    );
  }

  openSheet("actions-sheet");
}

export function emptiedSetsMessage(sets) {
  const names = sets.map((item) => `«${item.name}»`).join(", ");
  return sets.length === 1
    ? `El conjunto ${names} quedó vacío.`
    : `Los conjuntos ${names} quedaron vacíos.`;
}

export function toast(message) {
  const box = document.getElementById("toast");
  box.textContent = message;
  box.hidden = false;

  if (toastTimer) {
    clearTimeout(toastTimer);
  }
  toastTimer = setTimeout(() => {
    box.hidden = true;
  }, 4000);
}

export function choiceValue(form, name) {
  return form.querySelector(`input[name="${name}"]:checked`)?.value || "";
}

function closeFromButton(event) {
  event.currentTarget.closest("dialog")?.close();
}

for (const button of document.querySelectorAll("[data-close]")) {
  button.addEventListener("click", closeFromButton);
}

for (const dialog of document.querySelectorAll("dialog")) {
  dialog.addEventListener("click", (event) => {
    if (event.target === dialog) {
      dialog.close();
    }
  });
}

// La barra inferior se oculta mientras haya una hoja, un diálogo o el visor abierto.
function syncBarWithDialogs() {
  document.body.classList.toggle(
    "dialog-open",
    Boolean(document.querySelector("dialog[open]")),
  );
}

const dialogObserver = new MutationObserver(syncBarWithDialogs);

for (const dialog of document.querySelectorAll("dialog")) {
  dialogObserver.observe(dialog, {
    attributes: true,
    attributeFilter: ["open"],
  });
}

syncBarWithDialogs();

document.getElementById("back-button").addEventListener("click", (event) => {
  const href = event.currentTarget.dataset.href;
  if (href) {
    window.location.hash = href;
  } else {
    window.history.back();
  }
});

document.getElementById("confirm-accept").addEventListener("click", async (event) => {
  const button = event.currentTarget;
  if (!confirmHandler) {
    return;
  }

  clearError("confirm-error");
  setBusy(button, true);
  try {
    await confirmHandler();
    closeDialog("confirm-dialog");
  } catch (error) {
    showError("confirm-error", error.message);
  } finally {
    setBusy(button, false);
  }
});

document.getElementById("confirm-dialog").addEventListener("close", () => {
  confirmHandler = null;
});
