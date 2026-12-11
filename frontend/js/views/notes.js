// Notas: lista con miniatura, alta con fotos, detalle y visor compartido.

import {
  addNotePhoto,
  createNote,
  deleteNote,
  deleteNotePhoto,
  listNotes,
  openNote,
  previewNoteDeletion,
  updateNote,
} from "../api.js";
import { openPhotoViewer } from "../photo-viewer.js";
import {
  clearError,
  clickPhotoInput,
  closeDialog,
  confirmAction,
  el,
  emptyState,
  errorView,
  icon,
  isRouteActive,
  loadingView,
  openSheet,
  photoChoiceButtons,
  renderView,
  setBusy,
  setShell,
  showError,
  thumbnail,
  toast,
} from "../ui.js";

const MAX_PHOTOS = 5;

// Con cinco fotos elegidas no se ofrecen cámara ni galería (RF-23, RF-28).
function setCreatePhotoChoice(full) {
  document.getElementById("note-create-photos-camera-pick").hidden = full;
  document.getElementById("note-create-photos-gallery-pick").hidden = full;
}

let activeToken = 0;
let current = null;
let createFiles = [];

function noteRow(note) {
  const photo = note.photo;

  return el("li", {}, [
    el(
      "a",
      {
        className: "list-row row-main",
        attrs: { href: `#/notas/${note.id}` },
      },
      [
        photo ? thumbnail(photo, "", "", 56) : null,
        el("span", { className: "row-text" }, [
          el("span", { className: "row-title", text: note.title }),
        ]),
        el("span", { className: "row-chevron" }, [icon("chevron", 20)]),
      ],
    ),
  ]);
}

function renderNotes(notes) {
  if (notes.length === 0) {
    return [
      emptyState(
        "Todavía no hay notas",
        "Guardá una medida, un proveedor o una idea, con o sin fotos.",
        el("button", {
          className: "button",
          attrs: { type: "button" },
          text: "Crear la primera nota",
          onClick: openCreate,
        }),
      ),
    ];
  }

  return [
    el(
      "ul",
      { className: "list", attrs: { "aria-label": "Lista de notas" } },
      notes.map(noteRow),
    ),
    el(
      "button",
      {
        className: "add-button",
        attrs: { type: "button" },
        onClick: openCreate,
      },
      [icon("plus", 20), el("span", { text: "Nueva nota" })],
    ),
  ];
}

export async function showNotesView(token) {
  activeToken = token;
  current = null;
  setShell({ title: "Notas", active: "notas" });
  renderView(loadingView("Cargando notas…"));

  try {
    const { notes } = await listNotes();
    if (!isRouteActive(token)) {
      return;
    }
    renderView(...renderNotes(notes));
  } catch (error) {
    if (!isRouteActive(token)) {
      return;
    }
    renderView(errorView(error.message));
  }
}

function photoAlt(note, index) {
  return `Foto ${index + 1} de ${note.title}`;
}

function viewerList(note) {
  return note.photos.map((photo, index) => ({
    url: photo.url,
    alt: photoAlt(note, index),
  }));
}

function notePhotoCard(note, photo) {
  const index = note.photos.findIndex((item) => item.id === photo.id);
  const photos = note.photos;

  return el("figure", { className: "photo-card" }, [
    el(
      "button",
      {
        className: "photo-open",
        attrs: {
          type: "button",
          "aria-label": `Ver foto ${index + 1} de ${photos.length} a pantalla completa`,
        },
        onClick: () => openPhotoViewer(viewerList(note), index),
      },
      [
        el("img", {
          attrs: {
            src: photo.url,
            alt: photoAlt(note, index),
            loading: "lazy",
          },
        }),
      ],
    ),
    el("figcaption", { className: "photo-actions" }, [
      el("button", {
        className: "danger-outline",
        attrs: { type: "button" },
        text: "Eliminar",
        onClick: () => openPhotoRemove(note, photo),
      }),
    ]),
  ]);
}

function pickNotePhoto(inputId) {
  clickPhotoInput(inputId);
}

