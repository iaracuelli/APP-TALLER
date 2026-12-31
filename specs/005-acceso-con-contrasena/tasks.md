# Tareas 005 · Acceso con contraseña

> Cinco tareas (T0 a T4), en orden: servicio puro → configuración, modelo y arranque → API y protección total → interfaz → documentación y verificación final. La ampliación del 30/12/2026 (RF-29, RF-30 y RF-31) está incluida en estas tareas, sin agregar una sexta.
> Cada tarea empieza por sus tests (pytest, contrato de frontend, `node --check` o casos manuales) y termina con `pytest` en verde. **Ninguna tarea se da por hecha con `pytest` en rojo.**
> Al cerrar cada tarea se actualiza `MEMORY.md` (estado, decisiones nuevas con su porqué y errores a evitar), sin marcar como hechas las tareas siguientes.
> Todas las tareas parten de la spec 005 aprobada y su ampliación; el plan técnico está en `specs/005-acceso-con-contrasena/plan.md`.
> **Nota (spec 006):** RF-21 (service worker sin caché y rutas públicas sin datos) se verifica en T0/T1/T2 de `specs/006-pwa-instalable/tasks.md` (RF-7, RF-9 y RNF-3 de 006), sin duplicar tareas en 005.

---

## T0 · Servicio puro `auth.py` y sus tests ✅

**Objetivo:** escribir `backend/services/auth.py` sin Flask ni SQLAlchemy con la contraseña, la huella, el token y su hash, la ventana de 30 días, la limitación de intentos con espera creciente, la extracción de IP configurable y el chequeo de origen, todo probado con reloj falso y datos en memoria.

**RF:** RF-1 (contraseña tal cual, sin recortar; solo huella), RF-2 y RF-3 (modo sin contraseña y contraseña exacta), RF-6, RF-13 y RF-14 (sesión de 30 días), RF-16 (huella que detecta cambios), RF-9, RF-10, RF-11, RF-12 (esperas 5/10/20/40/60, reinicio y por IP), RF-24 (comparación en tiempo constante), RF-25 (mensaje de espera en español), RF-30 (IP directa por defecto, encabezado configurado, no configurado ignorado, varias IP, manipulación), RF-28 (`same_origin`) y RF-31 (modo producción decide el atributo Secure más adelante); RNF-4 y RNF-9.

**Archivos:** `backend/services/auth.py` (nuevo), `backend/tests/test_auth.py` (nuevo). No se toca `app.py` ni el modelo en esta tarea.

**Tests primero** en `backend/tests/test_auth.py` (puro, sin base, reloj falso):
- `is_password_mode`: `None`, `""`, `"   "`, `"\t\n"` → `False`; `"x"`, `" x "`, `"Taller Ñandú #3"` → `True`; no recorta el valor.
- `check_password`: correcta exacta; incorrecta por mayúscula, tilde, ñ o símbolo; con espacios exteriores e interiores significativos; `"  clave  "` distinta de `"clave"`; campo vacío/`None` da `False`; usa `hmac.compare_digest` sobre SHA-256 (misma longitud para cualquier contraseña) y dos pasadas con distinta longitud no difieren de forma apreciable.
- `password_fingerprint`: determinista para la misma contraseña; distinta si cambia un carácter o un espacio exterior; distinta con tildes/ñ; formato versionado `pbkdf2_sha256$...`; no contiene la contraseña ni es igual a su SHA-256 simple; no es reversible (solo se compara el valor guardado).
- `new_token` / `token_hash`: token aleatorio (dos llamadas distintas), longitud suficiente y caracteres seguros para URL; el hash es hexadecimal de 64 caracteres, determinista y distinto del token.
- `session_expiry`, `session_is_valid`, `renewed_expiry`: inicio en `t0`, vencimiento exacto a los 30 días (`t0 + 30*24*60*60`), válida un segundo antes, vencida en el instante exacto y después; renovar en el día 29 da 30 días desde ese uso.
- Rate limit con reloj falso: 1.º y 2.º fallo no arman espera; 3.er fallo seguido arma espera de 5 s; `wait_remaining` devuelve 5 al instante y redondea hacia arriba los segundos restantes; intento durante la espera (con correcta, incorrecta o vacío) se rechaza sin modificar ni extender `wait_until`; agotada la espera, un incorrecto arma 10 s, luego 20, 40, 60 y 60 se mantiene; un acierto después de la espera reinicia contador y nivel; un acierto antes de 3 fallos reinicia todo; fallos de una IP no afectan los de otra; el campo vacío no suma fallo; `wait_message(5)` → «Esperá 5 segundos.», `wait_message(1)` → «Esperá 1 segundo.».
- `client_ip` / `normalize_ip`: **directo** sin encabezado configurado usa la dirección directa; **detrás de proxy con encabezado configurado** usa la IP del encabezado; **encabezado no configurado ignorado** aunque venga con otra IP (devuelve la directa); **encabezado con varias IP** `"1.2.3.4, 5.6.7.8, 9.10.11.12"` usa la última (`9.10.11.12`); **manipulación** con prefijo inventado `"6.6.6.6, 9.10.11.12"` sigue usando `9.10.11.12`; encabezado vacío, ausente, `"unknown"` o con basura en la última posición cae a la directa; IPv6 válida; nombre de encabezado solo espacios equivale a no configurado.
- `same_origin`: sin `Origin` → permitido; mismo host y puerto → permitido; distinto host, `null` o `http://otro.sitio` → rechazado; puertos por defecto normalizados.

