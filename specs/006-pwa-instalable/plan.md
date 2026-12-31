# Plan 006 · PWA instalable

> Estado: aprobado, implementado y verificado en local (Android pendiente).
> Sigue la arquitectura de las specs 001 a 005: Flask + SQLite + frontend sin frameworks ni build. No se agregan tablas, campos, rutas de datos ni dependencias nuevas (Pillow ya está en `requirements.txt`).
> Esta spec **envuelve** a las specs 001 a 005: no cambia sus datos, reglas de negocio, pantallas, textos, colores ni la autenticación. Cierra la verificación de RF-21 de la spec 005 (service worker sin caché) y confirma las rutas públicas de RF-20 de la spec 005.

## Arquitectura

La app ya se sirve con Flask estático desde `frontend/` (`static_url_path=""`) y con la protección de `before_request` de la spec 005. La PWA se agrega con **cuatro archivos públicos nuevos** en `frontend/` y el registro desde el frontend existente; no hay backend de PWA ni configuración nueva.

```text
navegador → GET /manifest.webmanifest  → static (público, application/manifest+json)
          → GET /icons/icon-192.png    → static (público, image/png)
          → GET /icons/icon-512.png    → static (público, image/png)
          → GET /sw.js                 → static (público, JavaScript, Cache-Control: no-cache)
          → GET /                      → index.html (público; con sesión válida renueva como en 005)
          → /js/router.js → /js/pwa.js → navigator.serviceWorker.register("/sw.js", {scope: "/"})
          → fetch del SW: manejador explícito vacío, sin respondWith → todo pasa a la red tal cual
```

```text
frontend/
  manifest.webmanifest          # NUEVO: nombre «Taller», íconos, colores, standalone, inicio/alcance «/»
  icons/icon-192.png            # NUEVO: PNG 192×192, fondo #9A3B5A, «T» blanca, ≤20 KB
  icons/icon-512.png            # NUEVO: PNG 512×512, fondo #9A3B5A, «T» blanca, ≤20 KB
  sw.js                         # NUEVO: service worker mínimo, sin caché
  index.html                    # link rel="manifest" (theme-color #9A3B5A ya existe en línea 6)
  js/pwa.js                     # NUEVO: registro del SW con detección de soporte y fallo silencioso
  js/router.js                  # llama al registro de pwa.js al arrancar, sin bloquear la app
backend/
  app.py                        # MIME de .webmanifest y Cache-Control: no-cache para /sw.js (si hace falta)
  tests/test_pwa.py             # NUEVO: manifest, íconos, HTML, SW, registro y rutas públicas
  tests/test_auth_regression.py # adaptar el test que hoy afirma que manifest/SW/íconos no existen
README.md                       # confirmar la mención «006 PWA instalable» y pasos manuales si aportan
MEMORY.md                       # actualizar al cerrar cada tarea
```

**Qué no cambia:** marcas, carpetas, prendas, conjuntos, stock, búsqueda, insumos, notas, ingreso, sesión, cookie, renovación, `docs/design.md`, `docs/constitution.md`, ni las pantallas. No hay botón «Instalar», push, tienda, modo offline ni caché.

## Manifest (`frontend/manifest.webmanifest`)

JSON UTF-8 estático servido en `/manifest.webmanifest`, con los campos exactos:

```json
{
  "id": "/",
  "name": "Taller",
  "short_name": "Taller",
  "lang": "es",
  "start_url": "/",
  "scope": "/",
  "display": "standalone",
  "theme_color": "#9A3B5A",
  "background_color": "#FBF7F2",
  "icons": [
    { "src": "/icons/icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any" },
    { "src": "/icons/icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any" }
  ]
}
```

- `lang` es `es` (cumple «`es` o prefijo `es-*`»); `id`, inicio y alcance en `/`; sin `maskable`.
- **MIME:** el test exige `Content-Type` de manifiesto (`application/manifest+json`). En Windows el registro de MIME puede desconocer `.webmanifest`, así que el plan prevé registrarlo de forma determinista con `mimetypes.add_type("application/manifest+json", ".webmanifest")` antes de servir (en `backend/app.py`), sin crear una ruta nueva que quede fuera de la regla pública de archivos reales de `frontend/`.
- `index.html` agrega `<link rel="manifest" href="/manifest.webmanifest">` en `<head>`. El `<meta name="theme-color" content="#9A3B5A">` ya existe y se conserva; el test de contrato verifica ambos.

## Íconos (`frontend/icons/`)

