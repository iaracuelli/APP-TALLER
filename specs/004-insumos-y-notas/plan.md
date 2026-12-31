# Plan 004 · Insumos y notas

> Estado: aprobado. Tecnología y decisiones de implementación de la spec 004 (aprobada en `spec.md`).
> Sigue la arquitectura de las specs 001, 002 y 003: Flask + SQLite + frontend sin frameworks ni build; la lógica vive en `backend/services/` como funciones puras y las rutas solo orquestan.
>
> **Cambio de fotos aprobado (11/12/2026):** el cambio de esta spec y el de la 001, junto con `docs/design.md`, quedaron aprobados por QA. No agrega tareas acá: se implementa en **T24 y T25 de `specs/001-fichas-y-carpetas/tasks.md`**, porque el componente de fotos es compartido con prendas, conjuntos y variantes. En esta spec solo queda la verificación de notas dentro de T25 (RF-23, RF-26, RF-28, RF-30 y RF-33). No cambian el modelo, el backend, la compresión, el cupo de cinco ni el visor.

## Arquitectura

Se agregan **dos listas globales** (insumos y notas) con **tres tablas nuevas** y **dos servicios puros**. No se modifica ninguna tabla existente ni se migran datos: `create_all` crea lo que falta y deja intacto lo ya guardado.

```text
navegador → GET/POST/PATCH/DELETE /api/supplies → supplies.py (puro) → supply
          → GET/POST/PATCH/DELETE /api/notes   → notes.py (puro)    → note + note_photo
```

```text
backend/
  models.py                     # NUEVO: Supply, Note, NotePhoto (sin tocar Photo)
  services/supplies.py          # NUEVO: limpieza, validación, orden y conteo de comprados
  services/notes.py             # NUEVO: título/texto, cupo de 5, orden de notas y fotos
  services/errors.py            # errores de insumos y notas, en español
  services/images.py            # SIN CAMBIOS: se reutiliza compress() y el guardado atómico
  services/photos.py            # SIN CAMBIOS: se reutiliza MAX_PHOTOS = 5
  app.py                        # NUEVAS rutas de insumos, notas y fotos de nota
  tests/test_supplies.py        # NUEVO: servicio puro
  tests/test_notes.py           # NUEVO: servicio puro
  tests/test_supplies_notes_model.py  # NUEVO: tablas, claves y no migración
  tests/test_supplies_api.py    # NUEVO: contrato de insumos
  tests/test_notes_api.py       # NUEVO: contrato de notas
  tests/test_note_photos_api.py # NUEVO: fotos de nota, compresión y errores
  tests/test_notes_independence.py  # NUEVO: RF-39, RF-40, RF-41 y RNF-4
frontend/
  index.html                    # hojas de alta de insumo y de nota; hojas de edición de insumo y de nota; entrada de fotos de nota
  js/api.js                     # cliente de insumos, notas y fotos de nota
  js/router.js                  # #/insumos, #/notas y #/notas/<id>
  js/views/supplies.js          # NUEVO: lista, alta, edición, tilde, borrar y limpiar comprados
  js/views/notes.js             # NUEVO: lista, alta, edición, detalle, fotos y borrado
  js/ui.js                      # íconos nuevos y estado activo de cuatro secciones
  js/photo-viewer.js            # SIN CAMBIOS: se reutiliza con las fotos de la nota
  css/styles.css                # filas de insumo, checkbox, lista/detalle de nota, hojas de edición y barra de 4
docs/design.md                  # Insumos, Notas, edición de las dos y barra inferior final
```

**Qué no cambia:** las rutas de marcas, carpetas, prendas, conjuntos, stock, archivo y búsqueda; el CHECK de `foto`; los conteos de fotos de la spec 001; el modelo de marcas, carpetas, prendas, variantes y talles; y `docs/constitution.md`.

## Modelo de datos

### Tablas nuevas