**Hecho cuando:**
- [x] `pytest` en verde con `test_auth.py` nuevo y el resto de la suite sin cambios.
- [x] `auth.py` no importa Flask ni SQLAlchemy y todos sus tests corren con valores y reloj falso, sin dormir.
- [x] La comparación de contraseña usa `hmac.compare_digest` sobre SHA-256, no recorta espacios y no filtra longitud.
- [x] La huella es derivada, no reversible, versionada y no contiene la contraseña; el token es aleatorio y solo se guarda su hash.
- [x] Las esperas 5/10/20/40/60, el reinicio con acierto, el rechazo durante la espera y la independencia por IP quedan fijados por tests.
- [x] La extracción de IP cubre directo, proxy con encabezado configurado, encabezado no configurado ignorado, varias IP y manipulación; por defecto no se confía en encabezados.
- [x] `MEMORY.md` actualizado con las decisiones del servicio puro y los errores a evitar.

---

## T1 · Configuración, modelo, arranque seguro y huella ✅

**Objetivo:** leer las variables de entorno al arrancar, negarse a arrancar en modo producción sin contraseña con un error claro sin mostrar la contraseña, crear las dos tablas nuevas sin tocar los datos existentes y mantener la huella y las sesiones coherentes al arrancar (cambio de contraseña, paso a modo sin contraseña).

**RF:** RF-1 (población de la huella sin guardar la contraseña), RF-2 y RF-3 (modo sin contraseña y contraseña configurada), RF-13 (tabla de sesiones creada sola al arrancar), RF-16 (cambio de contraseña borra todas las sesiones; pasar a modo sin contraseña las descarta y no revive al volver), RF-29 (modo producción y arranque seguro), RNF-4 (no filtrar la contraseña), RNF-7 (no perder datos de 001 a 004), RNF-8 (error de arranque).

**Archivos:** `backend/config.py` (nombres de variables y resolución al arrancar), `backend/models.py` (`AuthSession` y `AuthState`), `backend/app.py` (configuración de `create_app`, validación de producción y `_init_auth_state` después de `create_all`), `backend/tests/conftest.py` (configuración de auth por defecto para tests), `backend/tests/test_auth_config.py` (nuevo), `backend/tests/test_auth_model.py` (nuevo).

