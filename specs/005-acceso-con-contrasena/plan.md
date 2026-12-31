# Plan 005 · Acceso con contraseña

> Estado: aprobado, implementado y verificado en local (la spec 005 está aprobada por QA con la ampliación del 30/12/2026: RF-29, RF-30 y RF-31).
> Sigue la arquitectura de las specs 001 a 004: Flask + SQLite + frontend sin frameworks ni build; la lógica de autenticación vive en un servicio puro (`backend/services/auth.py`) y las rutas solo orquestan.
> Esta spec **envuelve** a las specs 001 a 004: no cambia sus datos, reglas de negocio ni pantallas existentes.

## Arquitectura

Se agregan **dos tablas nuevas** (`auth_session` y `auth_state`), **un servicio puro** (`auth.py`) y tres operaciones de acceso. `create_all` crea las tablas que faltan y deja intacto todo lo guardado por las specs 001 a 004.

```text
navegador → POST /api/auth/login   → auth.py (puro) → auth_session / auth_state → Set-Cookie
          → POST /api/auth/logout  → borra auth_session → borra cookie
          → GET  /api/auth/status  → password_required + authenticated
          → resto de /api/* y /uploads/* → before_request valida cookie/sesión → 401 «No autorizado»
```

```text
backend/
  config.py                     # NUEVO: nombres de variables TALLER_* y lectura al arrancar
  models.py                     # NUEVO: AuthSession, AuthState (sin tocar las tablas existentes)
  services/auth.py              # NUEVO: contraseña, huella, token, sesión, rate limit e IP (puro)
  services/errors.py            # errores de acceso en español
  app.py                        # NUEVO: arranque seguro, before/after_request, rutas /api/auth/*
  tests/conftest.py             # fija la configuración de auth por defecto (modo sin contraseña)
  tests/test_auth.py            # NUEVO: servicio puro con reloj falso
  tests/test_auth_config.py     # NUEVO: variables, modo producción y arranque seguro
  tests/test_auth_model.py      # NUEVO: tablas, huella, sesiones y no migración
  tests/test_auth_api.py        # NUEVO: contrato de acceso, protección total, IP y cookie
frontend/
  index.html                    # pantalla de ingreso (campo contraseña, «Ingresar»)
  js/api.js                     # authStatus/login/logout y manejo global de 401 «UNAUTHORIZED»
  js/router.js                  # consulta el estado al cargar y muestra ingreso o la ruta pedida
  js/auth.js                    # NUEVO: estado de sesión, pantalla de ingreso, aviso de espera y logout
  js/views/home.js              # «Cerrar sesión» cuando hay sesión activa
  css/styles.css                # pantalla de ingreso, error, espera y botón de 44 px
docs/design.md                  # ajustes mínimos de la guía de ingreso y cierre de sesión
```

**Qué no cambia:** rutas, datos y reglas de marcas, carpetas, prendas, conjuntos, stock, búsqueda, insumos y notas; `docs/constitution.md`; el service worker no se agrega en esta spec 005: existe desde la spec 006 (RF-21 verificado en 006).

## Configuración

La configuración se lee **al arrancar** en `create_app()` (no al importar el módulo). Para los tests, `config` explícito pasado a `create_app()` pisa lo leído del entorno; `conftest.py` fija los valores de desarrollo/tests para que la suite no dependa del entorno de la máquina.

| Variable de entorno | Clave de `app.config` | Regla |
| --- | --- | --- |
| `TALLER_PASSWORD` | `AUTH_PASSWORD` | Contraseña compartida. Se toma **tal cual**, sin recortar espacios. Ausente, vacía o solo con espacios (espacios, `\t`, `\n`, `\r`) significa «sin contraseña configurada». |
| `TALLER_PRODUCTION` | `AUTH_PRODUCTION` | Modo producción activo si existe y su valor recortado en minúsculas es `1`, `true`, `si`, `sí`, `yes`, `produccion` o `production`. Ausente, vacía, solo espacios o cualquier otro valor (incluidos `0`, `false`, `no`) significa desarrollo/tests. |
| `TALLER_IP_HEADER` | `AUTH_IP_HEADER` | Nombre del encabezado del que se toma la IP real (por ejemplo `X-Forwarded-For`). Ausente, vacía o solo espacios significa **no confiar en encabezados**: se usa la dirección directa de la conexión. Se recorta el nombre; se lee sin distinguir mayúsculas. |
| — | `AUTH_CLOCK` | Solo para tests: función que devuelve la hora actual en segundos epoch; por defecto `time.time`. |