| Tabla | Campos | Reglas |
| --- | --- | --- |
| `supply` | `id`, `name` texto 80, `quantity` texto 40, `bought` booleano, `position` entero | `name` y `quantity` se guardan recortados y tal cual se escribieron; `bought` arranca en falso; `position` es el orden de alta y no cambia al tildar (RF-1, RF-3, RF-6, RF-43) |
| `note` | `id`, `title` texto 80, `text` texto, `created_at` fecha/hora | `title` obligatorio; `text` opcional, por defecto vacío; `created_at` se asigna al crear y solo se usa para ordenar (RF-16, RF-18, RF-20, RF-44) |
| `note_photo` | `id`, `note_id` FK a `note`, `filename` único, `position` entero | una foto pertenece a una nota y a nada más; `position` es el orden de alta dentro de la nota (RF-16, RF-27, RF-29) |

- `supply.position` y `note_photo.position` empiezan en 1 y tienen `CHECK (position >= 1)`. No se renumera al borrar: los huecos no importan porque el orden se lee por `position` y, si empatan, por `id`.
- `note_photo.filename` es único, como `foto.filename`; el archivo vive en `uploads/` y la fila solo guarda el nombre.
- `note.text` es `Text` sin límite en la base: el máximo de 2000 lo impone el servicio (RF-20, RF-22); así una fila vieja o una importación futura no queda truncada en silencio.
- No hay columnas de autor, usuario ni historial en ninguna de las tres tablas (RF-42).

### Fotos de nota sin tocar `foto`

**Decisión: una tabla propia, `note_photo`, con `note_id`, `filename` y `position`. No se agrega un dueño nuevo a `foto`, no se cambia su `CHECK` de un solo dueño y no se migra ninguna foto existente.**

Por qué:

- `foto` exige exactamente un dueño prenda o variante (`ck_foto_un_dueno`). Agregar `note_id` obligaría a cambiar el CHECK y a tocar una tabla con datos reales, justo lo que la spec 001 no necesita.
- Una foto de nota no comparte el cupo de cinco de una prenda ni los conteos de fotos de marca, carpeta y prenda. Con una tabla separada eso se cumple por construcción: las consultas de la 001 (`_photos_for_garments`, `_photos_for_variants`, `_brand_counts`, `_delete_garments`) no la ven y no hay que modificarlas (RF-16, RF-40, RF-41).
- Borrar una prenda, una variante, una marca o una carpeta no puede arrastrar fotos de nota porque no hay FK entre esas tablas y `note_photo`. Al revés tampoco: borrar una nota no toca prendas.
- El costo es una tabla y tres consultas nuevas, no un cambio de modelo existente.

### Borrado de archivos

- Al borrar una nota o una foto se pide confirmación primero (RF-24, RF-26). Confirmado, se borran las filas de `note_photo` y/o `note` y se hace `commit`; **recién después** se eliminan los archivos de `uploads/`.
- Si un archivo no se puede borrar, la nota igual queda eliminada y la respuesta informa el nombre en `photo_file_errors`, igual que el patrón de la 001. Nunca se borra un archivo antes de confirmar ni se deja una fila apuntando a un archivo que ya no existe.
- Al crear o agregar una foto se escribe primero el archivo con `images.compress` (temporal + `os.replace`) y después la fila. Si el `commit` falla, se borra el archivo nuevo; si la compresión falla, no queda archivo parcial.
- Se guarda **solo** la copia comprimida de hasta 1600 px que produce `images.compress`; no se guarda el original, no se generan miniaturas y la miniatura de la lista y el visor usan el mismo `url` (RNF-4).

## Servicios puros

Sin Flask ni SQLAlchemy. Reciben valores y diccionarios en memoria y devuelven datos limpios o un `errors.Error`.

### `supplies.py`

