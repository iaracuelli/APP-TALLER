# Tareas 006 · PWA instalable

> Tres tareas (T0 a T2), en orden: manifest, íconos, enlace y rutas públicas → service worker y registro sin caché → verificación de instalabilidad local, docs y pendiente Android.
> Cada tarea empieza por sus tests (pytest, contrato de frontend, `node --check` o casos manuales) y termina con `pytest` en verde. **Ninguna tarea se da por hecha con `pytest` en rojo.**
> Al cerrar cada tarea se actualiza `MEMORY.md` (estado, decisiones nuevas con su porqué y errores a evitar), sin marcar como hechas las tareas siguientes.
> Todas las tareas parten de la spec 006 aprobada; el plan técnico está en `specs/006-pwa-instalable/plan.md`. Las casillas se marcan al cerrar cada tarea.
> RF-21 de la spec 005 se verifica en T0/T1/T2 de esta spec (RF-7, RF-9 y RNF-3), sin duplicar tareas en 005.

---

## T0 · Manifest, íconos, enlace en HTML y rutas públicas ✅

**Objetivo:** crear el manifest con los campos exactos de la spec, los dos íconos PNG simples de 192 y 512 píxeles, enlazar el manifest en la página principal (el `theme-color` ya existe) y comprobar que manifest, íconos y `/sw.js` quedan públicos sin sesión sin abrir API ni uploads.

**RF:** RF-1 (manifest), RF-2 (íconos declarados en manifest), RF-3 (enlace del manifest y color de tema en la página principal), RF-4 (íconos PNG 192/512, fondo `#9A3B5A`, «T» blanca, ≤20 KB y reemplazables), RF-5 (parte de contrato del manifest; la instalación se verifica en T2), RF-10 (públicos sin sesión), RF-14 (sin botón «Instalar» ni push en el contrato), RNF-5, RNF-6; avance de RF-21 de la spec 005 (rutas públicas sin datos).

**Archivos:** `frontend/manifest.webmanifest` (nuevo), `frontend/icons/icon-192.png` (nuevo), `frontend/icons/icon-512.png` (nuevo), `frontend/index.html` (`<link rel="manifest" href="/manifest.webmanifest">`; conservar `<meta name="theme-color" content="#9A3B5A">`), `backend/app.py` (si hace falta registrar el MIME `application/manifest+json` para `.webmanifest`), `backend/tests/test_pwa.py` (nuevo, parte de manifest/íconos/HTML/rutas), `backend/tests/test_auth_regression.py` (actualizar el test que hoy afirma que manifest/SW/íconos no existen para que refleje su existencia y la regla pública de 005), `MEMORY.md` (al cerrar).

**Tests primero** en `backend/tests/test_pwa.py` (rojo antes de crear los archivos):
- **Manifest:** JSON válido en `frontend/manifest.webmanifest`; `name` y `short_name` «Taller»; `lang` es `es` o empieza con `es-`; `id` «/» (si está), `start_url` «/», `scope` «/»; `display` «standalone»; `theme_color` «#9A3B5A»; `background_color` «#FBF7F2»; exactamente dos íconos con `sizes` «192x192» y «512x512», `type` «image/png», `purpose` «any», `src` que empieza con «/icons/» y archivos existentes; no se exige `maskable`.
- **Íconos:** existen `frontend/icons/icon-192.png` y `frontend/icons/icon-512.png`; se abren con Pillow; dimensiones exactas 192×192 y 512×512; formato PNG; cada archivo pesa ≤20 KB (20 480 bytes); color de fondo `#9A3B5A` en las esquinas; hay píxeles blancos de la «T» en la zona central.
- **HTML:** `index.html` tiene `<link rel="manifest" href="/manifest.webmanifest">` y `<meta name="theme-color" content="#9A3B5A">`; sin botón «Instalar», `beforeinstallprompt`, `Notification` ni `PushManager` en `index.html` ni en los archivos nuevos.
- **Rutas públicas (con contraseña configurada y sin sesión):** `GET /manifest.webmanifest` → 200 con `Content-Type` `application/manifest+json`; `GET /icons/icon-192.png` y `/icons/icon-512.png` → 200 `image/png`; `GET /` → 200; `GET /api/brands`, `/api/search`, `/api/notes`, `POST /api/auth/logout` y `GET /uploads/<foto existente>` → 401 `{"error": {"code": "UNAUTHORIZED", "message": "No autorizado"}}` sin cuerpo de archivo; con sesión los archivos nuevos también responden 200.
- **Regresión:** `test_auth_regression.py` actualizado para archivos existentes (públicos sin sesión, API/uploads 401), sin duplicar el contrato de T0/T1.
- `node --check` no aplica todavía a archivos nuevos; `pytest` completo en verde.