- `backend/config.py` expone las constantes de los nombres de las variables y una función pura `auth_settings(environ, overrides)` que devuelve `{password, production, ip_header}` ya resueltos; `config.py` no lee el entorno al importarse.
- **Arranque seguro (RF-29):** si `production` está activo y `password` no está definido (falta, vacío o solo espacios), `create_app()` lanza un `RuntimeError` claro en español: «Error de configuración: en modo producción la variable de entorno TALLER_PASSWORD es obligatoria y no puede estar vacía.» El mensaje nombra la variable pero **nunca imprime ni registra el valor** de la contraseña; la validación ocurre antes de `db.init_app`, `_migrate_schema` y `create_all`, así que no se abre la base ni se tocan datos.
- **Sin producción:** si `password` no está definido, la app arranca en modo sin contraseña (RF-2): no pide ingreso, no usa sesiones y responde como antes. Si hay contraseña, la app funciona con contraseña y cookie sin `Secure`.
- **Con producción y contraseña válida:** modo con contraseña y cookie con `Secure`.
- Los tests de entorno usan `monkeypatch.setenv`/`delenv` y llaman a `create_app()` sin claves `AUTH_*` para comprobar la lectura real; los demás tests usan los valores fijados por `conftest.py`.

## Modelo de datos

### Tablas nuevas

| Tabla | Modelo | Campos | Reglas |
| --- | --- | --- | --- |
| `auth_session` | `AuthSession` | `id` entero PK, `token_hash` texto 64 único, `created_at` fecha/hora UTC, `expires_at` fecha/hora UTC | Guarda el **hash** del token de sesión, nunca el token. `token_hash` es único (índice por la restricción). No guarda usuario, IP, autor ni historial (RF-13, RF-17). |
| `auth_state` | `AuthState` | `id` entero PK con `CHECK (id = 1)`, `password_fingerprint` texto 128 | **Una sola fila**, solo la huella derivada de la contraseña (no la contraseña). Sin fecha ni historial (RF-1, RF-16, RNF-4). |

- `create_all` crea `auth_session` y `auth_state` sobre una base existente sin tocar marcas, carpetas, prendas, fotos, stock, insumos ni notas (RNF-7). No hay migración de tablas existentes ni columnas nuevas en ellas.
- Las fechas se guardan en UTC con `DateTime(timezone=True)`; como SQLite las devuelve sin zona, `auth.py` ofrece helpers puros para tratar una fecha ingenua como UTC y convertir a/desde epoch.

### Arranque: huella y sesiones (RF-16, RNF-7)

Después de `_migrate_schema()` y `db.create_all()`, dentro del contexto de la app, `_init_auth_state()` decide:

1. **Modo con contraseña:**
   - Calcula la huella de la contraseña actual.
   - Si no existe `auth_state`: inserta la fila con `id = 1` y la huella, y borra todas las sesiones (evita sesiones huérfanas si faltaba la huella).
   - Si existe y la huella **no coincide**: borra todas las filas de `auth_session`, actualiza la huella guardada y confirma. Todos los dispositivos quedan afuera y hay que ingresar con la contraseña nueva. Aunque después se vuelva a la contraseña anterior, las sesiones viejas ya no existen.
   - Si coincide: conserva las sesiones.
2. **Modo sin contraseña:** borra todas las filas de `auth_session` y borra la fila de `auth_state` (si existe). Así volver después a la misma contraseña no revive sesiones viejas.
3. Si el arranque falla por modo producción sin contraseña, no se ejecuta ninguno de los pasos anteriores: la base ni se abre (RNF-7, RNF-8).

No hay limpieza periódica: una sesión vencida se borra al intentar usarse, al cerrar sesión, al cambiar la contraseña o al entrar en modo sin contraseña. La tabla tiene a lo sumo unas pocas filas (dos celulares).