| Función | Qué hace | RF |
| --- | --- | --- |
| `normalize(raw_name, raw_quantity)` | recorta ambos; exige nombre y cantidad; acepta hasta 80 y 40 caracteres; no controla repetidos; devuelve `(name, quantity)` o error. La edición lo reutiliza tal cual (RF-46 a RF-50) | RF-4 a RF-9, RF-46 a RF-50 |
| `sort_supplies(rows)` | pendientes primero y, dentro de cada grupo, por `position` y `id` ascendentes | RF-43 |
| `bought_count(rows)` / `pending_count(rows)` | cuentan comprados y pendientes para el aviso y la acción | RF-13, RF-14 |
| `next_position(rows)` | `max(position) + 1`, o 1 si la lista está vacía | RF-3, RF-43 |

No hay `validate_unique`: dos insumos pueden llamarse igual con la misma o distinta cantidad (RF-9).

### `notes.py`

| Función | Qué hace | RF |
| --- | --- | --- |
| `normalize(raw_title, raw_text)` | recorta; título obligatorio de hasta 80; texto opcional de hasta 2000 contando cada salto de línea; normaliza los finales de línea que envía el navegador a un salto simple; devuelve `(title, text)` o error. La edición lo reutiliza tal cual (RF-53 a RF-56) | RF-18 a RF-22, RF-52 a RF-56 |
| `can_add_photo(photo_count)` | `photo_count < 5`, con `photos.MAX_PHOTOS` como única fuente del cupo | RF-27, RF-28 |
| `next_photo_position(photos)` | `max(position) + 1`, o 1 si la nota no tiene fotos | RF-27 |
| `sort_photos(photos)` / `first_photo(photos)` | orden de alta por `position` y `id`; la primera es la miniatura y la primera del visor | RF-17, RF-27, RF-35 |
| `sort_notes(notes)` | `created_at` descendente y, si empatan, `id` descendente: la última creada primero | RF-44 |
| `photo_count(photos)` | cuenta de fotos para el aviso de borrado | RF-24 |

El título repetido no se controla (RF-9). `created_at` se incluye en la respuesta solo para ordenar; la interfaz no muestra fecha, autor ni historial (RF-42).

## Contrato de la API

Todos los errores usan `{"error": {"code", "message"}}`, con mensaje en español y HTTP 400, 404 o 409. Las listas son globales: no reciben marca, carpeta ni prenda.

### Insumos

| Método y ruta | Para |
| --- | --- |
| `GET /api/supplies` | lista ordenada y `counts: {pending, bought}` (RF-2, RF-14, RF-43) |
| `POST /api/supplies` | alta con `{name, quantity}`; responde 201 con el insumo y `bought: false` (RF-3 a RF-9) |
| `PATCH /api/supplies/<id>` | edición y tilde, sin confirmación: `{name, quantity}` o `{bought: true|false}`, o los tres; conserva `position` y el campo que no venga (RF-10, RF-11, RF-45 a RF-51) |
| `DELETE /api/supplies/<id>?confirm=true` | borra de a uno; sin `confirm` responde 409 y no borra (RF-12) |
| `GET /api/supplies/clear-preview` | `{counts: {bought}}` para el aviso (RF-13, RF-14) |
| `DELETE /api/supplies/bought?confirm=true` | borra solo los comprados; sin `confirm` responde 409 con `counts.bought` y no borra (RF-13) |

Respuesta de la lista:

```json
{
  "supplies": [
    { "id": 1, "name": "Elástico", "quantity": "2 metros", "bought": false },
    { "id": 2, "name": "Botones", "quantity": "3 botones", "bought": true }
  ],
  "counts": { "pending": 1, "bought": 1 }
}
```