**Hecho cuando:**
- [x] `pytest` completo en verde con `test_pwa.py` (manifest, íconos, HTML y rutas públicas) y la regresión de 005 actualizada.
- [x] `manifest.webmanifest` tiene los campos exactos de RF-1 y RF-2, se sirve con MIME de manifest y está enlazado desde `index.html`.
- [x] `index.html` declara el color de tema `#9A3B5A` y el manifest; no hay botón «Instalar» ni push.
- [x] Existen los dos PNG de 192×192 y 512×512 con fondo `#9A3B5A`, «T» blanca, ≤20 KB cada uno y nombres/rutas reemplazables sin tocar el manifest.
- [x] Sin sesión son públicos el manifest, los dos íconos, `/` y los estáticos de 005; la API y uploads siguen en 401 «No autorizado»; no se abrieron comodines ni rutas de datos.
- [x] `MEMORY.md` actualizado con las decisiones de manifest, íconos, MIME y rutas públicas.

---

## T1 · Service worker mínimo, registro y contrato sin caché ✅

**Objetivo:** agregar el service worker en la raíz con instalación/activación mínimas y manejador de fetch explícito que no cachea ni responde por su cuenta, registrarlo desde la app con detección de soporte y fallo silencioso, servir `/sw.js` sin caché HTTP y comprobar que no interfiere con la autenticación ni abre rutas.

**RF:** RF-6 (registro con alcance `/`, activo y controlando tras carga/recarga si el plan lo usa, app sigue si no hay soporte o falla), RF-7 (fetch explícito sin Cache Storage/`caches`/caché, todo a la red sin alterar), RF-8 (install/activate mínimos, actualización sin tocar datos ni sesiones), RF-9 (no interfiere con auth ni rutas protegidas; la carga de `/sw.js` no renueva la sesión), RF-10 (público `/sw.js` sin sesión y API/uploads siguen 401), RF-14 (sin caché ni offline), RNF-3 (sin caché de API/fotos; Cache Storage vacío), RNF-4 (sin romper 001–005 ni dependencias/build); cierre de RF-21 de la spec 005.

**Archivos:** `frontend/sw.js` (nuevo, en la raíz), `frontend/js/pwa.js` (nuevo), `frontend/js/router.js` (importar y llamar al registro en `start()`, sin bloquear), `backend/app.py` (`Cache-Control: no-cache` para `/sw.js` si hace falta; sin tocar `before_request`), `backend/tests/test_pwa.py` (ampliar: contrato del SW, registro, cabeceras, renovación/401), `MEMORY.md` (al cerrar).