**Tests primero:**
- `test_auth_config.py`:
  - `TALLER_PRODUCTION` activo (`1`, `true`, `TRUE`, `si`, `sí`, `produccion`) con `TALLER_PASSWORD` **ausente**, **vacía** y **solo con espacios/tabuladores/saltos de línea**: `create_app()` lanza `RuntimeError` con un mensaje claro en español que nombra `TALLER_PASSWORD` y no imprime ni registra el valor; no se abre base ni se crean tablas (o una base existente queda intacta) y no se crea la app.
  - `TALLER_PRODUCTION` ausente, vacía, solo espacios, `0` o `false` con contraseña ausente/vacía/espacios: la app arranca en modo sin contraseña (RF-2, RF-29).
  - `TALLER_PRODUCTION` ausente con contraseña válida: la app arranca con contraseña `AUTH_PASSWORD` exacta y `AUTH_PRODUCTION` falso; con producción activa y contraseña válida: `AUTH_PRODUCTION` verdadero.
  - `TALLER_PASSWORD` con espacios exteriores se guarda tal cual, sin recortar; contraseña `" x "` es modo con contraseña.
  - `TALLER_IP_HEADER` ausente, vacía o con espacios → sin encabezado configurado; `" X-Forwarded-For "` se recorta; el valor se lee al arrancar (cambiar el entorno después no cambia una app ya creada).
  - Las claves explícitas pasadas a `create_app()` (`AUTH_PASSWORD`, `AUTH_PRODUCTION`, `AUTH_IP_HEADER`) pisan el entorno; `conftest.py` deja la suite en modo sin contraseña aunque la máquina tenga variables `TALLER_*`.
- `test_auth_model.py`:
  - Arrancar sobre una base con marcas, carpetas, prendas, fotos, stock, insumos y notas crea `auth_session` y `auth_state` vacías y no cambia ni borra ningún dato existente (RNF-7).
  - `auth_state` admite una sola fila (`id = 1`; un segundo id da error) y guarda solo la huella, nunca la contraseña; buscar la contraseña en todas las tablas de la base no la encuentra.
  - `auth_session.token_hash` es único (un segundo hash igual da `IntegrityError`); se puede guardar varias sesiones con distinto hash.
  - Con contraseña configurada, el primer arranque crea la huella; un segundo arranque con la **misma** contraseña conserva las sesiones; con **otra** contraseña borra todas las sesiones y guarda la huella nueva; la contraseña vieja ya no entra (en el nivel de huella) y volver luego a la anterior no revive sesiones.
  - Pasar a contraseña ausente/vacía/espacios (modo sin contraseña) al arrancar borra todas las sesiones y la huella; volver después a la misma contraseña arranca sin sesiones.
  - Si falta la fila de `auth_state` pero hay sesiones, arrancar con contraseña descarta esas sesiones y guarda la huella.

**Hecho cuando:**
- [x] `pytest` en verde con `test_auth_config.py` y `test_auth_model.py` y todos los tests anteriores siguen pasando (con `conftest.py` aislado del entorno).
- [x] `create_app()` lee `TALLER_PASSWORD`, `TALLER_PRODUCTION` y `TALLER_IP_HEADER` al arrancar y permite override explícito en `config` para tests.
- [x] En modo producción con contraseña ausente, vacía o solo con espacios, la app no arranca y el error es claro, en español, menciona la variable y no muestra ni registra la contraseña; sin modo producción, la contraseña vacía sigue siendo modo sin contraseña.
- [x] `auth_session` y `auth_state` se crean solas al arrancar sin tocar datos de las specs 001 a 004; `auth_state` tiene una sola fila y solo la huella; la contraseña no está en ninguna tabla.
- [x] Cambiar la contraseña al arrancar borra todas las sesiones; pasar a modo sin contraseña descarta sesiones y huella; volver a la misma contraseña no revive sesiones.
- [x] `MEMORY.md` actualizado con los nombres de variables, las reglas de arranque y el modelo nuevo.

---

## T2 · API de acceso, protección total de API y fotos, IP y cookie ✅

**Objetivo:** exponer `POST /api/auth/login`, `POST /api/auth/logout` y `GET /api/auth/status`, proteger toda la API y `uploads` con 401 «No autorizado» salvo las rutas públicas exactas, aplicar cookie HttpOnly/SameSite/Secure según producción, renovar la sesión con cada uso válido, evitar caché, rechazar peticiones de otro origen y limitar intentos por la IP real configurable.