- `PATCH /api/supplies/<id>` acepta `name`, `quantity` y `bought` en el mismo cuerpo; los tres son opcionales, pero si viene `name` o `quantity` se validan los dos juntos con `supplies.normalize` —las mismas reglas y los mismos errores del alta (RF-46 a RF-50)— y solo se guarda si la pareja es válida: un error no deja el nombre nuevo con la cantidad vieja ni al revés. La edición no pide confirmación, no cambia `bought` ni `position` y devuelve el insumo con sus valores finales (RF-45, RF-51, RF-59).
- `name` y `quantity` editados se recortan antes de contar y guardar y la cantidad se conserva tal como se escribió, sin interpretarla como número (RF-48). Los repetidos se aceptan también al editar (RF-9).
- `bought` debe ser booleano; otro valor se rechaza con `SUPPLY_INVALID_BOUGHT`.
- Un insumo inexistente responde 404 `SUPPLY_NOT_FOUND` tanto al editar como al tildar.
- Borrar un insumo no toca stock, conteos de prendas, marcas ni carpetas (RF-40).

### Notas y fotos

| Método y ruta | Para |
| --- | --- |
| `GET /api/notes` | lista ordenada por alta descendente; cada nota trae `photo_count` y `photo` (la primera) o `null` (RF-17, RF-44) |
| `GET /api/notes/<id>` | nota completa con `title`, `text`, `created_at` y `photos` ordenadas (RF-23) |
| `PATCH /api/notes/<id>` | edición de `{title, text}` con `notes.normalize`; no toca fotos, `created_at` ni el orden, y no pide confirmación (RF-52 a RF-58) |
| `POST /api/notes` | multipart `title`, `text` y `file` repetido (0 a 5); responde 201 con la nota y `photo_errors` (RF-18, RF-31, RF-32) |
| `GET /api/notes/<id>/deletion-preview` | `{counts: {photos}}` para el aviso (RF-24) |
| `DELETE /api/notes/<id>?confirm=true` | borra la nota, su texto y sus fotos; sin `confirm` responde 409 con `counts.photos` (RF-24) |
| `POST /api/notes/<id>/photos` | multipart con una `file`; rechaza la sexta con 409; comprime y guarda (RF-27 a RF-29, RF-31, RF-32) |
| `DELETE /api/notes/<id>/photos/<photo_id>?confirm=true` | quita una foto con confirmación, libera cupo y conserva el orden del resto (RF-26) |

Respuesta de la lista:

```json
{
  "notes": [
    {
      "id": 4,
      "title": "Proveedor de encaje",
      "photo_count": 2,
      "photo": { "id": 9, "filename": "abc.jpg", "position": 1, "url": "/uploads/abc.jpg" }
    }
  ]
}
```

Respuesta del detalle:

```json
{
  "note": {
    "id": 4,
    "title": "Proveedor de encaje",
    "text": "Preguntar por el ancho de 3 cm.\nPedir muestra.",
    "created_at": "2026-12-08T10:00:00+00:00",
    "photos": [
      { "id": 9, "filename": "abc.jpg", "position": 1, "url": "/uploads/abc.jpg" }
    ]
  }
}
```

Decisiones del contrato:

- **El alta de nota siempre es multipart**, lleve fotos o no: un solo camino para el frontend y para los tests; `title` y `text` se leen de `request.form`.
- **La nota se crea antes de procesar las fotos.** Si una foto no es imagen o la subida se corta, la nota queda creada con el título y el texto ya escritos, se guardan las fotos válidas y la respuesta trae `photo_errors` con el motivo. El reintento se hace desde la nota creada, con `POST /api/notes/<id>/photos` (RF-31, RF-32).
- **Más de cinco archivos en el alta:** se guardan los primeros cinco válidos y se informa el sexto con el mensaje «el máximo es cinco»; no se pierde la nota ni lo escrito. La sexta foto de una nota ya creada se rechaza con 409 (RF-28).
- **Cada foto se confirma por separado.** Si falla una, las anteriores quedan y la respuesta sigue siendo 201 con la nota; el error de esa foto va en `photo_errors`. Así una subida cortada no obliga a reescribir el título ni el texto.
- **La edición de una nota es `PATCH /api/notes/<id>` con JSON `{title, text}`.** Pasa por `notes.normalize`, así que recorta, exige el título, acepta el texto vacío, cuenta cada salto como un carácter, normaliza los finales de línea a un salto simple y da los mismos errores del alta (RF-53 a RF-56). Solo escribe `title` y `text`: no toca `created_at` (la nota no se mueve, RF-57), no toca `note_photo` ni sus archivos, y responde con la nota completa igual que el detalle. Sin confirmación, sin autor y sin historial (RF-52, RF-58, RF-59). Un id inexistente responde 404 `NOTE_NOT_FOUND`.
- **No hay reemplazo de foto ni `PUT` de foto.** Para cambiar una foto se quita y se agrega, y la edición de la nota nunca la ofrece (RF-33, RF-58).
- **`photo` de la lista es la primera foto del orden de alta**; no se guarda una miniatura aparte (RF-17, RNF-4).
- **La lista de notas no trae todas las fotos.** Trae la primera y el conteo, con dos consultas fijas (notas y fotos de esas notas), sin N+1.
- **La respuesta no incluye autor, usuario ni historial.** `created_at` es solo para ordenar (RF-42).

### Errores nuevos

| Situación | Código | HTTP |
| --- | --- | --- |
| Nombre de insumo vacío | `SUPPLY_NAME_REQUIRED` | 400 |
| Cantidad de insumo vacía | `SUPPLY_QUANTITY_REQUIRED` | 400 |
| Nombre de insumo de 81 o más | `SUPPLY_NAME_TOO_LONG` | 400 |
| Cantidad de insumo de 41 o más | `SUPPLY_QUANTITY_TOO_LONG` | 400 |
| `bought` que no es booleano | `SUPPLY_INVALID_BOUGHT` | 400 |
| Insumo inexistente | `SUPPLY_NOT_FOUND` | 404 |
| Título de nota vacío | `NOTE_TITLE_REQUIRED` | 400 |
| Título de nota de 81 o más | `NOTE_TITLE_TOO_LONG` | 400 |
| Texto de nota de 2001 o más | `NOTE_TEXT_TOO_LONG` | 400 |
| Nota inexistente | `NOTE_NOT_FOUND` | 404 |
| Foto que no pertenece a la nota | `NOTE_PHOTO_NOT_FOUND` | 404 |
| Falta confirmación de borrado | `CONFIRMATION_REQUIRED` | 409 |
| Sexta foto | `PHOTO_LIMIT` («el máximo es cinco») | 409 |
| Archivo que no es imagen | `INVALID_IMAGE` | 400 |
| Falta el archivo | `PHOTO_REQUIRED` | 400 |

Los mensajes de máximo siguen el texto de la spec: «el máximo es 80 caracteres», «el máximo es 40 caracteres» y «el máximo es 2000 caracteres». La edición reutiliza esos mismos códigos y mensajes —no agrega ninguno nuevo—: los de insumo al editar nombre o cantidad y los de nota al editar título o texto (RF-46 a RF-50, RF-53 a RF-56).

## Frontend

Sigue `docs/design.md` (390 px, paleta, filas de 64 px, áreas táctiles de 44 px, botones principales de 48 px, textos en español). No se agrega caché nueva: Insumos y Notas piden su lista al abrir y después de cada cambio, así una nota o un insumo guardado se ve de inmediato.

### Insumos (`#/insumos`)

