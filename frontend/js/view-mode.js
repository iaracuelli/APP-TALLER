// Vista de lista o miniaturas: una sola preferencia por celular, recordada entre sesiones.

import { el, icon } from "./ui.js";

const STORAGE_KEY = "taller.viewMode";
const listeners = new Set();

function normalize(mode) {
  return mode === "grid" ? "grid" : "list";
}

function readStored() {
  try {
    return normalize(localStorage.getItem(STORAGE_KEY));
  } catch {
    // Sin localStorage (modo privado o bloqueado) se usa la lista en memoria.
    return "list";
  }
}

let current = readStored();

export function getViewMode() {
  return current;
}

export function setViewMode(mode) {
  const next = normalize(mode);
  if (next === current) {
    return;
  }

  current = next;
  try {
    localStorage.setItem(STORAGE_KEY, next);
  } catch {
    // Si no se puede guardar, la preferencia vale para esta sesión y la app sigue.
  }
  for (const listener of [...listeners]) {
    listener(next);
  }
}

export function onViewModeChange(listener) {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

// Botón segmentado de dos opciones: «Lista» y «Miniaturas».
export function viewModeControl() {
  const buttons = [
    { mode: "list", label: "Lista", icon: "list" },
    { mode: "grid", label: "Miniaturas", icon: "grid" },
  ].map((option) => {
    const button = el(
      "button",
      {
        className: "view-mode-option",
        attrs: {
          type: "button",
          "aria-pressed": String(current === option.mode),
        },
        onClick: () => setViewMode(option.mode),
      },
      [icon(option.icon, 20), el("span", { text: option.label })],
    );
    button.dataset.viewMode = option.mode;
    return button;
  });

  const control = el(
    "div",
    {
      className: "view-mode",
      attrs: { role: "group", "aria-label": "Vista de las prendas" },
    },
    buttons,
  );

  control.sync = () => {
    for (const button of buttons) {
      button.setAttribute(
        "aria-pressed",
        String(button.dataset.viewMode === current),
      );
    }
  };

  return control;
}