**RF:** RF-1, RF-3, RF-4, RF-6, RF-7, RF-8, RF-9, RF-10, RF-11, RF-12, RF-13, RF-14, RF-15, RF-18, RF-19, RF-20, RF-22, RF-23, RF-24, RF-25, RF-26, RF-28, RF-29 (comportamiento HTTP de producción), RF-30, RF-31; RNF-4, RNF-5, RNF-6, RNF-7, RNF-8, RNF-9.

**Archivos:** `backend/app.py` (`before_request`, `after_request`, `GET /api/auth/status`, `POST /api/auth/login`, `POST /api/auth/logout`, protección de `GET /uploads/<filename>`, uso de `AUTH_CLOCK` y `AUTH_IP_HEADER`), `backend/services/errors.py` (`UNAUTHORIZED`, `INVALID_PASSWORD`, `LOGIN_WAIT`, `FORBIDDEN_ORIGIN`), `backend/tests/test_auth_api.py` (nuevo).

**Tests primero** en `backend/tests/test_auth_api.py` (con `AUTH_CLOCK` falso y `AUTH_IP_HEADER` configurable en `create_app`):
- Estado: en modo sin contraseña `GET /api/auth/status` es público y devuelve `password_required: false`, `authenticated: true`; con contraseña y sin cookie `true, false`; con sesión vigente `true, true`; con cookie vencida o falsa `true, false`; no crea ni renueva sesión.
- Login en modo sin contraseña: responde 200 sin crear fila en `auth_session`, sin `Set-Cookie` y sin sumar intentos.
- Login con contraseña: correcta crea una fila con `token_hash` (no el token), `created_at` y `expires_at` a 30 días, cookie `taller_session` con `HttpOnly`, `SameSite=Lax`, `Max-Age` de 30 días y **sin `Secure`** en desarrollo/tests; respuesta 200 `{"authenticated": true}` sin el token en el cuerpo; con `AUTH_PRODUCTION` activo la misma cookie incluye **`Secure`** además de `HttpOnly` y `SameSite` (RF-31).
- Login incorrecto y campo vacío/ausente: 401 con `INVALID_PASSWORD` y mensaje exacto «Contraseña incorrecta», sin `Set-Cookie`, sin fila de sesión y sin revelar si la variable está definida ni su longitud; el campo vacío no suma intento fallido; contraseña con espacios exteriores/tildes/ñ se acepta solo tal cual.
- Rate limit por IP: 3 fallos seguidos desde la misma IP → el siguiente intento (aunque sea correcto o vacío) responde 429 `LOGIN_WAIT` con «Esperá 5 segundos.» y `seconds: 5`, no crea sesión; con el reloj avanzado 2 s el aviso dice 3; durante la espera un acierto no inicia sesión ni reinicia/extiende la espera; agotada la espera, un incorrecto deja 10 s y luego 20, 40, 60 y 60; un acierto reinicia contador y espera; fallos de una IP no bloquean a otra.
- IP real (RF-30): **directo** sin encabezado configurado usa `remote_addr`; un encabezado presente pero no configurado (por ejemplo `X-Forwarded-For`) se ignora: variarlo no esquiva la espera; **detrás de proxy con `AUTH_IP_HEADER` configurado** se usa la IP del encabezado y dos IP distintas no comparten espera; encabezado con **varias IP** usa la última; **manipulación** con un prefijo falso `"6.6.6.6, 2.2.2.2"` no cambia la IP usada y la espera sigue aplicando a `2.2.2.2`; encabezado vacío o inválido cae a la dirección directa; la IP no aparece en respuestas ni en la base.
- Sesión: con cookie válida, `GET /api/brands` responde 200 y renueva `expires_at` a 30 días desde el uso (día 29 → vigente 30 días más); `GET /uploads/<archivo>` existente con sesión entrega el archivo; `GET /` con cookie válida también renueva; `GET /api/auth/status`, login, logout, `/css/styles.css`, `/js/router.js` y fuentes no renuevan; a los 30 días sin uso la sesión vence y responde 401.
- Logout: con sesión responde 200, borra la fila del servidor, borra la cookie; reutilizar la cookie copiada da 401; otra sesión de otro dispositivo sigue vigente; sin sesión responde 401 «No autorizado».
- Protección total (RF-18, RF-19, RF-20): sin sesión, todas las rutas de la API de las specs 001 a 004 (marcas, carpetas, prendas, conjuntos, variantes, stock, búsqueda, archivos, insumos, notas y fotos de nota, incluidos POST/PATCH/DELETE) responden 401 con `{"error": {"code": "UNAUTHORIZED", "message": "No autorizado"}}`, no ejecutan cambios y no devuelven datos; `GET /uploads/<foto existente>` y uno inexistente responden 401 con el mismo JSON, sin cuerpo de archivo y sin revelar existencia; un archivo de `uploads` no se entrega; `GET /` y los estáticos del frontend (`/css/styles.css`, `/js/*.js`, fuentes) responden 200 sin sesión; el login y el estado responden sin sesión; ninguna otra ruta queda pública; con sesión válida todo funciona como antes.
- Origen (RF-28): `POST/PATCH/DELETE` a `/api/*` con `Origin` de otro host responde 403 `FORBIDDEN_ORIGIN` y no ejecuta cambios (también en login); con `Origin` del mismo host funciona; la cookie tiene `SameSite=Lax`.
- Caché (RF-22): respuestas de API y `uploads` con y sin sesión (incluidas 401, 403, 429, login y estado) llevan `Cache-Control: no-store`.
- No filtrado: contraseña y token no aparecen en cuerpos, encabezados (salvo la cookie de sesión), errores, direcciones ni `caplog`; en `auth_session` solo está el hash del token; en `auth_state` solo la huella.