- Lista con los pendientes primero y los comprados después, en el orden que devuelve la API; cada fila muestra nombre, cantidad tal como se escribió y una tilde de «comprado» de al menos 44 px (RF-2, RF-6, RF-43).
- Tildar y destildar no pide confirmación; la fila se mueve de grupo y la lista se vuelve a pedir para conservar el orden (RF-10, RF-11).
- Alta en una **hoja que sube**: nombre (máximo 80) y cantidad (máximo 40); los dos obligatorios; los errores se muestran en la hoja (RF-3 a RF-8).
- Edición desde **«Editar» en el menú de acciones de la fila**, el mismo que borra: abre una hoja con el nombre y la cantidad **ya escritos**, con los mismos campos, límites y mensajes que el alta; al confirmar guarda sin pedir confirmación y la fila no cambia de grupo ni de lugar (RF-45 a RF-51, RF-59, RF-60). Cerrar la hoja sin confirmar no guarda nada (RF-60).
- **Borrar** de a uno desde el menú de acciones de la fila, con el diálogo de confirmación de `ui.confirmAction` (RF-12).
- «Limpiar comprados» aparece solo con al menos un comprado; antes de borrar pide la vista previa y el diálogo dice cuántos se eliminan; al confirmar se recarga la lista (RF-13, RF-14).
- Sin insumos: estado vacío «Todavía no hay insumos» con la acción de agregar; sin comprados no se muestra el grupo de comprados vacío (RF-14, RF-15).

### Notas (`#/notas` y `#/notas/<id>`)

- Lista con el título y, si tiene, la miniatura de la primera foto en el orden de alta; una nota sin fotos se ve solo con su título, sin placeholder (RF-17).
- Alta en una hoja: título (80, obligatorio), texto (2000, opcional, con saltos de línea) y hasta cinco fotos. En el celular se ofrecen **«Sacar foto»** (input con `capture="environment"`) y **«Elegir de la galería»** (input sin `capture`, `multiple`), cada uno con su botón de 44 px; la hoja muestra cuántas fotos se eligieron y no deja elegir más de cinco. Cuando las fotos elegidas llegan a cinco, los dos botones dejan de ofrecerse (RF-18, RF-23, RF-28, RF-30).
- Si al crear la nota una foto falla, la nota se crea igual, se cierran la hoja y se abre la nota creada con un aviso del motivo; el título y el texto no se pierden y la foto se reintenta desde el detalle (RF-31, RF-32).
- Detalle: título, texto completo con `white-space: pre-wrap` solo si hay texto, y tira de fotos solo si hay fotos. **Cada foto ya subida muestra solo «Eliminar»**, con confirmación; el área de agregar tiene **una sola vez** «Sacar foto» y «Elegir de la galería» y se ve siempre que haya menos de cinco, haya o no tira; con cinco no se ofrece (RF-23, RF-26, RF-27, RF-28, RF-33).
- **«Editar» en el detalle** abre una hoja con el título y el texto **ya escritos** (mismos límites y mensajes que el alta); al confirmar guarda sin pedir confirmación y vuelve al detalle con el título y el texto nuevos, sin tocar fotos, miniatura ni lugar en la lista (RF-52, RF-57 a RF-60). La hoja de edición no ofrece fotos ni reemplazar una: las fotos se siguen agregando y quitando una por una desde el detalle (RF-58). Cerrar sin confirmar no guarda nada (RF-60).
- Tocar una foto abre el **visor existente** (`photo-viewer.js`) con la lista de fotos de la nota y el índice tocado; «Cerrar» vuelve a la nota, anterior y siguiente recorren las fotos sin cerrarlo y el zoom de dos dedos no cambia (RF-34 a RF-37).
- Quitar una foto pide confirmación, conserva el resto en su orden y libera el cupo; si era la última, la nota queda sin tira pero con el área de agregar (RF-26).
- Borrar la nota pide la vista previa, informa cuántas fotos se pierden y, al confirmar, vuelve a la lista (RF-24).
- Sin notas: estado vacío «Todavía no hay notas» con la acción de agregar (RF-25).
- Ninguna pantalla muestra autor, fecha de creación, fecha de modificación ni historial; no hay acciones de reemplazar foto (RF-33, RF-42, RF-59).

### Barra inferior

