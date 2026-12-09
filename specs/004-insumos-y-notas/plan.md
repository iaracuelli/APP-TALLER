# Plan 004 · Insumos y notas

> Estado: aprobado. Tecnología y decisiones de implementación de la spec 004 (aprobada en `spec.md`).
> Sigue la arquitectura de las specs 001, 002 y 003: Flask + SQLite + frontend sin frameworks ni build; la lógica vive en `backend/services/` como funciones puras y las rutas solo orquestan.

## Arquitectura

Se agregan **dos listas globales** (insumos y notas) con **tres tablas nuevas** y **dos servicios puros**. No se modifica ninguna tabla existente ni se migran datos: `create_all` crea lo que falta y deja intacto lo ya guardado.

```text
navegador → GET/POST/PATCH/DELETE /api/supplies → supplies.py (puro) → supply
          → GET/POST/DELETE /api/notes      → notes.py (puro)    → note + note_photo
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
  index.html                    # hojas de alta de insumo y de nota; entrada de fotos de nota
  js/api.js                     # cliente de insumos, notas y fotos de nota
  js/router.js                  # #/insumos, #/notas y #/notas/<id>
  js/views/supplies.js          # NUEVO: lista, alta, tilde, borrar y limpiar comprados
  js/views/notes.js             # NUEVO: lista, alta, detalle, fotos y borrado
  js/ui.js                      # íconos nuevos y estado activo de cuatro secciones
  js/photo-viewer.js            # SIN CAMBIOS: se reutiliza con las fotos de la nota
  css/styles.css                # filas de insumo, checkbox, lista/detalle de nota y barra de 4
docs/design.md                  # Insumos, Notas y barra inferior final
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
| `normalize(raw_name, raw_quantity)` | recorta ambos; exige nombre y cantidad; acepta hasta 80 y 40 caracteres; no controla repetidos; devuelve `(name, quantity)` o error | RF-4 a RF-9 |
| `sort_supplies(rows)` | pendientes primero y, dentro de cada grupo, por `position` y `id` ascendentes | RF-43 |
| `bought_count(rows)` / `pending_count(rows)` | cuentan comprados y pendientes para el aviso y la acción | RF-13, RF-14 |
| `next_position(rows)` | `max(position) + 1`, o 1 si la lista está vacía | RF-3, RF-43 |

No hay `validate_unique`: dos insumos pueden llamarse igual con la misma o distinta cantidad (RF-9).

### `notes.py`

| Función | Qué hace | RF |
| --- | --- | --- |
| `normalize(raw_title, raw_text)` | recorta; título obligatorio de hasta 80; texto opcional de hasta 2000 contando cada salto de línea; devuelve `(title, text)` o error | RF-18 a RF-22 |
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
| `PATCH /api/supplies/<id>` | solo `{bought: true|false}`, sin confirmación; conserva nombre, cantidad y `position` (RF-10, RF-11) |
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

- `PATCH` ignora cualquier campo que no sea `bought`: no existe forma de editar nombre ni cantidad (fuera de alcance).
- `bought` debe ser booleano; otro valor se rechaza con `SUPPLY_INVALID_BOUGHT`.
- Borrar un insumo no toca stock, conteos de prendas, marcas ni carpetas (RF-40).

### Notas y fotos

| Método y ruta | Para |
| --- | --- |
| `GET /api/notes` | lista ordenada por alta descendente; cada nota trae `photo_count` y `photo` (la primera) o `null` (RF-17, RF-44) |
| `GET /api/notes/<id>` | nota completa con `title`, `text`, `created_at` y `photos` ordenadas (RF-23) |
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
- **No hay reemplazo ni edición.** No existen `PUT` de foto ni `PATCH` de nota; para cambiar una foto se quita y se agrega, y para cambiar el título o el texto se borra la nota (RF-33, fuera de alcance).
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

Los mensajes de máximo siguen el texto de la spec: «el máximo es 80 caracteres», «el máximo es 40 caracteres» y «el máximo es 2000 caracteres».

## Frontend

Sigue `docs/design.md` (390 px, paleta, filas de 64 px, áreas táctiles de 44 px, botones principales de 48 px, textos en español). No se agrega caché nueva: Insumos y Notas piden su lista al abrir y después de cada cambio, así una nota o un insumo guardado se ve de inmediato.

### Insumos (`#/insumos`)

