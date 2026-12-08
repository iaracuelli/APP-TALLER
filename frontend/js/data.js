// Datos de pantalla: arma el árbol de una marca y la lista de Inicio con la API existente.

import {
  listBrands,
  listBrandFolders,
  openFolder,
  openGarment,
} from "./api.js";

let brandsCache = null;
let homeCache = null;
const brandSnapshots = new Map();
const garmentCache = new Map();

function garmentPath(brand, folders, folderId) {
  const byId = new Map(folders.map((folder) => [folder.id, folder]));
  const labels = [];
  const seen = new Set();
  let node = byId.get(folderId);

  while (node && !seen.has(node.id)) {
    seen.add(node.id);
    labels.unshift(node.name);
    node = byId.get(node.parent_id);
  }

  labels.unshift(brand.name);
  return labels;
}

export function invalidateAll() {
  brandsCache = null;
  homeCache = null;
  brandSnapshots.clear();
  garmentCache.clear();
}

export async function loadBrands(force = false) {
  if (!brandsCache || force) {
    brandsCache = (await listBrands()).brands;
  }
  return brandsCache;
}

export async function loadBrandSnapshot(brandId, force = false) {
  if (!force && brandSnapshots.has(brandId)) {
    return brandSnapshots.get(brandId);
  }

  const root = await listBrandFolders(brandId);
  const folders = root.all_folders || [];
  const contents = await Promise.all(
    folders.map((folder) => openFolder(folder.id, { withPhotos: true })),
  );

  const byFolder = new Map();
  const totals = new Map();
  for (const content of contents) {
    byFolder.set(content.folder.id, content);
    totals.set(
      content.folder.id,
      content.pagination?.total ?? content.garments.length,
    );
  }

  const childrenByParent = new Map();
  for (const folder of folders) {
    const key = folder.parent_id ?? "root";
    if (!childrenByParent.has(key)) {
      childrenByParent.set(key, []);
    }
    childrenByParent.get(key).push(folder.id);
  }

  const snapshot = {
    brand: root.brand,
    folders,
    byFolder,
    childrenByParent,
    counts: new Map(),
    totals,
  };

  brandSnapshots.set(brandId, snapshot);
  return snapshot;
}

export function folderById(snapshot, folderId) {
  return snapshot.folders.find((folder) => folder.id === folderId) || null;
}

export function rootFolders(snapshot) {
  return snapshot.folders.filter((folder) => folder.parent_id === null);
}

export function subfoldersOf(snapshot, folderId) {
  const ids = snapshot.childrenByParent.get(folderId ?? "root") || [];
  return ids
    .map((id) => folderById(snapshot, id))
    .filter(Boolean)
    .sort((a, b) => a.name.localeCompare(b.name, "es"));
}

export function directGarments(snapshot, folderId) {
  return snapshot.byFolder.get(folderId)?.garments || [];
}

export function garmentCountInFolder(snapshot, folderId, seen = new Set()) {
  if (snapshot.counts.has(folderId)) {
    return snapshot.counts.get(folderId);
  }
  if (seen.has(folderId)) {
    return 0;
  }
  seen.add(folderId);

  let total = snapshot.totals.get(folderId);
  if (total === undefined) {
    total = directGarments(snapshot, folderId).length;
  }
  for (const child of subfoldersOf(snapshot, folderId)) {
    total += garmentCountInFolder(snapshot, child.id, seen);
  }

  snapshot.counts.set(folderId, total);
  return total;
}

export function pathForFolder(snapshot, folderId) {
  return garmentPath(snapshot.brand, snapshot.folders, folderId);
}

export function isDescendant(snapshot, candidateId, ancestorId) {
  const byId = new Map(snapshot.folders.map((folder) => [folder.id, folder]));
  const seen = new Set();
  let node = byId.get(candidateId);

  while (node && !seen.has(node.id)) {
    if (node.id === ancestorId) {
      return true;
    }
    seen.add(node.id);
    node = byId.get(node.parent_id);
  }

  return false;
}

export function folderOptions(snapshot, excludeId = null) {
  const options = [{ id: null, label: snapshot.brand.name }];
  const available = snapshot.folders
    .filter((folder) => folder.id !== excludeId)
    .filter(
      (folder) => excludeId === null || !isDescendant(snapshot, folder.id, excludeId),
    )
    .map((folder) => ({
      id: folder.id,
      label: pathForFolder(snapshot, folder.id).join(" > "),
    }))
    .sort((a, b) => a.label.localeCompare(b.label, "es"));

  return options.concat(available);
}

export async function loadGarment(garmentId, force = false) {
  if (!force && garmentCache.has(garmentId)) {
    return garmentCache.get(garmentId);
  }

  const promise = openGarment(garmentId)
    .then((data) => {
      garmentCache.set(garmentId, data);
      return data;
    })
    .catch((error) => {
      garmentCache.delete(garmentId);
      throw error;
    });

  garmentCache.set(garmentId, promise);
  return promise;
}

async function allGarmentsInFolder(snapshot, folder) {
  const first = snapshot.byFolder.get(folder.id);
  const garments = [...(first?.garments || [])];
  let pagination = first?.pagination;

  while (pagination?.has_more) {
    const next = await openFolder(folder.id, { page: pagination.next_page });
    garments.push(...next.garments);
    pagination = next.pagination;
  }

  return garments;
}

export async function loadHome(force = false) {
  if (!force && homeCache) {
    return homeCache;
  }

  const brands = await loadBrands(force);
  const references = [];

  for (const brand of brands) {
    const snapshot = await loadBrandSnapshot(brand.id, force);
    for (const folder of snapshot.folders) {
      for (const garment of await allGarmentsInFolder(snapshot, folder)) {
        references.push({ ...garment, folderId: folder.id, snapshot });
      }
    }
  }

  const garments = [];
  for (const reference of references) {
    try {
      garments.push(await loadGarment(reference.id, force));
    } catch {
      garments.push({
        garment: reference,
        path: pathForFolder(reference.snapshot, reference.folderId),
      });
    }
  }

  garments.sort((a, b) =>
    a.garment.name.localeCompare(b.garment.name, "es"),
  );

  homeCache = { brands, garments };
  return homeCache;
}
