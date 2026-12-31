# Plan 001 · Fichas de prendas y carpetas

> Estado: aprobado. Tecnología y decisiones de implementación de la spec 001 (aprobada en `spec.md`).
>
> **Cambios de campo (09/12/2026):** aprobados con `spec.md` y `docs/design.md`. Este plan agrega las tareas **T13, T14, T17 y T18**; **T15 y T16** (vista de lista o miniaturas y nuevo Inicio) se documentan en el plan de la 003 para no duplicar el mismo componente, y sus tareas viven en `specs/003-busqueda-y-filtros/tasks.md`.
>
> **Corrección de campo (10/12/2026):** agrega la tarea **T19**, solo de frontend, por el fallo de la foto de variante en el Android real (ver «Corrección de campo (10/12/2026): T19»). No toca backend, modelo de datos, compresión ni cupo de fotos.
>
> **Cambio de conjuntos aprobado (10/12/2026):** agrega las tareas **T20, T21 y T22** (backend, interfaz y verificación final) para las reglas de conjuntos aprobadas por QA. No agrega tablas ni columnas, no migra datos y no cambia el stock: el conjunto sigue sin filas propias en `stock` (ver «Cambio de conjuntos aprobado (10/12/2026): T20 a T22»).
>
> **Cambio de fotos y alta tolerante aprobado (11/12/2026):** agrega las tareas **T23, T24 y T25** (alta de conjunto tolerante a piezas ausentes, fotos de prendas y conjuntos, y fotos de variantes y notas con la verificación final). Solo frontend: no hay rutas, tablas, columnas ni migración nuevas, y no cambian la compresión, el cupo de cinco, el visor, el backend ni el modelo de datos (ver «Cambio de fotos y alta tolerante aprobado (11/12/2026): T23 a T25»).

## Arquitectura

Flask sirve el frontend estático y una API JSON. El frontend es una sola página con router por hash y vistas en JS puro; no hay build ni frameworks. Toda la lógica de negocio vive en `backend/services/` como funciones puras (reciben datos, devuelven datos o errores), y las rutas solo orquestan: leen la base, llaman al servicio, guardan.

Flujo de una petición: `navegador → ruta Flask (app.py) → función pura (services/) → SQLAlchemy (models.py) → SQLite`. Los servicios no importan Flask ni SQLAlchemy, así los tests los prueban sin levantar el servidor.

Estructura a crear:

```text
backend/
  app.py                 # create_app(), rutas de la API y ruta que sirve frontend/
  db.py                  # engine, session, crear tablas al arrancar
  models.py              # tablas SQLAlchemy
  config.py              # rutas de la base y de uploads/ (configurable para tests)
  services/
    names.py             # recorte, validación y clave de comparación de nombres
    tree.py              # árbol de carpetas: ruta, descendientes, ciclos, conteos
    sizes.py             # talles: normalizar, deduplicar, ordenar
    photos.py            # cupo de cinco y reglas de fotos de prenda/variante
    images.py            # compresión con Pillow y guardado atómico
    sets.py              # reglas de piezas de un conjunto
    errors.py            # códigos de error con mensaje en español
  tests/
    conftest.py          # app de test, base en memoria/archivo temporal, uploads/ temporal
    test_names.py  test_tree.py  test_sizes.py  test_photos.py  test_images.py
    test_sets.py   test_brands_api.py  test_folders_api.py  test_garments_api.py
    test_variants_api.py  test_sets_api.py  test_archive_api.py
frontend/
  index.html             # shell + plantillas de las vistas
  css/styles.css         # móvil primero, 390 px, botones de 44 px
  js/api.js              # fetch a la API, manejo de errores en español
  js/router.js           # rutas por hash
  js/ui.js               # helpers: mensajes, confirmaciones, estados vacíos
  js/photo-viewer.js     # visor de fotos a pantalla completa y zoom con dos dedos
  js/views/home.js  brands.js  folders.js  garment.js  sets.js  archived.js
requirements.txt         # flask, flask-sqlalchemy, pytest, pillow
pytest.ini               # testpaths = backend/tests
uploads/                 # fotos comprimidas (fuera de git)
```

## Modelo de datos

Sin autoría ni historial (RF-59): ninguna tabla guarda quién creó o editó.

| Tabla | Campos | Reglas |
| --- | --- | --- |
| `marca` | `id`, `name`, `name_key`, `type` (`propia`/`terceros`) | `type` no cambia (RF-1); `name_key` único (RF-3) |
| `carpeta` | `id`, `name`, `name_key`, `marca_id`, `parent_id` (auto-referencia, nulo = raíz de la marca) | unicidad por `parent_id`; en la raíz, por `marca_id` (RF-9, RF-13) |
| `prenda` | `id`, `name`, `name_key`, `kind` (`prenda`/`conjunto`), `description`, `fabric`, `carpeta_id`, `archived` (booleano), `size_mode` (`numeric`/`unique`, por defecto `numeric`) | `kind` fijo al crear (RF-37); una carpeta por prenda; nombre sin unicidad (RF-55); `size_mode` solo se usa en `kind = prenda` (RF-65) |
| `talle` | `id`, `prenda_id`, `value` (entero) | único por (`prenda_id`, `value`), solo en `kind = prenda` (RF-58) |
| `variante` | `id`, `prenda_id`, `name`, `name_key` | único por (`prenda_id`, `name_key`) (RF-28); solo en `kind = prenda` |
| `foto` | `id`, `prenda_id` (nulo), `variante_id` (nulo), `filename`, `position` | exactamente un dueño (prenda o variante); máx. 5 por prenda (RF-18, RF-19) |
| `pieza_conjunto` | `id`, `conjunto_id`, `pieza_id`, `position` | único por (`conjunto_id`, `pieza_id`) (RF-41); `conjunto_id` siempre `kind = conjunto`, `pieza_id` siempre `kind = prenda` (RF-42), validado en servicio |

Representación y decisiones:

- **Árbol:** lista de adyacencia (`parent_id`), sin límite de profundidad (RF-6). La raíz de cada rama es una marca. La ruta completa se arma caminando hacia arriba desde la carpeta (`marca > carpeta > subcarpeta`, RF-7).
- **Conteos de bajas:** los descendientes se juntan recorriendo hijos en anchura con un mapa `parent_id → [hijos]` en memoria (una consulta a `carpeta` por operación). Con esos ids se cuentan carpetas, prendas, variantes y fotos sin N+1 (RF-4, RF-14).
- **Ciclos:** mover una carpeta se rechaza si el destino es ella misma o un descendiente suyo (RF-12), comprobado en el servicio con el mapa de padres, no con SQL recursivo.
- **Talles:** tabla aparte con entero positivo; se guardan deduplicados y se devuelven ordenados de menor a mayor (RF-58). Un conjunto no puede tener filas en `talle` ni en `variante`.
- **Fotos:** todas las de una prenda o variante cuelgan de `foto` con `position` para el orden de la ficha. El cupo de cinco se cuenta solo sobre `prenda_id` de la prenda (RF-18, RF-24, RF-25).
- **Conjuntos:** son filas de `prenda` con `kind = conjunto`; las piezas son filas de `pieza_conjunto`. Borrar un conjunto borra sus enlaces, nunca las piezas (RF-47).
- **Nombres:** se guardan tal cual se escribieron, recortados (RF-54); `name_key` guarda la forma normalizada (recortada, en minúsculas, sin cambiar tildes) para comparar unicidad (RF-55). No se usa `COLLATE NOCASE` de SQLite porque no trata bien tildes ni ñ.