## Servicio puro `backend/services/auth.py`

Sin Flask ni SQLAlchemy. Recibe valores y un reloj (`now` en segundos epoch) y devuelve resultados o estados en memoria. Tests en `backend/tests/test_auth.py`, primero en rojo, con reloj falso.

### Contraseña, huella y token

| Función | Qué hace | RF |
| --- | --- | --- |
| `is_password_mode(password)` | `True` si es texto y tiene al menos un carácter distinto de espacio en blanco (`password.strip() != ""`); `False` para `None`, `""`, `"   "`, `"\t\n"`. No recorta el valor para guardarlo ni compararlo. | RF-2, RF-3 |
| `check_password(provided, configured)` | Compara en tiempo constante con `hmac.compare_digest` sobre el **SHA-256** de ambos textos codificados en UTF-8: así ambos lados miden igual y no se filtra la longitud. No recorta espacios; distingue mayúsculas, tildes, ñ, símbolos y espacios exteriores e interiores. `False` si falta un texto. | RF-1, RF-3, RF-7, RF-24 |
| `password_fingerprint(password)` | Deriva la huella con `hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), FINGERPRINT_SALT, 100_000)` y la guarda con formato versionado `pbkdf2_sha256$100000$<hex>`. Es determinista para la misma contraseña, no reversible y no contiene la contraseña. | RF-1, RF-16, RNF-4 |
| `new_token()` | Token aleatorio impredecible con `secrets.token_urlsafe(32)` (256 bits). | RF-13, RF-23 |
| `token_hash(token)` | SHA-256 hexadecimal de 64 caracteres del token; es lo único que se guarda en `auth_session.token_hash`. | RF-13, RF-23 |

### Sesión de 30 días

| Función | Qué hace | RF |
| --- | --- | --- |
| `session_expiry(now)` | `now + 30 * 24 * 60 * 60` (ventana deslizante de 30 días). | RF-6, RF-13, RNF-5 |
| `session_is_valid(expires_at, now)` | `True` mientras `now < expires_at`; vencida en `now >= expires_at`. | RF-14 |
| `renewed_expiry(now)` | Igual a `session_expiry(now)`: cada uso válido renueva el plazo a 30 días desde ese uso. | RF-13, RNF-5 |

La renovación se guarda en `auth_session.expires_at` al atender una petición autenticada a la API, a `/uploads/*` o a `GET /` con una sesión vigente (pantalla). No renuevan: login, logout, estado (`GET /api/auth/status`), CSS, JS, fuentes, manifest, íconos ni service worker.

### Limitación de intentos por IP (RF-9 a RF-12, RF-30)

Estado en memoria por dirección IP: `{ip: {"failures": int, "level": int, "wait_until": float | None}}`; el diccionario vive en `app.extensions["auth_attempts"]` (un proceso). Funciones puras que reciben el diccionario, la IP y `now`:

| Función | Qué hace |
| --- | --- |
| `wait_remaining(attempts, ip, now)` | Si hay espera activa (`wait_until > now`), devuelve los segundos restantes redondeados hacia arriba (`ceil`); si no, `0`. No modifica el estado. |
| `clear_expired_wait(attempts, ip, now)` | Si había espera y ya venció (`now >= wait_until`), deja `wait_until = None` conservando `level`; si no, no hace nada. |
| `record_failure(attempts, ip, now)` | Si no hubo esperas (`level = -1`), suma un fallo; al llegar a 3 fallos seguidos arma la espera de `WAIT_STEPS[0] = 5` s (`level = 0`, `wait_until = now + 5`). Si ya hubo una espera vencida (`level >= 0`), este incorrecto arma la espera siguiente: `level + 1` con tope en el último escalón (`WAIT_STEPS = (5, 10, 20, 40, 60)`). |
| `record_success(attempts, ip)` | Borra el estado de esa IP: contador y espera vuelven a cero; las demás IP no se tocan. |
| `wait_message(seconds)` | Texto en español con los segundos restantes: `Esperá 5 segundos.` (singular `Esperá 1 segundo.`). Solo indica los segundos. |

Flujo del login en modo con contraseña:

1. `remaining = wait_remaining(attempts, ip, now)`; si es `> 0`, responde 429 con el aviso de espera **sin evaluar la contraseña, sin reiniciar ni extender la espera y sin iniciar sesión**, aunque el campo venga vacío o la contraseña sea correcta.
2. Si no hay espera activa, llama a `clear_expired_wait` y evalúa el intento.
3. Campo vacío (`""` o ausente): «Contraseña incorrecta», no suma fallo ni toca la espera; si había una espera vencida, queda limpia pero conserva el escalón.
4. Contraseña incorrecta: `record_failure`; responde «Contraseña incorrecta». El tercer fallo seguido ya arma la espera de 5 s para el intento siguiente.
5. Contraseña correcta: `record_success`, crea la sesión y responde bien. La espera vencida no bloquea la contraseña correcta.

### IP real configurable (RF-30, RNF-9)

| Función | Qué hace |
| --- | --- |
| `normalize_ip(value)` | Si `value` es una dirección IPv4 o IPv6 válida (`ipaddress.ip_address`), devuelve su texto canónico; si no, `None`. |
| `client_ip(direct, configured_header, header_value)` | Si `configured_header` está vacío o solo con espacios, devuelve la dirección directa normalizada (o el texto directo recortado) **ignorando `header_value`**: por defecto no se confía en encabezados. Si hay encabezado configurado y `header_value` falta, está vacío o su última parte separada por coma no es una IP válida, devuelve la dirección directa. Si la última parte sí es válida, devuelve esa IP canónica. |

- El encabezado configurado se lee de `request.headers.get(app.config["AUTH_IP_HEADER"])` (Flask lo busca sin distinguir mayúsculas); si no hay encabezado configurado, la ruta pasa `None` y no lee ningún encabezado.
- Varias direcciones separadas por coma (`"1.2.3.4, 5.6.7.8"`): se toma la **última** (la que agrega el proxy más cercano); un prefijo inventado por el cliente no cambia la IP. Si la última no es IP válida (basura, `unknown`, vacío), se cae a la dirección directa.
- La IP solo se usa como clave del diccionario de intentos; no se guarda en la base, no se muestra y no se registra (RF-17, RF-30).

### Origen de la petición (RF-28)

| Función | Qué hace |
| --- | --- |
| `same_origin(origin, host)` | `True` si no viene `Origin` (cliente no navegador o navegador que no lo envía) o si el host del `Origin` coincide con el `Host` de la petición (sin distinguir mayúsculas y normalizando puertos por defecto). `False` si el origen es otro sitio o `null`. |

La cookie usa `SameSite=Lax` y, además, toda petición insegura (`POST`, `PUT`, `PATCH`, `DELETE`) a `/api/*` con `Origin` de otro sitio se rechaza con 403 y no ejecuta nada.

## Contrato de la API

Todos los errores mantienen la forma `{"error": {"code", "message"}}` con mensajes en español. Las respuestas de `/api/*` y `/uploads/*` llevan `Cache-Control: no-store`.

### Acceso

| Método y ruta | Sesión | Comportamiento |
| --- | --- | --- |
| `GET /api/auth/status` | Pública | `200 {"password_required": bool, "authenticated": bool}`. Modo sin contraseña: `password_required: false`, `authenticated: true`. Modo con contraseña sin sesión válida: `true, false`; con sesión vigente: `true, true`. No crea ni renueva sesión. |
| `POST /api/auth/login` | Pública | JSON `{"password": "..."}`. Modo sin contraseña: `200 {"authenticated": true}` **sin crear sesión, sin cookie y sin tocar el rate limit**. Modo con contraseña: ver abajo. |
| `POST /api/auth/logout` | Requiere sesión en modo con contraseña | Borra la fila de `auth_session` en el servidor, borra la cookie y responde `200 {"logged_out": true}`; las sesiones de otros dispositivos quedan intactas. En modo sin contraseña responde `200 {"logged_out": true}` sin tocar nada. |

Login en modo con contraseña:

- Espera activa: `429 {"error": {"code": "LOGIN_WAIT", "message": "Esperá N segundos."}, "seconds": N}` sin evaluar contraseña ni crear sesión.
- Campo vacío o ausente: `401 {"error": {"code": "INVALID_PASSWORD", "message": "Contraseña incorrecta"}}`; no suma intento fallido.
- Contraseña incorrecta: `401` con el mismo código y mensaje «Contraseña incorrecta»; suma un fallo según el servicio.
- Contraseña correcta: crea la fila `auth_session` con `token_hash`, `created_at`, `expires_at = now + 30 días`; responde `200 {"authenticated": true}` y envía la cookie de sesión. El token **solo** viaja en la cookie; el cuerpo no lo incluye.

Cookie de sesión:

- Nombre: `taller_session`. `Path=/`, `HttpOnly`, `SameSite=Lax`, `Max-Age` de 30 días y `Secure` solo cuando `AUTH_PRODUCTION` está activo (RF-31).
- Se borra con `Max-Age=0` y los mismos atributos al cerrar sesión.
- `SameSite=Lax` no se envía en peticiones iniciadas desde otro sitio (RF-28); el chequeo de `Origin` rechaza además las peticiones inseguras cruzadas.

### Protección total (RF-18 a RF-22)

Un `before_request` único decide en este orden:

1. **Origen:** si el método es inseguro, la ruta empieza con `/api/` y viene `Origin`, se exige `same_origin`; si no coincide → `403 {"error": {"code": "FORBIDDEN_ORIGIN", "message": "Origen no permitido"}}` sin ejecutar la operación.
2. **Modo sin contraseña:** si no hay contraseña configurada, no se exige sesión y todo sigue como en las specs 001 a 004 (sin renovar nada).
3. **Público exacto (RF-20):** sin sesión responden solo:
   - los archivos estáticos del frontend servidos por Flask (`GET`/`HEAD` de `static` e `index`: HTML, CSS, JS y fuentes, incluidos los que dibujan pantallas; también manifest, íconos y service worker, que existen desde la spec 006 y son públicos según RF-7, RF-9 y RNF-3);
   - `POST /api/auth/login` y `GET /api/auth/status`.
   - `GET /` con una cookie de sesión válida renueva el plazo (es una pantalla de la app); los demás archivos públicos no renuevan.
4. **Todo lo demás exige sesión:** cualquier `/api/*` (incluido logout), `GET /uploads/<filename>` y cualquier otra ruta. Se lee la cookie `taller_session`, se calcula `token_hash` y se busca en `auth_session`; si falta, no existe o está vencida (`now >= expires_at`) → `401 {"error": {"code": "UNAUTHORIZED", "message": "No autorizado"}}` sin ejecutar la operación, sin cuerpo de archivo y sin revelar si un archivo existe. Si es válida, se renueva `expires_at` a `now + 30 días` y se guarda la sesión para el logout.
5. **Sin caché:** `after_request` agrega `Cache-Control: no-store` a toda respuesta de `/api/*` y `/uploads/*`, incluidas las de error 401, 403, 429 y el login.

`GET /uploads/<filename>` conserva su implementación (`send_from_directory`) pero queda detrás del `before_request`: sin sesión nunca llega a buscar ni entregar el archivo.

### Errores nuevos (`backend/services/errors.py`)

| Situación | Código | HTTP | Mensaje |
| --- | --- | --- | --- |
| Sin sesión válida en API, foto o ruta protegida | `UNAUTHORIZED` | 401 | «No autorizado» |
| Contraseña incorrecta o campo vacío | `INVALID_PASSWORD` | 401 | «Contraseña incorrecta» |
| Intento durante espera activa | `LOGIN_WAIT` | 429 | «Esperá N segundos.» (`seconds`: N) |
| Petición insegura desde otro sitio | `FORBIDDEN_ORIGIN` | 403 | «Origen no permitido» |
| Arranque en producción sin contraseña | — (no es HTTP) | — | `RuntimeError` «Error de configuración: en modo producción la variable de entorno TALLER_PASSWORD es obligatoria y no puede estar vacía.» |

## Frontend

Sigue `docs/design.md` (390 px, paleta, áreas táctiles de 44 px, botones principales de 48 px, textos en español). No usa frameworks ni build ni guarda la sesión en `localStorage`: la sesión vive solo en la cookie HttpOnly administrada por el navegador.

