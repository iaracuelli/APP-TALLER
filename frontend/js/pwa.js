// Registro del service worker para que la app sea instalable.

export function registerServiceWorker() {
  if (!("serviceWorker" in navigator)) {
    return;
  }
  if (window.isSecureContext === false) {
    return;
  }
  try {
    navigator.serviceWorker.register("/sw.js", { scope: "/" }).catch(() => {});
  } catch {
    // Si falla el registro, la app sigue funcionando en el navegador.
  }
}