**Hecho cuando:**
- [x] `pytest` en verde con `test_auth_api.py` y la suite completa de las specs 001 a 004.
- [x] `POST /api/auth/login`, `POST /api/auth/logout` y `GET /api/auth/status` cumplen el contrato del plan; el login en modo sin contraseña no crea sesión.
- [x] Sin sesión, toda la API y `uploads` responden 401 «No autorizado» sin ejecutar nada ni entregar archivos; quedan públicos solo los estáticos del frontend, el login y el estado (más manifest, íconos y service worker cuando existan).
- [x] Sin sesión y con sesión, las respuestas de API y `uploads` llevan `Cache-Control: no-store`.
- [x] La cookie es HttpOnly y SameSite siempre, Secure en producción y no Secure en desarrollo/tests; la sesión dura 30 días, se renueva con uso válido y se borra del servidor al cerrar sesión.
- [x] El rate limit funciona por IP con espera 5/10/20/40/60, reinicio con acierto y rechazo sin evaluar durante la espera; la IP sale de la conexión directa por defecto o del encabezado configurado, con los casos de varias IP, encabezado no configurado y manipulación cubiertos por tests.
- [x] Las peticiones de otro sitio no operan la API (SameSite y chequeo de `Origin`) y ningún test deja la contraseña en logs o respuestas.
- [x] `MEMORY.md` actualizado con el contrato de acceso, la protección, la IP configurable y los errores a evitar.

---

## T3 · Interfaz: pantalla de ingreso, estado de sesión, 401 global y «Cerrar sesión» ✅

**Objetivo:** mostrar la pantalla de ingreso cuando hay contraseña y no hay sesión, permitir entrar con una contraseña y avisar espera o error, volver al ingreso ante cualquier 401 de la API y ofrecer «Cerrar sesión» en Inicio cuando hay sesión activa, con diseño a 390 px y textos en español.

**RF:** RF-2 (sin contraseña no aparece el ingreso), RF-4, RF-5, RF-6, RF-7, RF-9 (aviso con segundos), RF-14 (sesión vencida vuelve al ingreso), RF-15, RF-27, RF-23 y RF-25 (sin mostrar contraseña ni token), RF-31 (la cookie es del navegador, no se lee desde JS); RNF-1, RNF-2, RNF-3.