- Lista con los pendientes primero y los comprados después, en el orden que devuelve la API; cada fila muestra nombre, cantidad tal como se escribió y una tilde de «comprado» de al menos 44 px (RF-2, RF-6, RF-43).
- Tildar y destildar no pide confirmación; la fila se mueve de grupo y la lista se vuelve a pedir para conservar el orden (RF-10, RF-11).
- Alta en una **hoja que sube**: nombre (máximo 80) y cantidad (máximo 40); los dos obligatorios; los errores se muestran en la hoja (RF-3 a RF-8).
- Borrar de a uno desde el menú de acciones de la fila, con el diálogo de confirmación de `ui.confirmAction` (RF-12).
- «Limpiar comprados» aparece solo con al menos un comprado; antes de borrar pide la vista previa y el diálogo dice cuántos se eliminan; al confirmar se recarga la lista (RF-13, RF-14).
- Sin insumos: estado vacío «Todavía no hay insumos» con la acción de agregar; sin comprados no se muestra el grupo de comprados vacío (RF-14, RF-15).

### Notas (`#/notas` y `#/notas/<id>`)

- Lista con el título y, si tiene, la miniatura de la primera foto en el orden de alta; una nota sin fotos se ve solo con su título, sin placeholder (RF-17).
- Alta en una hoja: título (80, obligatorio), texto (2000, opcional, con saltos de línea) y hasta cinco fotos con `accept="image/*"`, que en el celular abre cámara o galería. La hoja muestra cuántas fotos se eligieron y no deja elegir más de cinco (RF-18, RF-30).
- Si al crear la nota una foto falla, la nota se crea igual, se cierran la hoja y se abre la nota creada con un aviso del motivo; el título y el texto no se pierden y la foto se reintenta desde el detalle (RF-31, RF-32).
- Detalle: título, texto completo con `white-space: pre-wrap` solo si hay texto, y tira de fotos solo si hay fotos. La acción «Agregar foto» se ve siempre que haya menos de cinco, aunque no haya tira; con cinco no se ofrece (RF-23, RF-27, RF-33).
- Tocar una foto abre el **visor existente** (`photo-viewer.js`) con la lista de fotos de la nota y el índice tocado; «Cerrar» vuelve a la nota, anterior y siguiente recorren las fotos sin cerrarlo y el zoom de dos dedos no cambia (RF-34 a RF-37).
- Quitar una foto pide confirmación, conserva el resto en su orden y libera el cupo; si era la última, la nota queda sin tira pero con «Agregar foto» (RF-26).
- Borrar la nota pide la vista previa, informa cuántas fotos se pierden y, al confirmar, vuelve a la lista (RF-24).
- Sin notas: estado vacío «Todavía no hay notas» con la acción de agregar (RF-25).
- Ninguna pantalla muestra autor, fecha de creación ni historial; no hay acciones de editar título/texto ni de reemplazar foto (RF-33, RF-42).

### Barra inferior

- Cuatro secciones: **Inicio**, **Marcas**, **Insumos** y **Notas**, con ícono de línea y texto; la activa se marca con color y `aria-current="page"` (RF-38).
- La barra se ve en Inicio, Marcas, una marca, una carpeta, la ficha de una prenda o conjunto, Insumos, la lista de Notas, una nota y Archivadas. Marcas, una marca, una carpeta, la ficha y Archivadas marcan **Marcas**; una nota marca **Notas** (RF-38).
- El visor de fotos, las hojas de alta y los diálogos no muestran la barra. Se resuelve con una clase en `body` que `ui.js` activa al abrir cualquier `dialog` y desactiva al cerrarlo; el visor también es un `dialog`, así que queda cubierto sin tocar `photo-viewer.js` (RF-38).
- `docs/design.md` se actualiza con las pantallas de Insumos y Notas y con la barra final de cuatro secciones.

## Riesgos y decisiones de implementación