## Funciones puras (sin Flask) y sus tests

| Función | Qué hace | Tests |
| --- | --- | --- |
| `names.clean(raw)` | recorta espacios; devuelve `""` si queda vacío | `test_names.py`: " Vestidos " → "Vestidos"; "   " → "" |
| `names.name_key(name)` | minúsculas preservando tildes | `test_names.py`: "Vestidos" = "vestidos"; "Bebé" ≠ "Bebe" |
| `names.validate(raw, *, existing_keys, allow_self_key)` | aplica RF-2/8/16/27, RF-28, RF-3/9, RF-56/57; devuelve nombre limpio y clave o un error | `test_names.py`: vacío, 80 vs 81, "Ñandú Béis 100 %", repetido con otro caso |
| `tree.path_labels(folder, parent_map, brands)` | etiquetas de la ruta marca → … → carpeta | `test_tree.py`: ruta de 3 niveles (RF-7) |
| `tree.subtree_ids(root_id, children_map)` | todos los descendientes en anchura | `test_tree.py`: árbol de 20 niveles, conteo completo (RF-6) |
| `tree.would_create_cycle(folder_id, new_parent_id, parent_map)` | detecta mover dentro de sí o de una subcarpeta | `test_tree.py`: mover a sí misma y a descendiente (RF-12) |
| `tree.count_deletion(subtree_ids, garments, variants, photos)` | carpetas, prendas, variantes y fotos a borrar | `test_tree.py`: conteos de RF-4/RF-14, incluidos conjuntos |
| `sizes.normalize(values)` | enteros positivos, sin repetir, ordenados; rechaza 0 o negativos | `test_sizes.py`: 90,85,95 → 85,90,95; repetido (RF-58) |
| `photos.can_add(garment_photos)` / `photos.quota_after(action, owner, photos)` | cupo de cinco y efecto de eliminar una foto en prenda o variante; la API conserva `"replace"` en `quota_after` junto con su test, pero la interfaz ya no ofrece reemplazar (RF-19, RF-24, RF-25) | `test_photos.py`: sexta foto rechazada; variante no consume cupo (RF-19, RF-24, RF-25) |
| `sets.can_link(conjunto, pieza)` | rechaza conjuntos anidados y piezas archivadas | `test_sets.py`: RF-42, RF-43 |
| `sets.remove_piece_result(...)` | indica si el conjunto queda vacío tras quitar una pieza | `test_sets.py`: RF-48 |
| `images.target_size(w, h, max_side=1600)` | calcula el lado mayor sin agrandar | `test_images.py`: 3000→1600, 800→800 (RF-20) |
| `images.compress(src, dest)` | abre con Pillow, corrige orientación EXIF, guarda JPEG comprimido y atómico | `test_images.py`: tamaño final, archivo original intacto, archivo inválido rechazado |

## Rutas HTTP

Devuelven JSON; los errores usan `{"error": {"code", "message"}}` con mensaje en español y código HTTP 400/404/409.

| Método y ruta | Para |
| --- | --- |
| `GET /` | sirve `frontend/index.html` (el resto de estáticos, con `send_from_directory`) |
| `GET /api/brands`, `POST /api/brands`, `PATCH /api/brands/<id>` | listar, crear y renombrar marcas (RF-1 a RF-3, RF-53) |
| `GET /api/brands/<id>/deletion-preview`, `DELETE /api/brands/<id>` | confirmación y borrado con conteos (RF-4) |
| `POST /api/folders`, `PATCH /api/folders/<id>` | crear, renombrar y mover carpetas (RF-5, RF-9 a RF-13) |
| `GET /api/folders/<id>` | subcarpetas, prendas, ruta y prendas archivadas ocultas (RF-7, RF-50) |
| `GET /api/folders/<id>/deletion-preview`, `DELETE /api/folders/<id>` | confirmación y borrado (RF-14) |
| `POST /api/garments`, `GET /api/garments/<id>`, `PATCH /api/garments/<id>` | crear, abrir y editar ficha de prenda o conjunto (RF-15 a RF-17, RF-31 a RF-33, RF-46, RF-53) |
| `GET /api/garments/<id>/deletion-preview`, `DELETE /api/garments/<id>` | confirmación con variantes y fotos; quita la prenda de sus conjuntos (RF-35, RF-47, RF-49) |
| `POST /api/garments/<id>/photos`, `DELETE /api/photos/<id>` | subir y eliminar fotos de prenda (RF-18 a RF-25) |
| `POST /api/garments/<id>/variants`, `PATCH /api/variants/<id>`, `DELETE /api/variants/<id>` | variantes y su foto (RF-26 a RF-30) |
| `POST /api/sets`, `POST /api/sets/<id>/pieces`, `DELETE /api/sets/<id>/pieces/<garment_id>` | crear conjunto y manejar piezas (RF-37 a RF-43, RF-48) |
| `GET /api/garments/<id>/sets` | conjuntos a los que pertenece una prenda (RF-44) |
| `POST /api/garments/<id>/archive`, `POST /api/garments/<id>/unarchive`, `GET /api/archived` | archivo y vista de archivadas (RF-50, RF-51, RF-52) |
| `GET /uploads/<filename>` | sirve las fotos comprimidas |

Las fotos se guardan como `uploads/<uuid>.<ext>` después de comprimir (RF-20) y se borran del disco solo cuando su fila se elimina con confirmación. La ruta `PUT /api/photos/<id>` sigue en el backend y en sus tests desde T4, pero desde T24 la interfaz no la usa: no hay reemplazo de foto (RF-25).

## Pantallas del frontend (una página, router por hash)

- **Inicio** (`#/`): accesos a Marcas y a Archivadas; resumen simple.
- **Marcas** (`#/marcas`): listado con tipo visible, alta y renombrado; sin opción de archivar (RF-51); estado vacío en español (RF-36).
- **Carpetas** (`#/marcas/<id>/carpeta/<id>`): ruta completa, subcarpetas, prendas; crear, renombrar, mover y eliminar con confirmación y conteos (RF-7 a RF-14).
- **Ficha** (`#/prendas/<id>`): fotos con placeholder si no hay, descripción, tela, talles (campo numérico + «Agregar», etiquetas quitables y atajos; o «Talle único»), variantes —solo en marcas propias— y "aparece en estos conjuntos" (RF-31, RF-36, RF-44).
- **Conjuntos** (`#/conjuntos/nuevo` y edición dentro de la ficha): nombre, carpeta, descripción, fotos y selector de piezas; sin talles, stock ni variantes (RF-37 a RF-46); aviso de conjunto vacío (RF-48).
- **Archivadas** (`#/archivadas`): prendas y conjuntos archivados, con desarchivar (RF-50).