**Archivos:** `frontend/index.html` (pantalla de ingreso con campo de contraseña, etiqueta, botón «Ingresar» y contenedor de error/aviso), `frontend/js/api.js` (`authStatus`, `login`, `logout` y manejo global de 401 `UNAUTHORIZED`), `frontend/js/auth.js` (nuevo: estado de sesión, ingreso, espera, logout y manejo de 401), `frontend/js/router.js` (consulta de estado al cargar y ruta pedida tras entrar), `frontend/js/views/home.js` («Cerrar sesión»), `frontend/css/styles.css` (pantalla de ingreso, error, aviso y botón), `backend/tests/test_frontend_auth.py` (nuevo: contrato de la interfaz).

**Tests primero:**
- `test_frontend_auth.py` (contrato, sin navegador): `index.html` tiene un único campo de contraseña (`type="password"`) con `<label>` asociada y sin campo de usuario, un botón real «Ingresar», el error con `role="alert"` asociado al campo y la pantalla de ingreso oculta por defecto; no hay `localStorage` para la sesión; `api.js` exporta `authStatus`, `login` y `logout`, y maneja `401` con código `UNAUTHORIZED` sin confundirlo con `INVALID_PASSWORD`; `auth.js` contiene «Contraseña incorrecta», «Ingresar», «Cerrar sesión» y no escribe la contraseña en `console` ni en la URL; `home.js` condiciona «Cerrar sesión» a sesión activa y modo con contraseña; la pantalla no ofrece usuario, registro ni recuperar contraseña.
- `node --check` sobre `api.js`, `router.js`, `auth.js`, `home.js` y los módulos tocados antes de abrir el navegador.
- Casos manuales anotados para Chrome DevTools con `emulate({viewport: "390x844x3,mobile,touch"})`: (1) ingreso en modo con contraseña, sin desplazamiento de costado; (2) campo vacío sin espera local → «Contraseña incorrecta» desde la API (la petición no se corta en el navegador; si hay espera local se muestra el aviso sin llamar); (3) contraseña incorrecta → mensaje anunciado y asociado; (4) espera activa → «Esperá 5 segundos.» visible; (5) contraseña correcta → abre la ruta pedida (por ejemplo `#/marcas`) o Inicio; (6) reabrir la app con sesión → entra directo; (7) sesión vencida o cookie borrada → próximo pedido muestra ingreso sin datos; (8) Inicio con sesión → «Cerrar sesión» de al menos 44 px; (9) clic en «Cerrar sesión» → vuelve al ingreso; (10) modo sin contraseña → no aparece ingreso ni «Cerrar sesión» y la app funciona como antes; (11) error de red o 401 global → ingreso sin dejar ver datos.

**Hecho cuando:**
- [x] `test_frontend_auth.py` en verde y `pytest` completo en verde; `node --check` sin errores.
- [x] Con contraseña y sin sesión, cualquier pantalla muestra solo el ingreso (campo oculto con etiqueta, sin usuario, botón «Ingresar»); no se ven datos, barra superior ni barra inferior.
- [x] Contraseña incorrecta o campo vacío muestra «Contraseña incorrecta» asociado al campo y no entra; la espera muestra el aviso en español con los segundos restantes; la contraseña correcta entra y abre la ruta pedida o Inicio.
- [x] Cualquier 401 `UNAUTHORIZED` de la API devuelve al ingreso limpiando la pantalla; las sesiones vencidas también; un `INVALID_PASSWORD` del login no dispara ese camino.
- [x] «Cerrar sesión» aparece en Inicio solo con sesión activa y modo con contraseña, mide al menos 44 px, está en español y al tocarlo vuelve al ingreso.
- [x] En modo sin contraseña no aparece ni el ingreso ni «Cerrar sesión»; la app se comporta como en las specs 001 a 004.
- [x] Verificado a 390 px sin desplazamiento de costado, con foco visible, contraste suficiente, botones reales y textos en español.
- [x] `MEMORY.md` actualizado con las decisiones de interfaz y los casos revisados.

---

## T4 · `docs/design.md`, verificación final y regresión ✅

**Objetivo:** dejar la guía de diseño alineada con la implementación, demostrar que las specs 001 a 004 siguen funcionando igual con sesión y en modo sin contraseña, revisar los criterios de aceptación (incluidos RF-29 a RF-31) y dejar constancia de lo que queda diferido a la spec 006.

