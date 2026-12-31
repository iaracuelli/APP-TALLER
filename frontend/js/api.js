// Cliente de la API: devuelve JSON y convierte los errores en textos en español.

let unauthorizedHandler = null;

// Aviso global cuando la API responde 401 UNAUTHORIZED (sesión vencida o ausente).
export function onUnauthorized(handler) {
  unauthorizedHandler = handler;
}

async function request(path, { method = "GET", body } = {}) {
  const options = { method, headers: { Accept: "application/json" } };
  if (body !== undefined) {
    options.headers["Content-Type"] = "application/json";
    options.body = JSON.stringify(body);
  }

  return readResponse(await fetch(path, options));
}

async function readResponse(response) {
  const data = await response.json().catch(() => null);

  if (!response.ok) {
    const error = new Error(
      data?.error?.message ?? "No se pudo completar la operación.",
    );
    error.code = data?.error?.code;
    error.counts = data?.counts;
    error.seconds = data?.seconds;
    error.status = response.status;
    if (
      response.status === 401 &&
      error.code === "UNAUTHORIZED" &&
      unauthorizedHandler
    ) {
      unauthorizedHandler();
    }
    throw error;
  }

  return data;
}

async function sendPhoto(path, method, file) {
  const body = new FormData();
  body.append("file", file);
  return readResponse(
    await fetch(path, {
      method,
      headers: { Accept: "application/json" },
      body,
    }),
  );
}

export function authStatus() {
  return request("/api/auth/status");
}

export function login(password) {
  return request("/api/auth/login", { method: "POST", body: { password } });
}

export function logout() {
  return request("/api/auth/logout", { method: "POST" });
}

export function listBrands() {
  return request("/api/brands");
}

export function createBrand(name, type) {
  return request("/api/brands", { method: "POST", body: { name, type } });
}

export function renameBrand(id, name) {
  return request(`/api/brands/${id}`, { method: "PATCH", body: { name } });
}

export function previewBrandDeletion(id) {
  return request(`/api/brands/${id}/deletion-preview`);
}

export function deleteBrand(id, { confirm = false } = {}) {
  const query = confirm ? "?confirm=true" : "";
  return request(`/api/brands/${id}${query}`, { method: "DELETE" });
}

export function listBrandFolders(brandId) {
  return request(`/api/brands/${brandId}/folders`);
}

export function openFolder(id, { page = null, withPhotos = false } = {}) {
  const params = new URLSearchParams();
  if (page != null) {
    params.set("page", String(page));
  }
  if (withPhotos) {
    params.set("with_photos", "1");
  }
  const query = params.toString();
  return request(`/api/folders/${id}${query ? `?${query}` : ""}`);
}

export function createFolder({ name, brandId, parentId }) {
  const body = { name };
  if (parentId != null) {
    body.parent_id = parentId;
  } else {
    body.brand_id = brandId;
  }
  return request("/api/folders", { method: "POST", body });
}

export function updateFolder(id, { name, parentId } = {}) {
  const body = {};
  if (name !== undefined) {
    body.name = name;
  }
  if (parentId !== undefined) {
    body.parent_id = parentId;
  }
  return request(`/api/folders/${id}`, { method: "PATCH", body });
}

export function previewFolderDeletion(id) {
  return request(`/api/folders/${id}/deletion-preview`);
}

export function deleteFolder(id, { confirm = false } = {}) {
  const query = confirm ? "?confirm=true" : "";
  return request(`/api/folders/${id}${query}`, { method: "DELETE" });
}

export function createGarment({
  name,
  folderId,
  description = "",
  fabric = "",
  talles = [],
  sizeMode = "numeric",
}) {
  return request("/api/garments", {
    method: "POST",
    body: {
      name,
      folder_id: folderId,
      description,
      fabric,
      talles,
      size_mode: sizeMode,
    },
  });
}

export function openGarment(id) {
  return request(`/api/garments/${id}`);
}

export function updateStock(garmentId, { variantId = null, talle, cantidad }) {
  return request(`/api/garments/${garmentId}/stock`, {
    method: "PUT",
    body: { variant_id: variantId, talle, cantidad },
  });
}

export function updateGarment(
  id,
  { name, description, fabric, talles, folderId, sizeMode, confirm = false } = {},
) {
  const body = {};
  if (name !== undefined) {
    body.name = name;
  }
  if (description !== undefined) {
    body.description = description;
  }
  if (fabric !== undefined) {
    body.fabric = fabric;
  }
  if (talles !== undefined) {
    body.talles = talles;
  }
  if (folderId !== undefined) {
    body.folder_id = folderId;
  }
  if (sizeMode !== undefined) {
    body.size_mode = sizeMode;
  }
  const query = confirm ? "?confirm=true" : "";
  return request(`/api/garments/${id}${query}`, { method: "PATCH", body });
}

export function previewGarmentDeletion(id) {
  return request(`/api/garments/${id}/deletion-preview`);
}

export function previewVariantDeletion(id) {
  return request(`/api/variants/${id}/deletion-preview`);
}

export function deleteGarment(id, { confirm = false } = {}) {
  const query = confirm ? "?confirm=true" : "";
  return request(`/api/garments/${id}${query}`, { method: "DELETE" });
}

export async function createVariant(garmentId, { name, file } = {}) {
  if (file) {
    const body = new FormData();
    body.append("name", name);
    body.append("file", file);
    return readResponse(
      await fetch(`/api/garments/${garmentId}/variants`, {
        method: "POST",
        headers: { Accept: "application/json" },
        body,
      }),
    );
  }
  return request(`/api/garments/${garmentId}/variants`, {
    method: "POST",
    body: { name },
  });
}