- Cuatro secciones: **Inicio**, **Marcas**, **Insumos** y **Notas**, con ícono de línea y texto; la activa se marca con color y `aria-current="page"` (RF-38).
- La barra se ve en Inicio, Marcas, una marca, una carpeta, la ficha de una prenda o conjunto, Insumos, la lista de Notas, una nota y Archivadas. Marcas, una marca, una carpeta, la ficha y Archivadas marcan **Marcas**; una nota marca **Notas** (RF-38).
- El visor de fotos, las hojas de alta y los diálogos no muestran la barra. Se resuelve con una clase en `body` que `ui.js` activa al abrir cualquier `dialog` y desactiva al cerrarlo; el visor también es un `dialog`, así que queda cubierto sin tocar `photo-viewer.js` (RF-38).
- `docs/design.md` se actualiza con las pantallas de Insumos y Notas y con la barra final de cuatro secciones (T4) y, **antes de implementar la edición (T5)**, con: Insumos con «Editar» en el menú de la fila y su hoja de edición (nombre y cantidad precargados); Notas con «Editar» en el detalle y su hoja de edición (título y texto precargados); y la aclaración de que se conserva que no hay reemplazo de foto ni autor, fecha de modificación o historial. La guía se corrigió antes de implementar T5, porque la spec manda (RF-45 a RF-60).

## Riesgos y decisiones de implementación