Las confirmaciones de borrado son un diálogo propio (no `confirm()` del navegador) que muestra los conteos que devuelve `deletion-preview`. Todo botón mide al menos 44 px y ninguna vista desborda a lo ancho en 390 px.

### Visor de fotos (RF-60 a RF-63)

**Solo frontend.** No hay endpoint nuevo, ni tabla, ni archivo nuevo en `uploads/`: el visor usa la misma URL que ya devuelve la API de fotos (`url` = `/uploads/<archivo>`), que es el archivo comprimido que se guardó al subir (RF-20). Así muestra la versión de hasta 1600 px y nunca una miniatura, sin generar copia ni thumbnail. El plan de rendimiento solo agregaría miniaturas si RNF-2 no llegara, y esa decisión todavía no se tomó.

- **Disparador:** la foto de la prenda y la de cada variante se envuelven en un `<button>` con `aria-label` «Ver foto N de M a pantalla completa» alrededor de la misma imagen, así el toque abre el visor (RF-60) y el botón ya cumple los 44 px. La tira sigue scrolleando sola; la página no se mueve.
- **Contenedor:** un `<dialog class="viewer">` existente en `index.html`, abierto con `showModal()`, a pantalla completa (`inset: 0`, `width/height: 100%`, `max-width/height: none`, `margin: 0`, sin padding). Fondo `#2A2421` (el color de texto de la paleta) para que la foto resalte; textos y controles en blanco `#FFFFFF` sobre ese fondo, con el borde `#CFC4BB`. `showModal()` regala la trampa de foco, el cierre con Esc y la devolución del foco al botón que abrió, o sea que «Cerrar» (botón real, 48 px, `aria-label` «Cerrar el visor») vuelve a la ficha en el mismo lugar (RF-61). Foco visible de 2 px en color acento.
- **La foto:** `<img>` con `object-fit: contain` y `max-width/max-height: 100%`, centrada, para que una foto vertical u horizontal se vea entera sin recortes.
- **Anterior y siguiente:** dos botones con íconos de línea, 44 px, con `aria-label` «Foto anterior» y «Foto siguiente». Se renderizan solo si hay más de una foto (RF-62) y recorren el mismo arreglo de `photos` que muestra la ficha, ya ordenado por `position`. Cambian el `src` de la imagen sin cerrar el visor y reinician el zoom. No hay deslizar, contador, compartir, descargar ni editar: son pasos extra que la spec no pide.
- **Zoom con dos dedos (RF-63): con Pointer Events y `transform`, no `touch-action: pinch-zoom`.** La técnica elegida es guardar los punteros activos en un `Map`, y con dos dedos calcular la razón entre la distancia actual y la inicial y aplicar `scale` (de 1 a 4) más `translate` con `transform` sobre la imagen, con `transform-origin: center`. En el área de la imagen va `touch-action: none`, que solo se aplica mientras el visor está abierto (el overlay no necesita scroll, porque la foto entra con `contain`). Se elige esto porque `touch-action: pinch-zoom` delega el gesto al zoom de página del navegador: agranda todo el layout de 390 px, puede dejar la página ampliada después de cerrar (rompe RNF-1 y el «sin desplazarse de costado») y deja «Cerrar» fuera de pantalla. Con `transform` solo cambia la imagen, no hay reflow ni pérdida de scroll, el layout sigue en 390 px y basta con volver a `scale(1)` al cambiar de foto o cerrar. Con un solo dedo no se hace nada: el desplazamiento de la foto no está en la spec.
- **Sin backend:** el test automático de esta parte es de contrato (ver T10): confirma que la URL que usa el visor sirve el archivo comprimido guardado y que no existe miniatura.

### Correcciones de campo (09/12/2026): T11 y T12

La prueba en el Android real detectó dos fallos de interfaz que el usuario pidió corregir. Ninguno toca backend, modelo de datos ni la compresión: cambian el disparador de la subida y el orden de capas del visor.

- **Dos botones de foto (T11, RF-21 de la 001 y RF-30 de la 004).** Un solo `<input type="file" accept="image/*">` no alcanza en Android: sin `capture` el selector del sistema ofrece solo la galería, y con `capture` fuerza la cámara; no hay un atributo que ofrezca las dos opciones. Por eso cada lugar donde hoy hay un input pasa a tener **dos inputs ocultos y dos botones de 44 px**: «Sacar foto» (con `capture="environment"`) y «Elegir de la galería» (sin `capture`). Contextos: tira de la ficha de prenda o conjunto (agregar), cada foto de la tira (reemplazar) —**retirado en T24: cada foto ya subida muestra solo «Eliminar» y no hay reemplazo (RF-21, RF-25)**—, alta y edición de variante (foto de la variante), alta de conjunto y alta de nota (varias fotos) y nota abierta (agregar foto). Donde el input ya era `multiple` (alta de nota y alta de conjunto), la galería lo conserva y la cámara toma una foto por vez; en los dos casos se respeta el cupo de cinco y los mismos errores. Los dos botones usan el mismo código de subida de hoy (`value = ""` y `click()` sobre el input correspondiente), así que compresión, cupo, `photo_errors` y avisos no cambian. `docs/design.md` deja de decir «Cámara o galería» en la ficha y en Notas y nombra los dos botones, sin tocar colores ni medidas. Un test de contrato en `backend/tests/test_frontend_photo_inputs.py` lee `frontend/index.html` y exige, por contexto, exactamente dos inputs de imagen: uno con `capture="environment"` y otro sin `capture`; se escribe antes del frontend y arranca en rojo. El contexto `photo-replace` y sus dos inputs se retiran en T24, y el contrato pasa a exigir que no exista ningún contexto ni acción de reemplazo por foto.
- **Controles del visor por encima del zoom (T12, RF-61 de la 001).** La foto del visor se transforma con `scale` (1 a 4) y `translate`; al estar transformada, se dibuja por encima de sus hermanos, y la barra con «Cerrar» viene antes en el orden del documento y no tiene `z-index`, así que la foto ampliada la tapa y se queda con el toque. Los controles anterior/siguiente sí tienen `z-index: 1`, pero comparten el problema cuando la foto se agranda sobre ellos. La corrección es de capas, sin tocar la lógica del zoom: `.viewer` aísla su contexto de apilado (`isolation: isolate`), la barra y las flechas suben a una capa por encima de `.viewer-photo` y de `.viewer-image` (`z-index`, con la barra en `position: relative`), y los controles declaran `pointer-events: auto` mientras la foto queda debajo. No se agranda ni se achica ningún control, no se cambia el `transform-origin` ni los topes 1–4, y no se agrega un overlay que tape la foto. Se verifica en Chrome DevTools con `transform: scale(4)` aplicado por `evaluate` sobre `#viewer-image` (y `document.elementFromPoint` en el centro de «Cerrar»), y a mano en el Android real con zoom 2× y 4×.

## Cambios de campo aprobados (09/12/2026): T13 y T14

Ninguno de estos dos cambios toca la compresión, el cupo de fotos, los conjuntos ni la estructura de carpetas. T13 es de reglas y conteos; T14 toca el modelo de la prenda y la tabla de stock, y por eso lleva su propio apartado de migración.

### T13 · Terceros sin variantes