function addPhotoCard() {
  return el("div", { className: "photo-add" }, [
    photoChoiceButtons({
      onCamera: () => pickNotePhoto("note-photo-add-camera"),
      onGallery: () => pickNotePhoto("note-photo-add-gallery"),
    }),
  ]);
}

function addPhotoButton() {
  return photoChoiceButtons({
    className: "note-add-photo",
    onCamera: () => pickNotePhoto("note-photo-add-camera"),
    onGallery: () => pickNotePhoto("note-photo-add-gallery"),
  });
}

function renderNote() {
  const note = current;
  const photos = note.photos;
  const canAdd = photos.length < MAX_PHOTOS;

  renderView(
    el("article", { className: "note-detail" }, [
      el("h2", { className: "note-detail-title", text: note.title }),
      note.text ? el("p", { className: "note-text", text: note.text }) : null,
      photos.length > 0
        ? el(
            "div",
            {
              className: "photo-strip",
              attrs: { role: "group", "aria-label": "Fotos de la nota" },
            },
            [
              canAdd ? addPhotoCard() : null,
              ...photos.map((photo) => notePhotoCard(note, photo)),
            ],
          )
        : canAdd
          ? addPhotoButton()
          : null,
      el("div", { className: "note-actions" }, [
        el("button", {
          className: "secondary",
          attrs: { type: "button" },
          text: "Editar",
          onClick: openEditNote,
        }),
        el("button", {
          className: "danger",
          attrs: { type: "button" },
          text: "Eliminar nota",
          onClick: openDeleteNote,
        }),
      ]),
    ]),
  );
}

async function loadDetail(noteId) {
  const { note } = await openNote(noteId);
  if (!isRouteActive(activeToken)) {
    return;
  }
  current = note;
  setShell({ title: "Nota", back: "#/notas", active: "notas" });
  renderNote();
}

export async function showNoteView(token, noteId) {
  activeToken = token;
  current = null;
  setShell({ title: "Nota", back: "#/notas", active: "notas" });
  renderView(loadingView("Cargando nota…"));

  try {
    await loadDetail(Number(noteId));
  } catch (error) {
    if (!isRouteActive(token)) {
      return;
    }
    renderView(errorView(error.message));
  }
}

function openCreate() {
  const form = document.getElementById("note-create-form");
  form.reset();
  createFiles = [];
  document.getElementById("note-create-photos-camera").value = "";
  document.getElementById("note-create-photos-gallery").value = "";
  clearError("note-create-error");

  const chosen = document.getElementById("note-create-photos-chosen");
  chosen.textContent = "";
  chosen.hidden = true;
  setCreatePhotoChoice(false);

  openSheet("note-create-sheet");
  document.getElementById("note-create-title").focus();
}

function openEditNote() {
  if (!current) {
    return;
  }

  const form = document.getElementById("note-edit-form");
  form.reset();
  document.getElementById("note-edit-title").value = current.title;
  document.getElementById("note-edit-text").value = current.text;
  clearError("note-edit-error");
  openSheet("note-edit-sheet");
  document.getElementById("note-edit-title").focus();
}

function openPhotoRemove(note, photo) {
  confirmAction({
    title: "Eliminar foto",
    message: `¿Eliminar esta foto de «${note.title}»? Se borrará definitivamente y quedará un lugar libre.`,
    confirmLabel: "Eliminar foto",
    onConfirm: async () => {
      await deleteNotePhoto(note.id, photo.id, { confirm: true });
      await loadDetail(note.id);
      toast("Se eliminó la foto.");
    },
  });
}

async function openDeleteNote() {
  const note = current;
  try {
    const { counts } = await previewNoteDeletion(note.id);
    const message =
      counts.photos > 0
        ? `¿Eliminar la nota «${note.title}»? Se eliminarán ${counts.photos} ${
            counts.photos === 1 ? "foto" : "fotos"
          } y el texto de la nota.`
        : `¿Eliminar la nota «${note.title}»? Se eliminará definitivamente.`;

    confirmAction({
      title: "Eliminar nota",
      message,
      confirmLabel: "Eliminar nota",
      onConfirm: async () => {
        await deleteNote(note.id, { confirm: true });
        current = null;
        window.location.hash = "#/notas";
        toast("Se borró la nota.");
      },
    });
  } catch (error) {
    toast(error.message);
  }
}