- Se generan **una vez** con Pillow (ya en `requirements.txt`; no se agrega dependencia) mediante un comando/script descartable que no se ejecuta en la app ni en los tests. El resultado se versiona como PNG estático.
- Imagen simple: fondo sólido `#9A3B5A` (RGB 154, 59, 90) y una «T» blanca centrada dibujada con rectángulos (barra horizontal + trazo vertical, proporciones ~60 % del lienzo), sin depender de fuentes del sistema. Se guarda como PNG RGB optimizado.
- Nombres y rutas estables: `frontend/icons/icon-192.png` (192×192) y `frontend/icons/icon-512.png` (512×512), cada uno de hasta 20 KB. Reemplazarlos por otras imágenes del mismo nombre y tamaño no requiere tocar el manifest (RF-2, RF-4, RNF-5).
- No se agregan íconos `maskable` ni variantes adicionales.

## Service worker (`frontend/sw.js`)

Archivo en la **raíz** de `frontend/`, servido como `/sw.js`, con alcance por defecto en `/` (coincide con `scope` del manifest). Contrato mínimo:

- `install`: `self.skipWaiting()` (sin `caches`, sin precache).
- `activate`: `self.clients.claim()` (control inmediato; sin borrar cachés porque no hay).
- `fetch`: manejador explícito que **no llama a `respondWith`** y no hace nada: toda petición sigue su curso normal a la red, con sus cookies, cabeceras y respuestas intactas (la renovación de sesión de la spec 005 no se toca y solo la carga de `/sw.js`, por ser estático público, no renueva).
- Prohibido en el archivo: `caches`, `CacheStorage`, `cache.put`, `caches.open`, `caches.match`, `respondWith`, `importScripts`, cualquier URL `/api/` o `/uploads/`, y cualquier almacenamiento (IndexedDB, localStorage, etc.). Sin caché de estáticos, API, fotos ni pantallas.
- `Cache-Control: no-cache` para `/sw.js` en `after_request` (junto al `no-store` de `/api/*` y `/uploads/*` de 005) para que el navegador revalide el archivo y las actualizaciones del service worker lleguen sin quedar atrapadas por el caché HTTP.
- Una versión nueva reemplaza a la anterior al recargar (`skipWaiting` + `clients.claim`) y, al no guardar estado, no toca datos, sesiones ni pantallas.

### Registro (`frontend/js/pwa.js` + `router.js`)

- `pwa.js` exporta `registerServiceWorker()`: verifica `"serviceWorker" in navigator` y que la ventana esté en contexto seguro (`window.isSecureContext`, si existe); si no hay soporte, no hace nada. Llama a `navigator.serviceWorker.register("/sw.js", { scope: "/" })` y captura cualquier rechazo o excepción sin mostrarla ni escribir en `console`, sin `localStorage` ni `sessionStorage`.
- `router.js` importa y llama a `registerServiceWorker()` en `start()`, sin `await` que bloquee el estado de sesión ni el dibujo de rutas, y sin depender de si hay contraseña. Un fallo de registro deja la app funcionando igual que sin SW (RF-6).
- El registro se hace desde el módulo ya cargado por `index.html` (`/js/router.js`); no se agrega un `<script>` extra ni un archivo `index.js`.

## Rutas públicas y protección (RF-10, RF-9; RNF-6)

La regla de la spec 005 (`_is_public_static()` en `before_request`) ya deja públicos `GET`/`HEAD` de **cualquier archivo real dentro de `frontend/`** sin renovar sesión, y deja todo lo demás en 401. No hace falta agregar rutas ni comodines nuevos en `app.py`:

- Al existir los archivos, quedan públicos exactamente `/manifest.webmanifest`, `/icons/icon-192.png`, `/icons/icon-512.png` y `/sw.js` (además de `/`, CSS, JS, fuentes y las rutas de acceso de 005).
- La API (incluidos `/api/auth/logout` y todas las rutas de datos), `/uploads/*` y cualquier ruta desconocida siguen en `401 {"error": {"code": "UNAUTHORIZED", "message": "No autorizado"}}` sin sesión.
- La carga de `/sw.js`, manifest e íconos **no renueva** la sesión (son estáticos públicos); `GET /` con sesión válida sí renueva como en 005; las peticiones a API/uploads hechas desde el SW pasan por el mismo `before_request` con cookies y respuestas intactas.
- `app.py` solo cambia para el MIME del manifest y el `Cache-Control: no-cache` de `/sw.js`; el orden de `before_request`, la renovación y la cookie no se tocan.
- El test de `test_auth_regression.py` que hoy comprueba que manifest/SW/íconos **no existen** y que la regla queda preparada se actualiza: ahora existen, son públicos sin sesión y la API/uploads siguen cerrados; no se duplica la verificación de la spec 006.