**Regla única:** la fuente de verdad es el tipo de la marca de la carpeta de la prenda. Se agrega un helper de lectura, por ejemplo `_is_own(garment)` / `_visible_variants(garment, brand)`, que devuelve las variantes guardadas solo si `brand.type == "propia"`; todo lo demás (ficha, conteos, filtros, stock y movimiento) usa esa misma condición. No se migran ni se borran filas de `variante`: se conservan y se ignoran.

| Lugar | Qué cambia | RF |
| --- | --- | --- |
| `GET /api/garments/<id>` y respuestas de `PATCH` | En una prenda de terceros, `garment.variants` siempre `[]` y `stock.rows` `[]`/`editable: false` con «Ficha técnica» | 001 RF-26, RF-31; 002 RF-1, RF-20 |
| `POST /api/garments/<id>/variants`, `PATCH`/`DELETE /api/variants/<id>`, `GET .../deletion-preview` | Rechazan con `VARIANT_ON_THIRD_PARTY` (400 o 409, mensaje en español): no hay vía para crear, editar, borrar ni exponer una variante de terceros | 001 RF-26 |
| Conteos de baja (`_garment_counts`, `_brand_counts`, `_folder_counts`) | `variants` no suma las ignoradas; `photos` **sí** cuenta las fotos de esas variantes, porque se borran y así lo precisa RF-35; `stock` sigue sumando 0 en terceros | 001 RF-4, RF-14, RF-35 |
| `_delete_garments` | Sigue borrando las variantes ignoradas y sus fotos como datos guardados; el aviso las cuenta en fotos, no en variantes | 001 RF-35 |
| `search.build_items` / `build_options` | Solo se recogen nombres de variante cuando `brand_type == "propia"`; la opción de filtro tampoco las ofrece; una prenda de terceros nunca coincide con `?variant=` | 003 RF-6, RF-11 |
| `_stock_totals` / `_stock_summaries` / `_stock_loss_for_garments` / `_garment_counts` | En terceros el resumen ya es «Ficha técnica» con total 0; los conteos de pérdida (prenda, marca y carpeta) también ignoran las filas sembradas de una prenda de terceros; se agrega un test defensivo de que no asoman en ficha, listas, búsqueda ni avisos de borrado | 002 RF-1, RF-20, RF-30 |
| Mover prenda | Ver la matriz de abajo | 001 RF-26, RF-34; 002 RF-31 |

**Reglas de movimiento (se implementan en `stock.py` como funciones puras):**

| Desde → hacia | Condición | Resultado |
| --- | --- | --- |
| Propia → propia | Cualquiera | Se permite; conserva stock, talles, variantes y fotos (RF-34) |
| Propia → terceros | Stock total > 0 **o** tiene al menos una variante | `STOCK_TO_THIRD_PARTY`; el mensaje pide primero dejar el stock en 0 y quitar las variantes. No importa que el stock sea 0 si hay variantes |
| Propia → terceros | Stock total 0 **y** sin variantes | Se permite; puede arrastrar filas de stock en 0, que la app ignora |
| Terceros → propia | Tiene al menos una variante guardada (aunque la app la ignore) | `THIRD_PARTY_VARIANTS`, siempre, con el mensaje de que no hay forma de quitarlas desde la app (base nueva o a mano) |
| Terceros → propia | Sin variantes guardadas | Se permite; el stock es 0 por definición |
| Terceros → terceros | Cualquiera | Se permite; las variantes guardadas siguen ignoradas |
| Carpeta a otra marca | Cualquiera | `FOLDER_OTHER_BRAND`, como ya define la 001; no se toca |

`stock.move_to_third_party_error(kind, total, has_variants)` amplía la firma actual (hoy solo mira `total`); `stock.move_from_third_party_error(kind, stored_variants, target_type)` es nueva. Las dos se prueban en `test_stock.py` antes de tocar las rutas, y `PATCH /api/garments/<id>` solo orquesta. `DELETE /api/variants/<id>` de una variante ignorada también se rechaza: si se permitiera, la app expondría una forma de borrarla que la spec prohíbe.

**Frontend:** `garment.js` no dibuja `variantsBlock` cuando `brand.type === "terceros"` y las hojas de alta/edición no se abren; no se agrega ningún cartel que explique las variantes ocultas (la ficha de terceros es solo ficha técnica). La ficha sigue mostrando fotos, descripción y tela.

**Tests primero:** `test_variants_api.py` (rechazos y variante sembrada a mano), `test_garments_api.py` (ficha y conteos), `test_brands_api.py` y `test_folders_api.py` (conteos de bajas), `test_search.py` y `test_search_api.py` (filtro y opciones), `test_stock.py` (funciones de movimiento) y `test_stock_api.py` (stock defensivo). Manual a 390 px: ficha de terceros sin sección «Variantes» y sin «+ Variante», con una variante sembrada que no aparece.

### T14 · Talles sin comas, «Talle único» y modo persistente

**Modelo — hace falta un campo nuevo en la prenda.** La decisión es `prenda.size_mode` (`VARCHAR(10)`, `NOT NULL`, por defecto `numeric`, valores `numeric`/`unique`). No alcanza con inferirlo de si hay filas en `talle`: una prenda de talle único sin stock y una numérica sin talles se verían iguales, y RF-65 exige recordar el modo al reabrir y al actualizar (RNF-3). El modo es de la prenda, no de la variante, y un conjunto no lo usa (el `PATCH` de un conjunto responde `SET_SIZE_MODE`).

**Migración e impacto en bases existentes.** `db.create_all()` crea tablas que faltan, pero **no agrega columnas a una tabla existente**. Por eso T14 incluye una migración mínima e idempotente al arrancar: leer `PRAGMA table_info(prenda)` y, si falta `size_mode`, ejecutar `ALTER TABLE prenda ADD COLUMN size_mode VARCHAR(10) NOT NULL DEFAULT 'numeric'` antes de usar el modelo. Las prendas ya cargadas quedan en `numeric`, que es el comportamiento actual (talles numéricos), sin perder talles, stock, fotos ni vínculos. El `CHECK` de valores válidos no se puede agregar con `ALTER` en SQLite: se declara en el modelo para bases nuevas y se valida en el servicio para todas. Se prueba con una base temporal creada con el esquema anterior (sin la columna) y con `test_restarting_with_data_keeps_everything` extendido. Es un cambio de modelo: **requiere el OK explícito del usuario antes de implementar**, según el ⚠ de `AGENTS.md`. La alternativa de una tabla `prenda_size_mode` de una fila por prenda evita el `ALTER`, pero agrega una tabla y un join a cada lectura por un solo escalar; queda como plan B si el usuario prefiere no migrar la tabla.

**«Único» en `stock`: `talle = 0`.** La columna «Único» se guarda en la misma tabla, con `variante_key` como siempre y `talle = 0`. No hace falta una columna nueva ni un índice nuevo: los talles numéricos son enteros positivos (`sizes.normalize` rechaza 0), así que 0 nunca es un talle real y no puede chocar con uno. El único (`prenda_id`, `variante_key`, `talle`) sigue cubriendo las dos filas. Se define `stock.UNIQUE_TALLE = 0` y nadie más escribe el número suelto. En el JSON, una celda de talle único viaja como `{variant_id, talle: 0, cantidad}`; la ficha agrega `size_mode`, y la UI sabe que 0 se muestra como «Único». La fila «Sin variante» y el total no cambian: `stock.total` suma todas las filas, sea `talle = 90` o `talle = 0`.

