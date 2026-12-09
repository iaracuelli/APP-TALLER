# Plan 001 · Fichas de prendas y carpetas

> Estado: aprobado. Tecnología y decisiones de implementación de la spec 001 (aprobada en `spec.md`).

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
| `prenda` | `id`, `name`, `name_key`, `kind` (`prenda`/`conjunto`), `description`, `fabric`, `carpeta_id`, `archived` (booleano) | `kind` fijo al crear (RF-37); una carpeta por prenda; nombre sin unicidad (RF-55) |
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
| `photos.can_add(garment_photos)` / `photos.quota_after(action, owner)` | cupo de cinco y efecto de eliminar/reemplazar en prenda o variante | `test_photos.py`: sexta foto rechazada; variante no consume cupo (RF-19, RF-24, RF-25) |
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
| `POST /api/garments/<id>/photos`, `PUT /api/photos/<id>`, `DELETE /api/photos/<id>` | subir, reemplazar y eliminar fotos de prenda (RF-18 a RF-25) |
| `POST /api/garments/<id>/variants`, `PATCH /api/variants/<id>`, `DELETE /api/variants/<id>` | variantes y su foto (RF-26 a RF-30) |
| `POST /api/sets`, `POST /api/sets/<id>/pieces`, `DELETE /api/sets/<id>/pieces/<garment_id>` | crear conjunto y manejar piezas (RF-37 a RF-43, RF-48) |
| `GET /api/garments/<id>/sets` | conjuntos a los que pertenece una prenda (RF-44) |
| `POST /api/garments/<id>/archive`, `POST /api/garments/<id>/unarchive`, `GET /api/archived` | archivo y vista de archivadas (RF-50, RF-51, RF-52) |
| `GET /uploads/<filename>` | sirve las fotos comprimidas |

Las fotos se guardan como `uploads/<uuid>.<ext>` después de comprimir (RF-20) y se borran del disco solo cuando su fila se elimina con confirmación.

## Pantallas del frontend (una página, router por hash)

- **Inicio** (`#/`): accesos a Marcas y a Archivadas; resumen simple.
- **Marcas** (`#/marcas`): listado con tipo visible, alta y renombrado; sin opción de archivar (RF-51); estado vacío en español (RF-36).
- **Carpetas** (`#/marcas/<id>/carpeta/<id>`): ruta completa, subcarpetas, prendas; crear, renombrar, mover y eliminar con confirmación y conteos (RF-7 a RF-14).
- **Ficha** (`#/prendas/<id>`): fotos con placeholder si no hay, descripción, tela, talles, variantes y "aparece en estos conjuntos" (RF-31, RF-36, RF-44).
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

- **Dos botones de foto (T11, RF-21 de la 001 y RF-30 de la 004).** Un solo `<input type="file" accept="image/*">` no alcanza en Android: sin `capture` el selector del sistema ofrece solo la galería, y con `capture` fuerza la cámara; no hay un atributo que ofrezca las dos opciones. Por eso cada lugar donde hoy hay un input pasa a tener **dos inputs ocultos y dos botones de 44 px**: «Sacar foto» (con `capture="environment"`) y «Elegir de la galería» (sin `capture`). Contextos: tira de la ficha de prenda o conjunto (agregar), cada foto de la tira (reemplazar), alta y edición de variante (foto de la variante), alta de conjunto y alta de nota (varias fotos) y nota abierta (agregar foto). Donde el input ya era `multiple` (alta de nota y alta de conjunto), la galería lo conserva y la cámara toma una foto por vez; en los dos casos se respeta el cupo de cinco y los mismos errores. Los dos botones usan el mismo código de subida de hoy (`value = ""` y `click()` sobre el input correspondiente), así que compresión, cupo, `photo_errors` y avisos no cambian. `docs/design.md` deja de decir «Cámara o galería» en la ficha y en Notas y nombra los dos botones, sin tocar colores ni medidas. Un test de contrato en `backend/tests/test_frontend_photo_inputs.py` lee `frontend/index.html` y exige, por contexto, exactamente dos inputs de imagen: uno con `capture="environment"` y otro sin `capture`; se escribe antes del frontend y arranca en rojo.
- **Controles del visor por encima del zoom (T12, RF-61 de la 001).** La foto del visor se transforma con `scale` (1 a 4) y `translate`; al estar transformada, se dibuja por encima de sus hermanos, y la barra con «Cerrar» viene antes en el orden del documento y no tiene `z-index`, así que la foto ampliada la tapa y se queda con el toque. Los controles anterior/siguiente sí tienen `z-index: 1`, pero comparten el problema cuando la foto se agranda sobre ellos. La corrección es de capas, sin tocar la lógica del zoom: `.viewer` aísla su contexto de apilado (`isolation: isolate`), la barra y las flechas suben a una capa por encima de `.viewer-photo` y de `.viewer-image` (`z-index`, con la barra en `position: relative`), y los controles declaran `pointer-events: auto` mientras la foto queda debajo. No se agranda ni se achica ningún control, no se cambia el `transform-origin` ni los topes 1–4, y no se agrega un overlay que tape la foto. Se verifica en Chrome DevTools con `transform: scale(4)` aplicado por `evaluate` sobre `#viewer-image` (y `document.elementFromPoint` en el centro de «Cerrar»), y a mano en el Android real con zoom 2× y 4×.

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

## Fuera de alcance

- Stock por variante y talle (spec 002), búsqueda y filtros (spec 003), insumos y notas (spec 004).
- Instalación como app, service worker, uso sin conexión, dos celulares a la vez, inicio de sesión, historial y exportación (spec 005).
- Papelera: eliminar es definitivo; archivar solo existe para prendas y conjuntos (RF-51).

## Dependencia nueva

- **Pillow** (aprobada por el usuario): única dependencia nueva. Se usa para comprimir en el servidor a un lado mayor de 1600 px sin agrandar y sin guardar el original (RF-20). No se resuelve en el navegador porque el celular enviaría archivos de varios MB, el frontend debería manejar canvas y formatos, y la regla debe cumplirse igual para cualquier cliente. Pillow no agrega build ni framework; se instala con `pip` junto a Flask.