### Pantalla de ingreso

- Se agrega en `index.html` una pantalla de ingreso con título, un único `<input type="password">` con `<label>` asociada, sin campo de usuario, y un botón real «Ingresar». El error va en un `<p role="alert">` asociado al campo (`aria-describedby`) para RNF-3.
- Al cargar la app, `router.js` consulta `GET /api/auth/status` antes de dibujar cualquier ruta:
  - `password_required: false` (modo sin contraseña): no se muestra el ingreso y la app funciona como siempre.
  - `password_required: true` y `authenticated: false`: se muestra la pantalla de ingreso en lugar de la pantalla pedida, ocultando barra superior, contenido y barra inferior; no se piden datos de la app. Se recuerda la ruta pedida (hash actual) para abrirla después de entrar.
  - `password_required: true` y `authenticated: true`: se dibuja la ruta pedida normalmente.
- Enviar con el campo vacío o con una contraseña llama a `POST /api/auth/login` con el valor tal cual, sin recortar. Si no hay una espera local activa, el campo vacío también se envía a la API para recibir el 429 con los segundos cuando hay una espera en el servidor; el campo vacío no suma intento fallido y, sin espera, la API responde «Contraseña incorrecta». Si hay espera local (contador en curso), no se llama a la API y se mantiene el aviso con los segundos restantes.
- Contraseña incorrecta: se muestra «Contraseña incorrecta» asociado al campo y no se entra. Espera activa: se muestra el aviso de la API con los segundos restantes (por ejemplo «Esperá 5 segundos.») en el mismo lugar de error. Con la contraseña correcta se oculta el ingreso, se muestra la app y se abre la ruta pedida o Inicio.
- Cualquier respuesta `401` con código `UNAUTHORIZED` de `api.js` dispara el manejo global: se limpia la pantalla actual y se muestra el ingreso, sin dejar ver datos. Un `401 INVALID_PASSWORD` del login no dispara ese camino: se queda en el ingreso con el mensaje.
- El botón «Cerrar sesión» aparece en Inicio solo cuando `password_required` es verdadero y hay sesión activa (RF-27); no aparece en modo sin contraseña ni con sesión vencida. Al tocarlo llama a `POST /api/auth/logout`, y con la respuesta vuelve a la pantalla de ingreso. Mide al menos 44 px y su texto está en español.
- La pantalla de ingreso no tiene desplazamiento horizontal a 390 px, el campo y el botón miden al menos 44 px y respetan la tipografía y los colores de `docs/design.md`.

## Riesgos y decisiones de implementación