**API:**
- `POST /api/garments` acepta `size_mode` (por defecto `numeric`). Con `unique`, `talles` debe venir vacío o no venir; si viene con talles, `SIZES_ON_UNIQUE`.
- `PATCH /api/garments/<id>` acepta `size_mode`. Si el modo cambia, **siempre** pide confirmación (aun con 0 unidades): sin `?confirm=true` responde 409 `CONFIRMATION_REQUIRED` con `counts.stock = stock.total(rows)` (incluye «Sin variante» y, en único, la columna 0). Al confirmar, borra **todas** las filas de `stock` de la prenda y, si el destino es `unique`, todas las filas de `talle`; luego guarda `size_mode`. Si el modo cambia, cualquier `talles` del mismo pedido se ignora (la ficha queda sin talles en los dos sentidos, como pide RF-66). Si el modo no cambia y la prenda ya es `unique`, un `talles` con valores se rechaza con `SIZES_ON_UNIQUE`.
- `PUT /api/garments/<id>/stock`: en `unique`, solo acepta `talle == 0`; en `numeric`, solo un talle de la ficha y rechaza 0 con `STOCK_UNKNOWN_SIZE`. El resto de las validaciones (marca propia, variante, cantidad) no cambia.
- `GET /api/garments/<id>`, `POST` y `PATCH` devuelven `size_mode`; el resumen de listas no lo necesita.

**Búsqueda (003):** el ítem lleva `size_mode`. El filtro de talle acepta números y el valor `unico` (nunca 0): `unico` coincide solo con prendas `unique`; un número solo con prendas `numeric` que tengan ese talle; los conjuntos no coinciden con ninguno. Las opciones de talle pasan a `[{value, label}]` (`90` y `unico`/«Único») para que el cliente no tenga que adivinar; el parámetro `size=unico` se valida en `_search_filters`. Una prenda de terceros de talle único sí coincide con «Único» (003, caso límite).

**Frontend (ficha):** en la hoja de edición, los talles dejan de ser un texto con comas: campo `inputmode="numeric"` + «Agregar», etiquetas quitables, atajos 85–115 que solo agregan, y validación de entero positivo con el mensaje de `sizes.normalize`. Un selector «Talle único» excluyente; al cambiarlo se abre **un solo** diálogo que informa las unidades del modo anterior (puede ser 0) y solo al confirmar se llama al `PATCH` con `?confirm=true`. La tabla de stock usa `size_mode`: una sola columna «Único» (`talle: 0`) o las columnas numéricas; si es numérica sin talles, el aviso de agregar talles; si es única, nunca ese aviso. `filters.js` agrega la opción «Único» al grupo Talle.

**Tests primero (antes de tocar stock):** correr **toda** la suite existente y no avanzar con `pytest` en rojo. Después: `test_sizes.py` (un solo valor, 0/negativo/decimal/texto/vacío, sin duplicar), `test_stock.py` (`UNIQUE_TALLE`, `loss_for_mode`, cambio de modo), `test_stock_model.py` (unicidad con `talle = 0` y `variante_key`, migración), `test_garments_api.py` (crear único, modo por defecto, confirmación con suma, borrado de talles/stock, no recuperación, conjunto rechazado), `test_stock_api.py` (celda 0, rechazo de 90 en único y de 0 en numérico, total/estado), `test_search.py` y `test_search_api.py` (`unico`, OR con 90, opciones, terceros único, conjuntos fuera). Manual a 390 px: teclado numérico, chips, atajos, un solo diálogo, columna «Único» y filtro «Único».

**Riesgos de T14:** (1) el `ALTER` debe correr una sola vez y antes de cualquier consulta; si falla, la app no debe arrancar a medias; (2) el cambio de modo borra stock de forma definitiva: el diálogo debe informar la suma exacta y el `PATCH` sin `confirm` no debe borrar nada; (3) `talle = 0` es un centinela documentado: cualquier código que valide «talle positivo» (incluido `sizes.normalize`) no debe aplicarse a la columna de stock; (4) la búsqueda no debe duplicar el umbral de estado ni inventar un talle 0 visible.

### T15 y T16 (vista e Inicio)

Se implementan en el frontend de esta spec y en el de la 003. La persistencia de la vista, el endpoint de Inicio y los datos de las últimas 4 se deciden en `specs/003-busqueda-y-filtros/plan.md`; las tareas están en `specs/003-busqueda-y-filtros/tasks.md` (T15 y T16). Acá solo se registra que el acceso a Archivadas de Inicio (RF-50) y RNF-1/RNF-3 se re-verifican en T17.

### Corrección de campo (10/12/2026): T19 · Foto de variante y formulario limpio

Solo frontend: no hay ruta nueva, ni tabla, ni migración, ni cambio en la compresión o en el cupo de cinco.

- **Síntoma en el Android real:** crear una variante con foto —de cámara o de galería— mostraba «response.json is not a function» y la variante no se guardaba; lo mismo al agregar una foto a una variante existente. La foto del intento fallido quedaba elegida en la hoja y se subía con la variante siguiente: la foto de una «Rosa» que falló al crearse terminó en una «Verde» creada después sin foto.
- **Causa:** `createVariant` y `updateVariant` de `frontend/js/api.js` pasan `fetch(...)` **sin `await`** a `readResponse`, que hace `await response.json()`. Recibe una `Promise` en lugar de una `Response`, así que el `json()` no existe y la subida nunca se completa; el `catch` del formulario muestra el mensaje y la hoja queda abierta con la foto todavía elegida. `request()`, `sendPhoto`, `createSet` y `createNote` sí usan `readResponse(await fetch(...))` y por eso prenda, conjunto y nota no tienen el problema.
- **Arreglo (dos partes, ambas de frontend):**
  1. `frontend/js/api.js`: agregar `await` a las dos llamadas que hoy pasan la promesa (`createVariant` y `updateVariant`, en la rama que manda `FormData`). No cambian rutas, cuerpos, cabeceras ni compresión.
  2. `frontend/js/views/garment.js`: cuando falla el `submit` de `variant-create` o de `variant-edit`, además de mostrar el error, limpiar el formulario completo: los dos inputs del selector de foto (`value = ""`, y el selector ya limpia el otro al cambiar) y la etiqueta «Foto elegida» de `bindPhotoPicker`. Hoy `form.reset()` solo corre en el camino feliz. Si conviene, el reset se centraliza en `frontend/js/ui.js` junto a `bindPhotoPicker`/`pickedPhoto` para no duplicar la limpieza en las dos hojas; no se agrega texto nuevo a la interfaz.
