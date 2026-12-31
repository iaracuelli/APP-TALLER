// Service worker mínimo: instala, activa y deja pasar todo a la red sin caché.

self.addEventListener("install", () => {
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  event.waitUntil(self.clients.claim());
});

self.addEventListener("fetch", () => {
  // Sin responder por su cuenta: la petición sigue su curso normal a la red.
});