export async function updateVariant(id, { name, file } = {}) {
  if (file) {
    const body = new FormData();
    if (name !== undefined) {
      body.append("name", name);
    }
    body.append("file", file);
    return readResponse(
      await fetch(`/api/variants/${id}`, {
        method: "PATCH",
        headers: { Accept: "application/json" },
        body,
      }),
    );
  }
  const body = {};
  if (name !== undefined) {
    body.name = name;
  }
  return request(`/api/variants/${id}`, { method: "PATCH", body });
}

export function deleteVariant(id, { confirm = false } = {}) {
  const query = confirm ? "?confirm=true" : "";
  return request(`/api/variants/${id}${query}`, { method: "DELETE" });
}

export async function createSet({
  name,
  folderId,
  description = "",
  pieceIds = [],
  files = [],
}) {
  const body = new FormData();
  body.append("name", name);
  body.append("folder_id", String(folderId));
  body.append("description", description);
  for (const pieceId of pieceIds) {
    body.append("piece_ids", String(pieceId));
  }
  for (const file of files) {
    body.append("file", file);
  }
  return readResponse(
    await fetch("/api/sets", {
      method: "POST",
      headers: { Accept: "application/json" },
      body,
    }),
  );
}

export function addSetPiece(setId, garmentId) {
  return request(`/api/sets/${setId}/pieces`, {
    method: "POST",
    body: { garment_id: garmentId },
  });
}

export function removeSetPiece(setId, garmentId) {
  return request(`/api/sets/${setId}/pieces/${garmentId}`, {
    method: "DELETE",
  });
}

export function listGarmentSets(garmentId) {
  return request(`/api/garments/${garmentId}/sets`);
}

export function listArchived() {
  return request("/api/archived");
}

// Búsqueda global de Inicio: los seis filtros viajan como parámetros repetidos.
export function searchGarments({
  q = "",
  brands = [],
  brandTypes = [],
  folders = [],
  variants = [],
  sizes = [],
  states = [],
} = {}) {
  const params = new URLSearchParams();
  const text = String(q ?? "").trim();
  if (text) {
    params.set("q", text);
  }
  for (const id of brands) {
    params.append("brand", String(id));
  }
  for (const type of brandTypes) {
    params.append("brand_type", String(type));
  }
  for (const id of folders) {
    params.append("folder", String(id));
  }
  for (const key of variants) {
    params.append("variant", String(key));
  }
  for (const size of sizes) {
    params.append("size", String(size));
  }
  for (const state of states) {
    params.append("state", String(state));
  }

  const query = params.toString();
  return request(`/api/search${query ? `?${query}` : ""}`);
}

export function archiveGarment(id) {
  return request(`/api/garments/${id}/archive`, { method: "POST" });
}

export function unarchiveGarment(id) {
  return request(`/api/garments/${id}/unarchive`, { method: "POST" });
}

export function uploadGarmentPhoto(garmentId, file) {
  return sendPhoto(`/api/garments/${garmentId}/photos`, "POST", file);
}

export function deletePhoto(id, { confirm = false } = {}) {
  const query = confirm ? "?confirm=true" : "";
  return request(`/api/photos/${id}${query}`, { method: "DELETE" });
}

// Insumos: lista única del taller (sin marca, carpeta ni prenda).
export function listSupplies() {
  return request("/api/supplies");
}

export function createSupply({ name, quantity }) {
  return request("/api/supplies", { method: "POST", body: { name, quantity } });
}

export function updateSupply(id, { name, quantity } = {}) {
  const body = {};
  if (name !== undefined) {
    body.name = name;
  }
  if (quantity !== undefined) {
    body.quantity = quantity;
  }
  return request(`/api/supplies/${id}`, { method: "PATCH", body });
}

export function setSupplyBought(id, bought) {
  return request(`/api/supplies/${id}`, { method: "PATCH", body: { bought } });
}

export function deleteSupply(id, { confirm = false } = {}) {
  const query = confirm ? "?confirm=true" : "";
  return request(`/api/supplies/${id}${query}`, { method: "DELETE" });
}

export function previewSuppliesClear() {
  return request("/api/supplies/clear-preview");
}

export function clearBoughtSupplies() {
  return request("/api/supplies/bought?confirm=true", { method: "DELETE" });
}

// Notas y sus fotos: el alta siempre viaja como multipart.
export function listNotes() {
  return request("/api/notes");
}

export function openNote(id) {
  return request(`/api/notes/${id}`);
}

export function updateNote(id, { title, text } = {}) {
  const body = {};
  if (title !== undefined) {
    body.title = title;
  }
  if (text !== undefined) {
    body.text = text;
  }
  return request(`/api/notes/${id}`, { method: "PATCH", body });
}

export async function createNote({ title, text = "", files = [] }) {
  const body = new FormData();
  body.append("title", title);
  body.append("text", text);
  for (const file of files) {
    body.append("file", file);
  }
  return readResponse(
    await fetch("/api/notes", {
      method: "POST",
      headers: { Accept: "application/json" },
      body,
    }),
  );
}

export function previewNoteDeletion(id) {
  return request(`/api/notes/${id}/deletion-preview`);
}

export function deleteNote(id, { confirm = false } = {}) {
  const query = confirm ? "?confirm=true" : "";
  return request(`/api/notes/${id}${query}`, { method: "DELETE" });
}

export function addNotePhoto(noteId, file) {
  return sendPhoto(`/api/notes/${noteId}/photos`, "POST", file);
}

export function deleteNotePhoto(noteId, photoId, { confirm = false } = {}) {
  const query = confirm ? "?confirm=true" : "";
  return request(`/api/notes/${noteId}/photos/${photoId}${query}`, {
    method: "DELETE",
  });
}