- **Verificación:** test de contrato nuevo en `backend/tests/test_frontend_variant_photo_api.py` que lee `frontend/js/api.js` (no toca backend) y exige que `createVariant` y `updateVariant` usen `readResponse(await fetch(...))` —o, visto al revés, que no exista el patrón `readResponse(fetch(`— y que `sendPhoto`, `createSet` y `createNote` sigan esperando la respuesta. Se escribe antes del arreglo y arranca en rojo. La limpieza del formulario y los dos tipos de foto se prueban a mano en el Android real con los pasos de T19; `node --check` sobre `api.js`, `garment.js` y `ui.js`, y `pytest` completo en verde.

## Cambio de conjuntos aprobado (10/12/2026): T20 a T22

Ninguna tabla ni columna nueva, ninguna migración y ningún cambio en el stock: un conjunto nunca tiene filas propias en `stock` y su total calculado sigue saliendo de `_set_totals` (mínimo de las piezas propias). El cambio es de reglas en `sets.py`, de orquestación en `app.py` y de interfaz en `sets.js`/`garment.js`. Las tareas están en `tasks.md`: **T20** (backend), **T21** (interfaz) y **T22** (guía y verificación final).

### Reglas de creación (`POST /api/sets`)

El tipo de marca del conjunto se toma de la marca de la carpeta destino, la misma fuente de verdad que usa el resto de la app (`_garment_brand_type`). El orden de validación es: nombre y carpeta como hoy; ids duplicados; `can_link` (un conjunto no es pieza, una pieza archivada no se enlaza); tipo de marca de cada pieza; y, al final, el mínimo de una pieza propia.

| Marca del conjunto | Piezas del pedido | Resultado |
| --- | --- | --- |
| Propia | Ninguna | 400 `SET_PIECE_REQUIRED` con «Un conjunto de una marca propia necesita al menos una pieza propia.» |
| Propia | Una o más, todas propias | 201; se guarda con sus piezas |
| Propia | Alguna de marca de terceros | 400 `SET_PIECE_OTHER_TYPE` («Un conjunto solo admite piezas de marcas del mismo tipo que su marca.»); no se guarda nada |
| Terceros | Ninguna | 201 con `pieces: []`; la ficha vacía es válida (RF-37, RF-48) |
| Terceros | Una o más, todas de terceros | 201 |
| Terceros | Alguna de marca propia | 400 `SET_PIECE_OTHER_TYPE` |

El mensaje de `SET_PIECE_REQUIRED` cambia al texto exacto de la spec; el resto de los errores de nombre y carpeta no cambia. `SET_PIECE_OTHER_TYPE` es nuevo y se usa tanto al crear como al agregar una pieza después. Los errores se devuelven con `{"error": {"code", "message"}}` y el mensaje en español que muestra la interfaz.

### Mismo tipo de marca (`POST /api/sets/<id>/pieces` y `DELETE`)

- Agregar exige que el tipo de marca de la pieza sea igual al de la marca del conjunto; si no, `SET_PIECE_OTHER_TYPE`. Se mantienen `SET_PIECE_IS_SET`, `SET_PIECE_ARCHIVED` y `SET_PIECE_DUPLICATE`, con la misma prioridad de antes.
- Quitar no mira el tipo: cualquier pieza existente se puede quitar, también las heredadas de un conjunto mixto. Quitar no borra la prenda, que sigue en su carpeta, y quitar la última deja el conjunto vacío con el aviso existente (`empty` y «el conjunto quedó vacío»).
- La misma prenda se puede reusar en varios conjuntos del mismo tipo; no se agrega ninguna restricción nueva.

### Conjuntos mixtos heredados (RF-68)

- **Definición única:** un conjunto es mixto cuando tiene piezas de los dos tipos de marca. Deja de serlo cuando todas sus piezas son del mismo tipo, **aunque ese tipo no sea el de su marca**. Las dos situaciones residuales son un conjunto propio con solo piezas de terceros y uno de terceros con solo piezas propias.
- No hay migración ni borrado: las filas de `pieza_conjunto` se conservan. En desarrollo se siembran directo en la base porque la API ya no permite crearlas.
- La ficha los muestra como están; se pueden quitar piezas, no agregar del otro tipo y, si se quitan todas, se aplica el aviso de conjunto vacío. Los dos residuos se conservan visibles y editables y tienen las mismas reglas de stock que un conjunto sin piezas propias (sin total ni estado).
- `_piece_json` agrega `brand_type` para que la interfaz sepa el tipo de cada pieza sin una consulta por pieza; no cambia ninguna consulta de listas ni el snapshot de búsqueda.

### Movimientos (`PATCH /api/garments/<id>` con `folder_id`)

Se comparan la marca actual y la del destino. Cuando el tipo cambia, se evalúan primero las reglas de conjuntos y después las de stock de la 002 (RF-31), que no se tocan:

| Elemento que se mueve | Destino de otro tipo | Resultado |
| --- | --- | --- |
| Conjunto vacío (0 piezas) | Sí | Se mueve; no crea mezcla |
| Conjunto con una o más piezas | Sí | 400 `SET_MOVE_PIECES` con «No se puede mover un conjunto con piezas a una marca de otro tipo.»; no se borra nada |
| Prenda que es pieza de uno o más conjuntos | Sí | 400 `GARMENT_MOVE_PIECE` con «No se puede mover una prenda que es pieza de un conjunto a una marca de otro tipo.»; primero hay que quitarla de todos |
| Prenda que no es pieza | Sí | Reglas de stock/002 RF-31 como hoy (`STOCK_TO_THIRD_PARTY`, `THIRD_PARTY_VARIANTS`, `THIRD_PARTY_STOCK`) |
| Cualquiera | Mismo tipo | Se mueve y conserva ficha, fotos, variantes y piezas |

La consulta de piezas de una prenda solo se hace cuando el tipo de marca cambia; una edición normal no suma consultas. Los dos mensajes se comparan exactos en los tests, con mayúscula inicial y punto final.

### Contrato de la API

No hay endpoints nuevos. Cambian códigos, mensajes y un campo de la pieza:

| Código | HTTP | Mensaje en español | Cuándo |
| --- | --- | --- | --- |
| `SET_PIECE_REQUIRED` | 400 | «Un conjunto de una marca propia necesita al menos una pieza propia.» | Crear en marca propia sin piezas |
| `SET_PIECE_OTHER_TYPE` | 400 | «Un conjunto solo admite piezas de marcas del mismo tipo que su marca.» | Crear o agregar una pieza de otro tipo |
| `SET_MOVE_PIECES` | 400 | «No se puede mover un conjunto con piezas a una marca de otro tipo.» | Mover un conjunto con piezas entre tipos |
| `GARMENT_MOVE_PIECE` | 400 | «No se puede mover una prenda que es pieza de un conjunto a una marca de otro tipo.» | Mover una prenda que es pieza entre tipos |

`GET /api/garments/<id>` sigue devolviendo `brand`, `folder`, `path`, `pieces` y `stock: null` cuando no corresponde total. `pieces[]` agrega `brand_type` (`propia`/`terceros`) junto a `id`, `name`, `kind`, `folder_id`, `archived`, `photo` y `path`. `POST /api/sets` y `POST /api/sets/<id>/pieces` devuelven la pieza con ese campo. `DELETE` conserva `{removed, remaining, empty}` y el mensaje de conjunto vacío. No cambia el stock ni la búsqueda.