- **No filtrar la contraseña.** La contraseña solo existe en la variable de entorno mientras corre el proceso y en la memoria del request de login. No se guarda en la base, ni en `auth_state` (solo la huella derivada), ni se escribe en logs, respuestas, errores ni direcciones. El error de arranque de modo producción nunca incluye el valor de la variable (ni siquiera espacios). Los tests revisan el contenido de la base, las respuestas, los errores y `caplog` con una contraseña reconocible.
- **IP falsificada si se confía en un encabezado sin proxy.** Por defecto no se lee ningún encabezado: se usa la dirección directa. `TALLER_IP_HEADER` solo debe configurarse cuando hay un proxy delante que escribe o pisa ese encabezado. Aun así se toma la última dirección (la del proxy más cercano) para que un prefijo manipulado por el cliente no cambie la IP, y un valor inválido cae a la dirección directa. Si hay varios proxies encadenados, la última puede ser el proxy y no el visitante: se documenta como limitación de despliegue; no se agrega configuración de cantidad de proxies.
- **Tabla nueva en base existente.** `create_all` agrega `auth_session` y `auth_state` sin migrar ni tocar las tablas de las specs 001 a 004. Los tests arrancan la app sobre una base con marcas, carpetas, prendas, fotos, stock, insumos y notas y comparan que todo sigue igual (RNF-7). La validación de producción ocurre antes de abrir la base, así un arranque fallido no modifica nada.
- **Huella y versionado de la contraseña.** La huella es PBKDF2-HMAC-SHA256 con sal fija y formato versionado `pbkdf2_sha256$100000$<hex>`: no es reversible, no contiene la contraseña y detecta cualquier cambio del valor exacto (incluidos espacios exteriores, mayúsculas o tildes). Si en el futuro cambia el algoritmo o las iteraciones, la huella guardada no coincidirá y el arranque borrará las sesiones: es el comportamiento seguro esperado (solo hay que volver a ingresar). Si falta la fila de `auth_state`, se descartan las sesiones existentes y se guarda la huella nueva.
- **Sesiones copiadas.** El servidor guarda solo el hash SHA-256 del token aleatorio de 256 bits. El token viaja solo en la cookie HttpOnly; no aparece en cuerpos, mensajes ni direcciones. «Cerrar sesión» borra la fila del servidor, así una cookie copiada deja de servir; el vencimiento a los 30 días y el cambio de contraseña también la invalidan. Pasar a modo sin contraseña borra sesiones y huella, y volver a la misma contraseña no revive sesiones viejas.
- **Rate limit en memoria.** El diccionario de intentos vive en el proceso: se reinicia al reiniciar la app y no se comparte entre varios procesos. Es suficiente para la app de dos personas en un solo proceso y evita escribir IPs o historiales en la base (RF-17). Un ataque sostenido no tiene bloqueo permanente más allá de la espera creciente, como dice la spec (fuera de alcance la fuerza bruta avanzada). Los tests usan `AUTH_CLOCK` con reloj falso y nunca esperan de verdad.
- **Cookie Secure en HTTP local.** En producción la cookie lleva `Secure`, así que el navegador solo la enviará por HTTPS; publicación y HTTPS quedan fuera de alcance (spec posterior). En desarrollo y tests la cookie no lleva `Secure` para que funcione sobre `http://localhost`. Los tests revisan los atributos exactos en ambos modos.
- **Reloj falso en tests.** `AUTH_CLOCK` se inyecta en `app.config` (por defecto `time.time`); el servicio puro recibe `now` explícito. Se prueban el día 29, el vencimiento a los 30 días, la espera de 5/10/20/40/60 segundos, los intentos durante la espera y el reinicio por acierto sin `sleep`. Las fechas SQLite sin zona se interpretan como UTC.
- **Origen y CSRF.** `SameSite=Lax` cubre el envío de la cookie desde otro sitio; además se rechaza con 403 toda petición insegura a `/api/*` con `Origin` de otro host. Los clientes que no envían `Origin` (tests con cliente de Flask, herramientas) no se bloquean, pero no pueden usar la cookie de un navegador ajeno. El login también queda cubierto por el chequeo de origen.
- **Rendimiento (RNF-6).** Cada petición protegida hace una búsqueda indexada por `token_hash` y un `UPDATE` de `expires_at`; con dos usuarios y SQLite es despreciable. Los tests de rendimiento de las specs 001 a 004 corren en modo sin contraseña y no cambian. La verificación con contraseña sobre 500 prendas queda como prueba manual de RNF-6.
- **Service worker.** No se agrega en esta spec 005; existe desde la spec 006 (RF-7, RF-9 y RNF-3) y RF-21 quedó verificado en 006. Las rutas públicas de esta spec lo dejan público sin sesión; el service worker de la spec 006 no usa Cache Storage ni `caches`.

## Fuera de alcance

- Usuarios, roles, autoría, historial de ingresos o de sesiones.
- Persistir los intentos fallidos en la base o compartirlos entre procesos.
- Configurar la cantidad de proxies confiables o una cadena de proxies.
- HTTPS y publicación en internet (fuera de alcance); instalación PWA, manifest, íconos y service worker (spec 006).
- Cambiar la contraseña desde la interfaz; solo por variable de entorno al reiniciar o releer.
- Recuperación de contraseña, registro, doble factor o cierre de sesión remoto de todos los dispositivos desde la interfaz.

## Dependencias nuevas

- **Ninguna.** Se usa la biblioteca estándar (`hmac`, `hashlib`, `secrets`, `ipaddress`, `datetime`, `math`) más Flask, SQLAlchemy/SQLite y el frontend en JavaScript puro ya existentes.
