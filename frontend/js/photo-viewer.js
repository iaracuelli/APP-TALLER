// Visor de fotos: pantalla completa, anterior/siguiente y zoom con dos dedos.

const MIN_SCALE = 1;
const MAX_SCALE = 4;

let photos = [];
let index = 0;
let scale = 1;
let translateX = 0;
let translateY = 0;
const pointers = new Map();
let pinch = null;

function byId(id) {
  return document.getElementById(id);
}

function applyTransform() {
  byId("viewer-image").style.transform =
    `translate(${translateX}px, ${translateY}px) scale(${scale})`;
}

function resetZoom() {
  scale = 1;
  translateX = 0;
  translateY = 0;
  pointers.clear();
  pinch = null;
  byId("viewer-image").style.transform = "none";
}

function render() {
  const photo = photos[index];
  const image = byId("viewer-image");
  const multiple = photos.length > 1;

  image.src = photo.url;
  image.alt = photo.alt || `Foto ${index + 1} de ${photos.length}`;
  byId("viewer-prev").hidden = !multiple;
  byId("viewer-next").hidden = !multiple;
  resetZoom();
}

function navigate(step) {
  if (photos.length < 2) {
    return;
  }
  index = (index + step + photos.length) % photos.length;
  render();
}

function startPinch() {
  const [first, second] = [...pointers.values()];
  pinch = {
    distance: Math.hypot(second.x - first.x, second.y - first.y),
    midpoint: {
      x: (first.x + second.x) / 2,
      y: (first.y + second.y) / 2,
    },
    startScale: scale,
    startX: translateX,
    startY: translateY,
  };
}

function clampTranslate() {
  const image = byId("viewer-image");
  const maxX = (image.clientWidth * (scale - 1)) / 2;
  const maxY = (image.clientHeight * (scale - 1)) / 2;
  translateX = Math.min(maxX, Math.max(-maxX, translateX));
  translateY = Math.min(maxY, Math.max(-maxY, translateY));
}

function onPointerDown(event) {
  pointers.set(event.pointerId, { x: event.clientX, y: event.clientY });
  event.currentTarget.setPointerCapture?.(event.pointerId);
  if (pointers.size === 2) {
    startPinch();
  }
}

function onPointerMove(event) {
  if (!pointers.has(event.pointerId) || !pinch || pointers.size < 2) {
    return;
  }
  pointers.set(event.pointerId, { x: event.clientX, y: event.clientY });

  const [first, second] = [...pointers.values()];
  const distance = Math.hypot(second.x - first.x, second.y - first.y);
  const midpoint = {
    x: (first.x + second.x) / 2,
    y: (first.y + second.y) / 2,
  };

  if (pinch.distance > 0) {
    scale = Math.min(
      MAX_SCALE,
      Math.max(MIN_SCALE, (pinch.startScale * distance) / pinch.distance),
    );
  }
  translateX = pinch.startX + (midpoint.x - pinch.midpoint.x);
  translateY = pinch.startY + (midpoint.y - pinch.midpoint.y);

  if (scale === MIN_SCALE) {
    translateX = 0;
    translateY = 0;
  } else {
    clampTranslate();
  }
  applyTransform();
}

function onPointerEnd(event) {
  pointers.delete(event.pointerId);
  if (pointers.size < 2) {
    pinch = null;
  }
}

export function openPhotoViewer(list, startIndex = 0) {
  if (!list || list.length === 0) {
    return;
  }
  photos = [...list];
  index = Math.min(Math.max(startIndex, 0), photos.length - 1);

  const dialog = byId("photo-viewer");
  render();
  if (!dialog.open) {
    dialog.showModal();
  }
}

function init() {
  const image = byId("viewer-image");
  const dialog = byId("photo-viewer");

  byId("viewer-close").addEventListener("click", () => dialog.close());
  byId("viewer-prev").addEventListener("click", () => navigate(-1));
  byId("viewer-next").addEventListener("click", () => navigate(1));
  dialog.addEventListener("close", resetZoom);

  image.addEventListener("pointerdown", onPointerDown);
  image.addEventListener("pointermove", onPointerMove);
  image.addEventListener("pointerup", onPointerEnd);
  image.addEventListener("pointercancel", onPointerEnd);
}

init();