### Interfaz (T21)

- **Hoja de alta:** nombre, carpeta, descripción, fotos y selector de piezas. El botón «Crear sin piezas» aparece solo en una marca de terceros; en propia no se ofrece y, al guardar sin piezas, se muestra el mensaje exacto sin cerrar la hoja. El selector filtra por el tipo de marca de la carpeta elegida: propias en una propia, de terceros en una de terceros, y nunca conjuntos.
- **Detalle:** las piezas se ven con su foto y se agregan y quitan desde ahí; editar nombre, descripción o fotos no toca las piezas. El selector de «Agregar pieza» ofrece solo el mismo tipo, excluye los conjuntos y las piezas ya enlazadas.
- **Mixto heredado:** se ve con sus dos tipos, se pueden quitar y no ofrece agregar del otro tipo; no hay aviso de migración.
- **Vacío:** aviso de conjunto vacío en lugar de la lista, con la acción de agregar del tipo correcto; el conjunto no se borra solo.
- **Inicio y búsqueda:** un conjunto sin total se ve con la etiqueta «Conjunto» y sin etiqueta de estado; con un filtro de estado no aparece. La etiqueta y el stock ya vienen calculados del backend, así que la interfaz no los recalcula.

### Riesgos y decisiones

- **Datos heredados.** Los conjuntos mixtos solo existen en bases viejas; no se migran ni se borran. Cualquier código que asuma que todas las piezas son del tipo del conjunto va a fallar con ellos: el total y el estado deben seguir saliendo de las piezas propias, y los tests los siembran directo en la base.
- **Conjuntos vacíos en Inicio y búsqueda.** No pueden quedar afuera de la lista por no tener stock: se muestran con «Conjunto» y sin etiqueta de estado, y solo el filtro de estado los excluye. Es una regresión a cubrir, no un comportamiento nuevo.
- **Selector filtrado.** Filtrar solo por tipo no alcanza: hay que excluir los conjuntos (RF-42), las piezas archivadas (RF-43), las ya enlazadas y las que no están en el snapshot visible. Se resuelve con las opciones que ya devuelve la búsqueda, sin endpoint nuevo.
- **Mensajes exactos.** Los tres textos de la spec se muestran tal cual, incluidos mayúscula inicial y punto final; los tests comparan la cadena completa para que no se «normalicen» a minúsculas.
- **Prioridad de reglas.** Las reglas de conjuntos se evalúan antes que las de stock al cambiar de tipo; si no, una prenda con stock devolvería el mensaje de stock y no el de pieza. Los tests de T13/002 RF-31 se mantienen para los casos que no son pieza.
- **Tests existentes que cambian.** `test_create_set_without_pieces_is_rejected` pasa a distinguir propia (rechaza) de terceros (crea); `test_set_links_pieces_from_own_and_third_party_brands` se reemplaza por el mixto sembrado; `test_set_can_move_to_a_third_party_brand_even_with_piece_stock` se reemplaza por el rechazo y el conjunto vacío que sí se mueve.
- **Sin cambios de stock.** No se agregan filas a `stock`, no se toca `set_total` ni los umbrales de estado, y un conjunto sin piezas propias sigue devolviendo `stock: null`.

## Cambio de fotos y alta tolerante aprobado (11/12/2026): T23 a T25

Solo frontend: no hay ruta, tabla, columna ni migración nuevas; no cambian el cupo de cinco, la compresión, el visor, la búsqueda, el stock ni la base. Las tareas están en `tasks.md`: **T23** (alta de conjunto tolerante, RF-70), **T24** (fotos de prendas y conjuntos) y **T25** (fotos de variantes y notas, más la verificación final).

### Alta de conjunto tolerante (T23, RF-70)

**Causa del fallo.** `pieceChecks(items)` de `frontend/js/views/sets.js` devuelve un `HTMLElement` (`el("p", …)`) cuando la lista está vacía y un arreglo cuando hay prendas. Las dos llamadas hacen `container.replaceChildren(...pieceChecks(items))`: al expandir con `...` un elemento suelto, el navegador lanza `TypeError: … is not iterable`, la hoja queda abierta con «Cargando prendas…» y no se puede crear. Además, `loadPieceOptions` hace `results.filter(...)` sobre lo que devuelve `loadHome`; si la respuesta no trae `results` o no es una lista (lista no disponible), `.filter` truena antes de llegar al selector.

**Arreglo.**
- `pieceChecks` siempre devuelve un arreglo: `[el("p", …)]` en el caso vacío y `items.map(...)` en el resto, para que `...pieceChecks(items)` sea seguro en el alta y en el detalle.
- `loadPieceOptions` normaliza la respuesta: `const results = Array.isArray(data?.results) ? data.results : []`, y recién después filtra `kind === "prenda"`. La lista ausente o con otra forma se trata como «no hay prendas», no como error de la app.
- El texto del estado vacío pasa a ser el de la spec, exacto: «No hay prendas para elegir» (hoy dice «Todavía no hay prendas para elegir.»). En una marca propia el mínimo de una pieza y su mensaje exacto no cambian (RF-39); en terceros el alta vacía sigue permitida (RF-37, RF-48).
- No se toca el orden de validación del alta ni el backend: `POST /api/sets` sigue devolviendo `SET_PIECE_REQUIRED` en propia sin piezas.

### Contrato de fotos (T24)

- **Contextos de agregar:** `photo-add` (tira de prenda o conjunto), `set-create`, `variant-create`, `variant-edit`, `note-create` y `note-add`; cada uno con exactamente dos inputs de imagen, uno con `capture="environment"` y otro sin `capture`. **Ya no existe `photo-replace`**: se retiran sus dos inputs de `frontend/index.html`, el estado `replaceTarget` y su listener en `garment.js`, y `replacePhoto` de `frontend/js/api.js`, que queda sin uso.
- **El área de agregar se dibuja solo si hay cupo** (`photos.length < 5`): deja de renderizarse deshabilitada con «Ya hay cinco fotos»; el aviso de máximo queda como texto, sin botones. Con cinco fotos —también al crear con cinco— no se ofrece agregar. Lo mismo en el alta de conjunto: cuando las fotos elegidas llegan a cinco, los dos botones dejan de mostrarse y queda la etiqueta de conteo.
- **Cada foto ya subida muestra solo «Eliminar»**, con la confirmación de RF-24; se retiran «Sacar foto» y «Elegir de la galería» de cada tarjeta. El backend conserva `PUT /api/photos/<id>` y `photos.quota_after("replace", …)` con sus tests de T4: no se borran, simplemente la interfaz ya no los usa (RF-25).
- **Test de contrato actualizado:** `backend/tests/test_frontend_photo_inputs.py` deja de exigir `photo-replace` y agrega una comprobación de que no queden inputs ni acciones de reemplazo por foto (sin `data-photo-context="photo-replace"`, sin `id="photo-replace-…"` y sin `replacePhoto` en `api.js`). Se escribe antes del frontend y arranca en rojo.

### Variantes y notas (T25)

