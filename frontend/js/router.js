// Router por hash: Inicio, Marcas, marca, carpeta y ficha de prenda.

import { showArchivedView } from "./views/archived.js";
import { showBrandsView } from "./views/brands.js";
import { showBrandView, showFolderView } from "./views/folders.js";
import { showGarmentView } from "./views/garment.js";
import { showHomeView } from "./views/home.js";
import { errorView, newRouteToken, renderView, setShell } from "./ui.js";

const GARMENT_ROUTE = /^#\/prendas\/(\d+)\/?$/;
const FOLDER_ROUTE = /^#\/marcas\/(\d+)\/carpeta\/(\d+)\/?$/;
const BRAND_ROUTE = /^#\/marcas\/(\d+)\/?$/;

if (!window.location.hash) {
  window.history.replaceState(null, "", "#/");
}

async function handleRoute() {
  const token = newRouteToken();
  const hash = window.location.hash || "#/";
  let match = hash.match(GARMENT_ROUTE);

  if (match) {
    await showGarmentView(token, match[1]);
    return;
  }

  match = hash.match(FOLDER_ROUTE);

  if (match) {
    await showFolderView(token, match[1], match[2]);
    return;
  }

  match = hash.match(BRAND_ROUTE);

  if (match) {
    await showBrandView(token, match[1]);
    return;
  }

  if (/^#\/marcas\/?$/.test(hash)) {
    await showBrandsView(token);
    return;
  }

  if (/^#\/archivadas\/?$/.test(hash)) {
    await showArchivedView(token);
    return;
  }

  if (hash !== "#/" && hash !== "#") {
    window.location.hash = "#/";
    return;
  }

  try {
    await showHomeView(token);
  } catch (error) {
    setShell({ title: "Inicio", active: "home" });
    renderView(errorView(error.message));
  }
}

window.addEventListener("hashchange", handleRoute);
handleRoute();