function updateCreateFiles(chosen) {
  createFiles = Array.from(chosen).slice(0, MAX_PHOTOS);

  const label = document.getElementById("note-create-photos-chosen");
  if (createFiles.length > 0) {
    label.textContent = `Fotos elegidas: ${createFiles.length} de ${MAX_PHOTOS}.`;
    label.hidden = false;
  } else {
    label.textContent = "";
    label.hidden = true;
  }

  if (chosen.length > MAX_PHOTOS) {
    showError(
      "note-create-error",
      `El máximo es cinco. Se van a guardar las primeras cinco.`,
    );
  } else {
    clearError("note-create-error");
  }

  setCreatePhotoChoice(createFiles.length >= MAX_PHOTOS);
}

for (const [buttonId, inputId, otherId] of [
  [
    "note-create-photos-camera-pick",
    "note-create-photos-camera",
    "note-create-photos-gallery",
  ],
  [
    "note-create-photos-gallery-pick",
    "note-create-photos-gallery",
    "note-create-photos-camera",
  ],
]) {
  document
    .getElementById(buttonId)
    .addEventListener("click", () => clickPhotoInput(inputId));

  document.getElementById(inputId).addEventListener("change", (event) => {
    document.getElementById(otherId).value = "";
    updateCreateFiles(event.currentTarget.files || []);
  });
}

document
  .getElementById("note-create-form")
  .addEventListener("submit", async (event) => {
    event.preventDefault();
    const form = event.currentTarget;
    const button = form.querySelector('button[type="submit"]');
    clearError("note-create-error");
    setBusy(button, true);

    try {
      const result = await createNote({
        title: document.getElementById("note-create-title").value,
        text: document.getElementById("note-create-text").value,
        files: createFiles,
      });
      createFiles = [];
      closeDialog("note-create-sheet");
      form.reset();

      const failed = result.photo_errors?.length || 0;
      if (failed > 0) {
        const reason = result.photo_errors[0].message;
        toast(
          failed === 1
            ? `La nota se guardó, pero una foto no se pudo agregar: ${reason}. Probá de nuevo desde la nota.`
            : `La nota se guardó, pero ${failed} fotos no se pudieron agregar: ${reason}. Probá de nuevo desde la nota.`,
        );
      }

      window.location.hash = `#/notas/${result.note.id}`;
    } catch (error) {
      showError("note-create-error", error.message);
    } finally {
      setBusy(button, false);
    }
  });

document
  .getElementById("note-edit-form")
  .addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!current) {
      return;
    }

    const noteId = current.id;
    const token = activeToken;
    const form = event.currentTarget;
    const button = form.querySelector('button[type="submit"]');
    clearError("note-edit-error");
    setBusy(button, true);

    try {
      const { note } = await updateNote(noteId, {
        title: document.getElementById("note-edit-title").value,
        text: document.getElementById("note-edit-text").value,
      });
      closeDialog("note-edit-sheet");
      if (isRouteActive(token) && current?.id === noteId) {
        current = note;
        renderNote();
      }
      toast("Se guardaron los cambios.");
    } catch (error) {
      showError("note-edit-error", error.message);
    } finally {
      setBusy(button, false);
    }
  });

for (const inputId of ["note-photo-add-camera", "note-photo-add-gallery"]) {
  document
    .getElementById(inputId)
    .addEventListener("change", async (event) => {
      const input = event.currentTarget;
      const file = input.files[0];
      if (!file || !current) {
        input.value = "";
        return;
      }

      try {
        await addNotePhoto(current.id, file);
        input.value = "";
        await loadDetail(current.id);
      } catch (error) {
        input.value = "";
        toast(error.message);
      }
    });
}