- **Variante con foto:** en su fila, la foto se muestra con **«Eliminar»** (hoy dice «Quitar») y la confirmación de RF-24; el botón de la variante se rotula **«Eliminar variante»** para no confundir las dos acciones (ya es así en el diálogo y en `docs/design.md`). Ese «Eliminar» quita solo la foto, no la variante (RF-29, RF-33).
- **Hoja de edición de variante:** si la variante ya tiene foto, no se ofrece cámara ni galería (hoy el selector se muestra siempre); se indica que la foto se quita con «Eliminar» desde la fila y después se agrega otra desde la hoja, sin reemplazo. El alta de variante mantiene los dos botones. RF-26, RF-67 no cambian.
- **Notas:** cada foto ya subida muestra solo **«Eliminar»** (hoy dice «Quitar») con confirmación; el área de agregar con los dos botones aparece una sola vez y solo con menos de cinco (RF-23, RF-26, RF-30, RF-33). En el alta, al elegir cinco fotos, los dos botones dejan de ofrecerse (hoy solo cambia la etiqueta), y con cinco no se ofrece agregar tampoco al crear (RF-23, RF-28).
- **Verificación final:** recorrido a 390 px de prendas, conjuntos, variantes y notas, más la regresión de cupo, visor y borrados (RF-62 de la 001; RF-34 a RF-37 de la 004).

### Riesgos del cambio

- **Cinco fotos al crear.** Ocultar el área de agregar al llegar a cinco deja la selección sin forma de corregirla sin cerrar la hoja; es lo que pide RF-21/RF-23 y la selección se rehace abriendo la hoja de nuevo. No se agrega un botón de quitar en el alta.
- **Variante con foto.** Quedan dos acciones parecidas en la misma fila: «Eliminar» (foto) y «Eliminar variante» (variante). Se distinguen por texto, por el diálogo y por la confirmación; el test manual debe comprobar que «Eliminar» no borra la variante ni cambia el cupo de la prenda.
- **Notas.** El alta con cinco fotos y una nota sin tira de fotos con el área de agregar son los dos casos que más se rompen: se verifican a 390 px después de T25.
- **Test de contrato viejo.** `test_frontend_photo_inputs.py` exige hoy `photo-replace`; al escribir primero el contrato nuevo, la suite queda en rojo a propósito hasta que T24 retira los inputs. No se da ninguna tarea por hecha con `pytest` en rojo.
- **Sin cambios de backend ni de modelo.** `PUT /api/photos/<id>`, `photos.quota_after("replace", …)`, la tabla `foto`, `note_photo`, la compresión y el visor quedan igual; si la regresión encuentra un fallo, se corrige el frontend, no el backend.

## Estrategia de tests

- **Primero el test en rojo:** en cada tarea se escribe el test (unitario del servicio o de la API) y se comprueba que falla por la razón correcta antes de escribir el código.
- **pytest** (desde la raíz, `pytest.ini` apunta a `backend/tests`): servicios puros con datos en memoria (árbol, nombres, talles, cupo, compresión) y API con el cliente de Flask y una base SQLite temporal por test, `uploads/` temporal y borrado al final. Cada caso límite de la spec que sea verificable por código tiene su test según la tabla de trazabilidad.
- **Prueba manual en 390 px** (Chrome DevTools MCP): ruta visible, estados vacíos, botones de 44 px, sin scroll horizontal, textos en español. La cámara (RF-21) y RNF-2 se prueban en el Android real del taller.

## Riesgos y decisiones de implementación

- **Borrado: manual y ordenado, no cascada de base.** El servicio calcula primero el subárbol y los conteos, y borra en orden explícito (fotos → variantes → talles → enlaces → prendas → carpetas). Así el aviso coincide con lo que se borra y se evita borrar archivos de fotos que no corresponden; la cascada de SQLAlchemy queda solo como red de seguridad.
- **Unicidad de nombres en Python, no en SQLite.** La clave normalizada (`name_key`) se guarda en columna y se compara en el servicio; `COLLATE NOCASE` no maneja tildes ni ñ y fallaría en RF-55. Además de la validación, índices únicos parciales en la base como respaldo.
- **Unicidad de carpetas con padre nulo.** SQLite permite varios `NULL` en un índice único; por eso la raíz (carpeta dentro de una marca, `parent_id` nulo) se controla con un índice único por (`marca_id`, `name_key`) y el servicio valida en todos los casos.
- **Solo la versión comprimida.** El original del celular nunca se sube tal cual ni se modifica (RF-20). Si la compresión falla, no se escribe nada en `uploads/`.
- **Subida atómica.** La foto se comprime a un archivo temporal y recién se renombra al nombre final cuando está completa; un corte deja solo el temporal, que se borra, y no una foto parcial (RF-23).
- **Archivos de fotos huérfanos.** Al eliminar una foto o una variante con foto se borra el archivo después de confirmar la fila; si el borrado del archivo falla, se avisa y no se considera exitoso. En una baja masiva (marca o carpeta) la fila se borra igual y la respuesta agrega `photo_file_errors` con los archivos que quedaron: es preferible un huérfano avisado a una baja a medias.
- **Rendimiento con 500 prendas (RNF-2).** La lista de carpeta pagina (24 prendas por pedido) y las imágenes usan `loading="lazy"` con `width`/`height` fijos y tamaño por CSS. Si la medición real no llega a 3 segundos, la siguiente medida es una miniatura de 320 px generada al subir, sin tocar el original; eso se decide con la medición, no antes.
- **RNF-3 (actualizar sin perder datos).** La base y `uploads/` quedan fuera del código; el arranque no borra ni recrea tablas existentes (`create_all` solo crea las que faltan).
- **Cambio de esquema en T14.** `create_all` no agrega columnas: la columna `prenda.size_mode` necesita un `ALTER TABLE` idempotente al arrancar y una prueba con una base del esquema anterior. Sin eso, una base real fallaría al consultar la columna nueva. Es el único cambio de modelo de este lote y requiere aprobación explícita antes de implementarse.
- **Conteo de fotos de variantes ignoradas.** RF-35 es el requisito más específico y manda: la variante ignorada no suma al conteo de variantes, pero su foto sí suma al de fotos, porque el archivo se borra. RF-4 y RF-14 no excluyen fotos. Si el usuario prefiere que tampoco cuenten las fotos, se cambia solo `_garment_counts`/`_brand_counts`/`_folder_counts` y sus tests.

## Fuera de alcance

- Stock por variante y talle (spec 002), búsqueda y filtros (spec 003), insumos y notas (spec 004).
- Instalación como app y su service worker (spec 006); uso sin conexión, dos celulares a la vez, historial y exportación quedan fuera de alcance (spec posterior); inicio de sesión (spec 005).
- Papelera: eliminar es definitivo; archivar solo existe para prendas y conjuntos (RF-51).

## Dependencia nueva

- **Pillow** (aprobada por el usuario): única dependencia nueva. Se usa para comprimir en el servidor a un lado mayor de 1600 px sin agrandar y sin guardar el original (RF-20). No se resuelve en el navegador porque el celular enviaría archivos de varios MB, el frontend debería manejar canvas y formatos, y la regla debe cumplirse igual para cualquier cliente. Pillow no agrega build ni framework; se instala con `pip` junto a Flask.