**Tests primero** en `backend/tests/test_pwa.py` (rojo antes de crear `sw.js` y `pwa.js`):
- **Service worker:** existe `frontend/sw.js`; contiene `install`, `activate` y un `addEventListener("fetch", …)`; usa `skipWaiting` y `clients.claim`; **no** contiene `caches`, `CacheStorage`, `cache.put`, `caches.open`, `caches.match`, `respondWith`, `importScripts`, `/api/` ni `/uploads/`; el manejador de fetch no responde por su cuenta ni guarda nada; sin IndexedDB/localStorage.
- **Registro:** `router.js` importa/llama a `pwa.js`; `pwa.js` detecta `"serviceWorker" in navigator`, llama a `navigator.serviceWorker.register("/sw.js"` con `scope: "/"`, atrapa el rechazo/excepción sin `console` ni mostrar errores y no usa `localStorage`/`sessionStorage`; no hay script extra en `index.html`.
- **Ruta y cabeceras:** sin sesión y con contraseña, `GET /sw.js` → 200 con `Content-Type` JavaScript y `Cache-Control` que incluye `no-cache`; con sesión → 200; `GET /manifest.webmanifest` e íconos siguen 200; `/api/brands`, `/api/notes`, `POST /api/auth/logout` y `/uploads/<foto>` → 401 `UNAUTHORIZED`.
- **RF-9 / renovación con reloj falso:** con sesión válida, pedir `/sw.js`, manifest, íconos y `/api/auth/status` no cambia `expires_at` ni reemite `Set-Cookie`; `GET /` con sesión sí renueva; `GET /api/brands` con sesión responde 200 y renueva; sin sesión `/api/brands` y `/uploads/<foto>` siguen 401; la carga de `/sw.js` con cookie vencida no crea ni revive sesión.
- **Contrato RF-14:** los archivos nuevos no agregan botón «Instalar», push, tienda ni precache offline.
- `node --check` sobre `frontend/sw.js`, `frontend/js/pwa.js` y `frontend/js/router.js`; `pytest` completo en verde.

**Hecho cuando:**
- [x] `pytest` completo en verde con el contrato del SW, registro, cabeceras y renovación; `node --check` sin errores.
- [x] `frontend/sw.js` existe en la raíz con install/activate mínimos y fetch explícito que no cachea, no usa `caches`/`CacheStorage`, no responde por su cuenta y no referencia API/uploads.
- [x] `/sw.js` se sirve público y con `Cache-Control: no-cache`; su carga no renueva la sesión; manifest e íconos siguen públicos; API/uploads siguen 401 sin sesión y renuevan igual con sesión.
- [x] `pwa.js` registra `/sw.js` con alcance `/` solo si hay soporte, sin bloquear la app y sin errores visibles si falla; la app funciona igual en navegadores sin soporte.
- [x] `MEMORY.md` actualizado con las decisiones del service worker, registro, cabeceras y errores a evitar.

---

## T2 · Verificación de instalabilidad local, documentación y pendiente Android ✅

**Objetivo:** verificar en localhost con Chrome DevTools (Application → Manifest y Service Workers; Lighthouse como complemento) que la app es instalable y sin caché, revisar casos límite y regresión a 390 px, alinear documentación y dejar documentada la prueba manual pendiente en Android contra la URL HTTPS desplegada, sin marcarla como hecha.

**RF:** RF-5 (verificación local de instalabilidad; Android queda pendiente), RF-6 (SW activo y controlando; simular sin soporte y registro fallido), RF-7 y RF-8 (Cache Storage vacío, actualización del SW sin tocar datos/sesiones), RF-9 (API/fotos/renovación igual que 005 con y sin sesión), RF-10 (públicos sin sesión y API/uploads 401), RF-11 (con contraseña muestra ingreso; sin contraseña abre en Inicio), RF-12 (instalable en localhost), RF-13 y RF-15 (pendientes de Android documentados), RF-14, RNF-1 (390 px y español), RNF-2, RNF-3, RNF-4 (regresión y sin dependencias/build), RNF-5 (reemplazo de íconos), RNF-6; criterios de finalización y trazabilidad de la spec 006.

**Archivos:** `specs/006-pwa-instalable/tasks.md` (marcar solo lo verificado al cerrar), `MEMORY.md` (estado final y próximo paso Android), `README.md` (confirmar la mención «006 PWA instalable» y, si aporta, los pasos manuales pendientes), `docs/design.md` solo si se detecta un desvío (no se esperan cambios). Sin cambios de producto salvo corregir un fallo encontrado en la verificación (con su test).