- **Archivos huérfanos al borrar.** Se borra la fila y se confirma el `commit` antes de tocar `uploads/`; si el archivo no se puede borrar, queda huérfano pero la base no apunta a un archivo inexistente. La respuesta informa `photo_file_errors` y el test cubre el camino normal y el archivo ya ausente. Nunca se borra el archivo antes de confirmar la baja.
- **Subida cortada.** `images.compress` escribe un temporal y lo renombra al terminar; si falla, borra el temporal. Un archivo inválido o cortado no deja foto parcial, no crea fila y se puede reintentar. Se prueba contando los archivos de `uploads/` antes y después.
- **Cupo de cinco.** El cupo se controla con `notes.MAX_PHOTOS` (el mismo 5 de `photos.py`) en el servicio y en la ruta antes de comprimir; no hay un CHECK cruzado entre filas en SQLite. Con un solo dispositivo alcanza; la sexta foto se rechaza con 409 y no se guarda.
- **Orden de fotos y notas.** Las fotos se ordenan por `position` y `id`; quitar una del medio no renumera y no cambia el orden de las otras. Las notas se ordenan por `created_at` y, si empatan, por `id` descendente; agregar o quitar fotos no toca `created_at`, así que la nota no se mueve (RF-27, RF-44).
- **Dos listas globales sin marca.** `supply`, `note` y `note_photo` no tienen FK a marca, carpeta ni prenda; las pruebas de RF-40 y RF-41 confirman que borrar o archivar prendas, variantes, marcas y carpetas no las toca.
- **Fotos de nota fuera de los conteos de la 001.** Al vivir en `note_photo`, `_photos_for_garments`, `_photos_for_variants`, `_brand_counts` y `_delete_garments` no las ven. El test de RF-16 crea una prenda con cinco fotos y una nota con cinco: la sexta de la prenda sigue rechazándose y los conteos de la marca solo suman las de la prenda.
- **No tocar búsqueda ni stock.** `search.py`, `stock.py` y sus rutas quedan igual. Los tests de RF-39 y RF-40 buscan una palabra que está en un insumo y en una nota y comprueban que Inicio no cambia; cargar insumos y notas no altera totales ni etiquetas.
- **Barra inferior y tests existentes.** No hay test de pytest que dependa de dos ítems; igual se revisa el frontend antes de cambiar la barra. `setShell` sigue siendo el único lugar que marca la sección activa.
- **Texto con saltos de línea.** El largo se cuenta en Python después de recortar, con cada `\n` como un carácter; no se normalizan los saltos ni se recorta el texto por dentro. La interfaz usa `pre-wrap` para mostrarlo completo.
- **`created_at` y zona horaria.** Se asigna al crear con hora UTC y se devuelve en ISO 8601; para ordenar alcanza y no se muestra en pantalla. Si dos notas se crean en el mismo instante, el `id` descendente decide.
- **Nombres repetidos.** No se agrega unicidad a `supply.name` ni a `note.title`; dos «Elástico» y dos notas con el mismo título son filas distintas (RF-9).
- **Borrado de nota con fotos.** La vista previa cuenta las fotos, el `DELETE` sin confirmar responde 409 con el mismo conteo y no borra nada; confirmado, se borran filas y archivos. Una nota sin fotos también pide confirmación.
- **Foto que no pertenece a la nota.** `DELETE /api/notes/<id>/photos/<photo_id>` valida la pareja; una foto de otra nota responde 404 y no se borra.

## Fuera de alcance

- Editar el título o el texto de una nota creada, y editar un insumo (incluida su cantidad): para corregir se borra y se vuelve a crear.
- Asociar insumos o notas a una marca, carpeta o prenda.
- Buscar, filtrar u ordenar a mano insumos o notas; solo el orden de RF-43 y RF-44.
- Archivar insumos o notas, papelera, historial, autor, fecha de compra, recordatorios, costos, proveedores, stock de insumos, exportación o compartir.
- Reemplazar una foto de una nota en su lugar.
- Cambios en la búsqueda, el stock, las etiquetas de la 002, las pantallas de marca/carpeta/Archivadas o el modelo de `foto`.
- Instalación como app y uso compartido entre dos celulares (spec 005).

## Dependencia nueva

- **Ninguna.** Todo se resuelve con Flask, SQLAlchemy/SQLite, Pillow (ya usado por `images.py`) y JavaScript puro.