- **Archivos huérfanos al borrar.** Se borra la fila y se confirma el `commit` antes de tocar `uploads/`; si el archivo no se puede borrar, queda huérfano pero la base no apunta a un archivo inexistente. La respuesta informa `photo_file_errors` y el test cubre el camino normal y el archivo ya ausente. Nunca se borra el archivo antes de confirmar la baja.
- **Subida cortada.** `images.compress` escribe un temporal y lo renombra al terminar; si falla, borra el temporal. Un archivo inválido o cortado no deja foto parcial, no crea fila y se puede reintentar. Se prueba contando los archivos de `uploads/` antes y después.
- **Cupo de cinco.** El cupo se controla con `notes.MAX_PHOTOS` (el mismo 5 de `photos.py`) en el servicio y en la ruta antes de comprimir; no hay un CHECK cruzado entre filas en SQLite. Con un solo dispositivo alcanza; la sexta foto se rechaza con 409 y no se guarda.
- **Orden de fotos y notas.** Las fotos se ordenan por `position` y `id`; quitar una del medio no renumera y no cambia el orden de las otras. Las notas se ordenan por `created_at` y, si empatan, por `id` descendente; agregar o quitar fotos no toca `created_at`, así que la nota no se mueve (RF-27, RF-44).
- **Editar no mueve nada.** Los `PATCH` escriben solo los campos que vienen: el insumo conserva su `bought` y su `position` y la nota conserva `created_at` y sus `note_photo` con el orden de alta. Ninguna edición pide confirmación ni deja autor o historial; los tests comparan el orden de la lista, la tilde, las fotos y `created_at` antes y después de editar (RF-51, RF-57, RF-59).
- **Dos listas globales sin marca.** `supply`, `note` y `note_photo` no tienen FK a marca, carpeta ni prenda; las pruebas de RF-40 y RF-41 confirman que borrar o archivar prendas, variantes, marcas y carpetas no las toca.
- **Fotos de nota fuera de los conteos de la 001.** Al vivir en `note_photo`, `_photos_for_garments`, `_photos_for_variants`, `_brand_counts` y `_delete_garments` no las ven. El test de RF-16 crea una prenda con cinco fotos y una nota con cinco: la sexta de la prenda sigue rechazándose y los conteos de la marca solo suman las de la prenda.
- **No tocar búsqueda ni stock.** `search.py`, `stock.py` y sus rutas quedan igual. Los tests de RF-39 y RF-40 buscan una palabra que está en un insumo y en una nota y comprueban que Inicio no cambia; cargar insumos y notas no altera totales ni etiquetas.
- **Barra inferior y tests existentes.** No hay test de pytest que dependa de dos ítems; igual se revisa el frontend antes de cambiar la barra. `setShell` sigue siendo el único lugar que marca la sección activa.
- **Texto con saltos de línea.** Los finales de línea que envía el navegador se normalizan a un salto simple (`\r\n` y `\r` → `\n`) antes de recortar y contar; el largo se cuenta en Python después de recortar, con cada `\n` como un carácter, y no se recorta el texto por dentro. La interfaz usa `pre-wrap` para mostrarlo completo (RF-20, RF-54).
- **`created_at` y zona horaria.** Se asigna al crear con hora UTC y se devuelve en ISO 8601; para ordenar alcanza y no se muestra en pantalla. Si dos notas se crean en el mismo instante, el `id` descendente decide.
- **Nombres repetidos.** No se agrega unicidad a `supply.name` ni a `note.title`; dos «Elástico» y dos notas con el mismo título son filas distintas (RF-9).
- **Borrado de nota con fotos.** La vista previa cuenta las fotos, el `DELETE` sin confirmar responde 409 con el mismo conteo y no borra nada; confirmado, se borran filas y archivos. Una nota sin fotos también pide confirmación.
- **Foto que no pertenece a la nota.** `DELETE /api/notes/<id>/photos/<photo_id>` valida la pareja; una foto de otra nota responde 404 y no se borra.
- **Cinco fotos en una nota.** Con cinco fotos ya subidas el área de agregar no se ofrece, y en el alta los dos botones se ocultan al llegar a cinco; ocultarlos deja la selección sin forma de corregirla sin cerrar la hoja, y se rehace abriéndola de nuevo. No se agrega un botón de quitar en el alta (RF-23, RF-28).
- **Nota sin fotos.** No muestra tira ni placeholder, pero sí el área de agregar; al quitar la última foto vuelve a ese estado. Es el caso que más se rompe al tocar la tira y se verifica a 390 px en T25 (RF-23, RF-26).
- **Test de contrato de fotos.** `backend/tests/test_frontend_photo_inputs.py` sigue exigiendo dos inputs por contexto de agregar (`photo-add`, `set-create`, `variant-create`, `variant-edit`, `note-create`, `note-add`) y, desde T24, que no exista `photo-replace` ni `replacePhoto`. La 004 no lo duplica: su verificación de notas es manual dentro de T25 (RF-30).
- **Sin reemplazo de foto.** No hay `PUT` de foto de nota ni acción de reemplazo; la edición de la nota no toca las fotos. Si la interfaz de una nota mostrara dos botones de foto por tarjeta, sería un desvío de T25, no un requisito nuevo (RF-33, RF-58).

## Fuera de alcance

La edición de insumos y notas está **dentro** del alcance (RF-45 a RF-60) y se implementa en T5 con las mismas validaciones del alta: corregir ya no se resuelve borrando y volviendo a crear. Lo que sigue fuera de alcance es:

- Editar, recortar, girar o reemplazar las fotos de una nota: la edición solo cambia el título y el texto (RF-58).
- Asociar insumos o notas a una marca, carpeta o prenda.
- Buscar, filtrar u ordenar a mano insumos o notas; solo el orden de RF-43 y RF-44.
- Archivar insumos o notas, papelera, historial, autor, fecha de compra, recordatorios, costos, proveedores, stock de insumos, exportación o compartir.
- Cambios en la búsqueda, el stock, las etiquetas de la 002, las pantallas de marca/carpeta/Archivadas o el modelo de `foto`.
- Instalación como app (spec 006); uso compartido entre dos celulares queda fuera de alcance (spec posterior).

## Dependencia nueva

- **Ninguna.** Todo se resuelve con Flask, SQLAlchemy/SQLite, Pillow (ya usado por `images.py`) y JavaScript puro.