## Tests (`backend/tests/test_pwa.py`)

Contrato sin navegador, en el estilo de `test_frontend_auth.py`, primero en rojo:

- **Manifest:** JSON válido; `name` y `short_name` «Taller»; `lang` `es` o `es-*`; `id`, `start_url`, `scope` en `/`; `display` `standalone`; `theme_color` `#9A3B5A`; `background_color` `#FBF7F2`; exactamente dos íconos con `sizes` 192x192 y 512x512, `type` `image/png`, `purpose` `any`, `src` propios de la app (`/icons/...`) y archivos existentes; no se exige `maskable`.
- **Íconos:** existen los dos PNG; se abren con Pillow; dimensiones exactas 192×192 y 512×512; formato PNG; peso ≤20 KB; el color de fondo en las esquinas es `#9A3B5A` y hay píxeles blancos de la «T» en el centro.
- **HTML y registro:** `index.html` tiene `<link rel="manifest" href="/manifest.webmanifest">` y `<meta name="theme-color" content="#9A3B5A">`; `router.js` importa/llama a `pwa.js`; `pwa.js` detecta `"serviceWorker" in navigator`, registra `/sw.js` con `scope: "/"` y atrapa el fallo sin `console`; sin `localStorage`/`sessionStorage`. Contrato RF-14: no hay botón «Instalar», `beforeinstallprompt`, push (`Notification`, `PushManager`) ni manifest/función offline en los archivos nuevos.
- **Service worker:** existe `frontend/sw.js`; tiene `install`, `activate` y `fetch` explícitos; `skipWaiting` y `clients.claim`; **no** contiene `caches`, `CacheStorage`, `cache.put`, `caches.open`, `caches.match`, `respondWith`, `importScripts`, `/api/` ni `/uploads/`; el manejador de `fetch` no responde por su cuenta.
- **Rutas públicas:** con contraseña configurada y sin sesión, `GET` de manifest (200, `application/manifest+json`), íconos (200, `image/png`), `/sw.js` (200, JavaScript, `Cache-Control` con `no-cache`) y `/`; `GET /api/brands`, `/api/notes`, `/api/search`, `POST /api/auth/logout` y `/uploads/<foto>` → 401 `UNAUTHORIZED` sin cuerpo de archivo; con sesión los cuatro archivos también responden 200.
- **RF-9 / renovación:** con reloj falso y sesión válida, pedir `/sw.js`, manifest e íconos no cambia `expires_at` ni reemite cookie; `GET /` con sesión sí renueva; `/api/brands` con sesión sigue respondiendo 200 y renueva como en 005; sin sesión la API sigue 401.
- **Regresión:** `test_auth_regression.py` actualizado; `pytest` completo en verde; `node --check` de `pwa.js` y `router.js`. Sin dependencias nuevas ni build.

## Verificación manual local y pendiente Android

- **Local (Chrome DevTools MCP, localhost):** levantar Flask; con contraseña y en modo sin contraseña:
  - Application → Manifest: nombre «Taller», short_name, `standalone`, `/`, colores, dos íconos cargados sin errores, sin errores de instalabilidad (Chrome no debe reportar falta de ícono, manifest inválido ni service worker ausente).
  - Application → Service Workers: `/sw.js` activo y controlando la página tras carga/recarga (status activated and is running; clients controlled).
  - Application → Cache Storage: vacío; no hay respuestas de `/api/*`, `/uploads/*` ni de la app en caché. Recargar y navegar por Inicio/Marcas/ficha y repetir la comprobación.
  - Simular navegador sin soporte (eliminar/renombrar `navigator.serviceWorker` antes de cargar) y registro fallido (por ejemplo, bloquear la petición de `/sw.js` o rechazar `register`): la app y el ingreso siguen funcionando sin errores visibles.
  - Con contraseña: al abrir `/` sin sesión se ve el ingreso y ningún dato; al ingresar funciona igual; «Cerrar sesión» sigue. Sin contraseña: abre directo en Inicio.
  - Reemplazar temporalmente un ícono por otro PNG del mismo nombre y tamaño y comprobar que sigue siendo válido sin tocar el manifest (restaurar después).
  - Revisión a 390 px sin desplazamiento lateral; sin botón «Instalar».
  - Lighthouse solo como complemento (no tiene categoría PWA actual); no es puerta de aceptación.