**Tests primero / verificación:**
- `pytest` completo en verde; `node --check` de los módulos tocados; revisar que no haya dependencias nuevas ni paso de build y que no cambiaron `requirements.txt`, `docs/constitution.md` ni las pantallas/textos.
- **Chrome DevTools MCP en localhost** (con contraseña y en modo sin contraseña):
  - Application → Manifest: «Taller»/«Taller», `standalone`, `start_url` y `scope` «/», idioma `es`, colores `#9A3B5A`/`#FBF7F2`, íconos 192 y 512 cargados con propósito `any`, **sin errores de instalabilidad**.
  - Application → Service Workers: `/sw.js` activo y controlando la página tras carga/recarga.
  - Application → Cache Storage: vacío; tras navegar por Inicio/Marcas/ficha y recargar no hay respuestas de `/api/*`, `/uploads/*` ni de la app en caché.
  - Con contraseña: `/` sin sesión muestra el ingreso y ningún dato; al ingresar funciona igual; «Cerrar sesión» sigue; renovación y 401 como en 005. Sin contraseña: abre directo en Inicio. Repetir sin sesión: manifest, íconos y `/sw.js` cargan, API/uploads 401.
  - Simular navegador sin soporte de service worker y registro fallido: la app y el ingreso funcionan sin errores visibles ni pantallas rotas.
  - Cambiar temporalmente `sw.js` (versión nueva trivial) y recargar: la versión nueva reemplaza a la anterior sin tocar datos ni sesiones; restaurar después.
  - Reemplazar temporalmente un ícono por otro PNG del mismo nombre y tamaño: sigue válido sin tocar el manifest; restaurar.
  - Revisión a 390 px sin desplazamiento horizontal y textos en español; sin botón «Instalar».
  - Lighthouse solo como complemento (no tiene categoría PWA); no es puerta de aceptación.
- **Android real (pendiente, documentar pasos sin marcar como hecho):** contra `https://iaracuelli.pythonanywhere.com`, después de subir o copiar los archivos nuevos (`manifest.webmanifest`, `icons/icon-192.png`, `icons/icon-512.png`, `sw.js`, `index.html`, `js/pwa.js`, `js/router.js`, `backend/app.py`) y recargar la app: instalar desde Chrome; ver ícono y nombre «Taller»; abrir en `standalone` en `/` sin barra del navegador; con contraseña aparece primero el ingreso de 005 (y sin contraseña abre directo en Inicio); Cache Storage vacío y sin datos/fotos en caché; además probar por HTTP común que Chrome no ofrece instalar y la app carga igual (RF-15). Dejar estos pasos anotados en la tarea/spec como pendientes.

**Hecho cuando:**
- [x] `pytest` completo en verde y `node --check` sin errores; sin dependencias nuevas ni paso de build; specs 001–005 sin regresiones y sin cambios de datos ni reglas.
- [x] En localhost, Chrome DevTools muestra el manifest válido sin errores de instalabilidad, el service worker activo y controlando la página, Cache Storage vacío y ninguna respuesta de API/fotos en caché; los casos límite de RF-6/RF-8/RF-11/RNF-5 revisados.
- [x] La regresión a 390 px y en español se revisó sin cambios de interfaz; no hay botón «Instalar» ni push ni offline.
- [x] La tabla de trazabilidad de la spec 006 queda cubierta por tests o por prueba manual, y en `specs/006-pwa-instalable/tasks.md` se marcan solo los criterios efectivamente verificados.
- [x] `README.md` menciona la spec 006 como «PWA instalable» (o se confirma que ya lo hace) y quedan documentados los pasos manuales pendientes de Android contra `https://iaracuelli.pythonanywhere.com`, sin marcarlos como hechos.
- [x] `MEMORY.md` actualizado con el estado final (006 implementada y verificada en local; Android pendiente).