**RF:** RF-26 (regresión de las specs 001 a 004 sin cambios de datos ni reglas), RF-29, RF-30 y RF-31 (verificación final), RF-17 (sin autoría ni historial), RNF-1, RNF-2, RNF-3 (revisión a 390 px), RNF-4 (revisión de filtraciones), RNF-5, RNF-6 (prueba manual), RNF-7 (datos conservados), RNF-8, RNF-9; RF-21 queda diferida a la spec 006.

**Archivos:** `docs/design.md` (aclaraciones de la pantalla de ingreso: vuelta al ingreso ante 401, aviso de espera con segundos, «Cerrar sesión» visible solo con sesión activa y oculto en modo sin contraseña), `specs/005-acceso-con-contrasena/tasks.md` (marcar solo lo verificado al cerrar), `backend/tests/test_auth_regression.py` (nuevo, si hace falta complementar la regresión).

**Tests primero:**
- `test_auth_regression.py`: con una base con datos de las specs 001 a 004 y contraseña configurada, iniciar sesión y recorrer las rutas principales (marcas, carpetas, prendas, conjuntos, stock, búsqueda, fotos, insumos, notas) da las mismas respuestas y datos que en modo sin contraseña; activar, cambiar y quitar la contraseña conserva todos los datos y fotos; las tablas nuevas no alteran conteos ni resultados; sin sesión no queda accesible ninguna ruta de datos salvo lo público; las respuestas no agregan usuario, autor ni historial; `GET /`, CSS, JS y fuentes siguen públicos; el service worker no existe todavía y la regla queda preparada.
- Revisión manual con Chrome DevTools a 390 px: ingreso, error, espera, Inicio con «Cerrar sesión», logout, vuelta al ingreso tras 401 y modo sin contraseña, sin desplazamiento lateral y con áreas táctiles de 44 px.
- Revisión manual de RNF-6 con las 500 prendas de RNF-2 de la spec 001 y contraseña configurada: la comprobación de sesión no agrega demora perceptible respecto del funcionamiento normal.
- Revisión manual del mensaje de arranque en producción sin contraseña (RF-29/RNF-8): claro, en español, sin mostrar la contraseña.
- Comprobación de que `docs/design.md` coincide con lo implementado; si algo difiere, se corrige la interfaz o se avisa antes de cerrar.

**Hecho cuando:**
- [x] `pytest` completo en verde, incluida la regresión de las specs 001 a 004 con sesión y sin contraseña.
- [x] `docs/design.md` describe la pantalla de ingreso, el aviso de espera, la vuelta al ingreso por 401 y «Cerrar sesión» en Inicio tal como quedaron implementados.
- [x] A 390 px se revisaron todos los casos de T3 sin desplazamiento de costado, con etiquetas, foco visible, contraste y botones de al menos 44 px; todos los textos están en español.
- [x] Se marcaron en la spec 005 solo los criterios efectivamente verificados; RF-21 (service worker) queda expresamente diferido a la spec 006.
- [x] `MEMORY.md` actualizado con el estado final: spec 005 implementada y verificada en local, pendientes de Android o de la spec 006 si los hubiera.

---

## Corrección tras la validación (30/12/2026)

- **RF-13 / RNF-5 (renovación de cookie):** cuando un uso válido renueva `expires_at`, `before_request` guarda el token en `g` y `after_request` reemite `taller_session` con el mismo token, `Max-Age` de 30 días, `Path=/`, `HttpOnly`, `SameSite=Lax` y `Secure` solo en producción. No se reemite en login (ya emite la suya), logout, status, estáticos públicos ni respuestas 401/403/429. Tests en `test_auth_api.py` con reloj falso (uso al día 29, mismo token, atributos en desarrollo y producción, ausencia en los casos indicados).
- **RF-9 (campo vacío durante espera):** en `auth.js`, el campo vacío sin espera local ya no se corta en el navegador: la petición llega a la API, que revisa la espera antes de parsear el cuerpo y responde 429 `LOGIN_WAIT` con los segundos restantes; si hay espera local, se sigue mostrando el aviso sin llamar. Tests: `test_login_with_empty_field_during_wait_returns_429` en `test_auth_api.py` y contrato en `test_frontend_auth.py`.