- **Local adicional:** comprobar que la actualización de `sw.js` (cambiar una línea trivial y recargar) reemplaza la versión sin tocar datos ni sesiones.
- **Android real (pendiente, documentado, no marcar como hecho):** contra `https://iaracuelli.pythonanywhere.com`, después de subir o copiar los archivos nuevos (`manifest.webmanifest`, `icons/icon-192.png`, `icons/icon-512.png`, `sw.js`, `index.html`, `js/pwa.js`, `js/router.js`, y `backend/app.py` con sus cambios de MIME/no-cache) y recargar la app: Chrome → «Instalar app» o menú «Agregar a pantalla de inicio»; ver ícono y nombre «Taller»; abrir en `standalone` desde `/` sin barra del navegador; con contraseña aparece primero el ingreso de 005 (y sin contraseña abre directo en Inicio); Cache Storage vacío y sin datos/fotos en caché. Repetir también por HTTP común para confirmar RF-15 (no ofrece instalar, la app carga igual).

## Riesgos y decisiones de implementación

- **MIME del manifest:** si `.webmanifest` se sirve como `text/plain` u `application/octet-stream`, Chrome puede rechazar el manifest. Se registra el tipo `application/manifest+json` de forma explícita y un test lo verifica. Si en el entorno el `.js` no saliera con tipo JavaScript, se comprueba en el mismo test y se registra `text/javascript` solo si es necesario.
- **Service worker cacheado por HTTP:** el navegador puede retener `/sw.js` y no ver actualizaciones; se agrega `Cache-Control: no-cache` solo para esa ruta. No se usa `no-store` en el SW para no interferir con la revalidación normal.
- **Alcance raíz:** el archivo debe estar en `frontend/sw.js` (no en `frontend/js/`); con `scope: "/"` el registro falla si el alcance pedido no está permitido por la ubicación del archivo. El test y la verificación lo comprueban.
- **Allowlist exacta:** no se abren comodines ni rutas `/api/`; la regla existente solo acepta archivos reales de `frontend/` con `safe_join`. Rutas inexistentes, API y uploads siguen 401. Sin sesión, el manifest/SW/íconos no exponen datos de la app.
- **No romper autenticación ni renovación:** el SW no usa `respondWith` ni toca cookies; la carga de sus archivos es pública y no renueva; `GET /` y las API/uploads conservan exactamente el comportamiento de 005 (tests con reloj falso).
- **Íconos reemplazables:** el manifest apunta a rutas fijas; se documenta que un reemplazo debe conservar nombre y tamaño. Los íconos generados cumplen PNG 192/512 y ≤20 KB; un reemplazo con otro tamaño o inexistente puede invalitar la instalación (caso límite admitido).
- **HTTPS en Android:** Chrome solo ofrece instalación en HTTPS válido (o localhost en escritorio); por HTTP común la app carga pero no se instala, y en producción la cookie `Secure` exige HTTPS (spec 005). No es fallo de la app.
- **Navegadores sin service worker o registro fallido:** el registro está en un módulo aparte con detección de soporte y `catch` silencioso; nunca bloquea el login ni el dibujo de vistas.
- **Prueba en localhost no muestra ícono/nombre instalados:** la verificación local es de manifest/SW/caché; el nombre e ícono instalados y `standalone` se confirman en el Android real (pendiente documentado).
- **Sin caché de estáticos ni offline:** el SW no mejora la carga ni funciona sin red; es solo el requisito de instalabilidad. Si Chrome pide un manejador `fetch`, existe pero vacío. No se agrega botón de instalación.

## Dependencias nuevas

- **Ninguna.** Pillow 13 ya está en `requirements.txt` para generar los íconos; en ejecución no se agrega nada. Frontend en HTML/CSS/JS puros, sin frameworks ni paso de build.

## Fuera de alcance

- Uso sin conexión, caché de la app, de estáticos, de la API o de fotos; sincronización en segundo plano.
- Botón «Instalar» propio, `beforeinstallprompt`, banners de instalación, notificaciones push, tienda de apps, iOS.
- HTTPS, dominio, configuración del servidor o publicación (se usa `https://iaracuelli.pythonanywhere.com` existente).
- Cambios en datos, reglas de negocio, pantallas, textos, colores, tipografía, medidas, `docs/design.md` o `docs/constitution.md`.
- Cualquier cambio en la autenticación de la spec 005 más allá de confirmar que las nuevas rutas públicas no abren datos ni renuevan la sesión.
