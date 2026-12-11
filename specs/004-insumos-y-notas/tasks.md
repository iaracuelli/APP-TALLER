# Tareas 004 · Insumos y notas

> Seis tareas (T0 a T5), en orden y sin mezclar áreas: modelo y servicios puros → API de insumos → API de notas y fotos → interfaz de Insumos y Notas → barra inferior y validación → edición de insumos y notas (RF-45 a RF-60). El cambio de fotos del 11/12/2026 no agrega tareas acá: se implementa en **T24 y T25 de `specs/001-fichas-y-carpetas/tasks.md`** (ver «Cambio de campo: solo «Eliminar» por foto y un único lugar para agregar»).
> Cada tarea empieza por sus tests y termina con `pytest` en verde. **Ninguna tarea se da por hecha con `pytest` en rojo.**
> Al cerrar cada tarea se actualiza `MEMORY.md` (estado, decisiones nuevas con su porqué y errores a evitar), sin marcar como hechas las tareas siguientes.

---

## T0 · Modelo de insumos y notas, y servicios puros

**Objetivo:** crear las tres tablas nuevas sin tocar `foto` ni migrar datos, y escribir `supplies.py` y `notes.py` con toda la validación, el orden y los conteos de la spec, probados sin base.

**RF:** RF-1 (lista única y forma de los datos), RF-3 (insumo nuevo sin tilde), RF-4, RF-5, RF-6, RF-7, RF-8 (validación de nombre y cantidad), RF-9 (repetidos permitidos), RF-13 y RF-14 (conteo de comprados), RF-16 (nota con título, texto y fotos propias), RF-19, RF-20, RF-21, RF-22 (validación de título y texto), RF-27 (cupo de cinco y orden de alta), RF-28 (sexta foto), RF-43 y RF-44 (orden de las dos listas).

**Archivos:** `backend/models.py` (`Supply`, `Note`, `NotePhoto`), `backend/services/supplies.py` (nuevo), `backend/services/notes.py` (nuevo), `backend/services/errors.py` (errores de validación), `backend/app.py` (solo el import de las tablas para que `create_all` las cree), `backend/tests/test_supplies.py` (nuevo), `backend/tests/test_notes.py` (nuevo), `backend/tests/test_supplies_notes_model.py` (nuevo).

**Tests primero:**
- `test_supplies.py` (puro, sin base): `normalize` con «  Elástico  » y « 2 metros » (recorta), «Ñandú 100 %» y «1/2 metro» (conserva), nombre y cantidad vacíos o con solo espacios, 80/81 y 40/41 caracteres, cantidades «un poco» y «3 botones»; dos insumos con el mismo nombre y la misma o distinta cantidad no se rechazan; `sort_supplies` con pendientes y comprados intercalados (pendientes primero y orden de alta estable al tildar); `bought_count` con 0, 1 y 3; `next_position` con lista vacía y con huecos.
- `test_notes.py` (puro, sin base): `normalize` con título vacío y con solo espacios, título de 80/81, texto vacío, texto de 2000/2001 contando cada `\n` como un carácter, recorte de extremos y conservación de los saltos intermedios; `can_add_photo` con 0, 4, 5 y 6; `next_photo_position` con y sin fotos; `sort_photos` conserva el orden de alta y `first_photo` devuelve la primera; quitar una del medio no cambia el orden de las otras; `sort_notes` con tres fechas y con dos fechas iguales (desempata por `id` descendente); dos notas con el mismo título no se rechazan; `photo_count` con 0, 1 y 5.
- `test_supplies_notes_model.py` (base temporal): `bought` arranca en falso y `position` empieza en 1; una segunda fila de `note_photo` con el mismo `filename` da `IntegrityError`; `note_photo` exige una `note` existente; `position` menor que 1 se rechaza; borrar una nota no borra prendas ni fotos de prendas; arrancar la app sobre una base con marca, carpeta, prenda y fotos no pierde nada, agrega las tres tablas vacías y deja `foto` y su CHECK como estaban.

**Hecho cuando:**
- [x] `pytest` en verde con los tres archivos nuevos y todos los tests anteriores siguen pasando.
- [x] `supplies.py` y `notes.py` no importan Flask ni SQLAlchemy y no tienen umbrales duplicados: el cupo sale de `photos.MAX_PHOTOS`.
- [x] Los límites se aceptan y rechazan exactamente en 80/81, 40/41, 80/81 de título y 2000/2001 de texto, contando los saltos de línea.
- [x] Los repetidos de insumos y de títulos de notas se aceptan como filas distintas.
- [x] El modelo crea `supply`, `note` y `note_photo` sobre una base existente sin migrar ni borrar datos y sin cambiar la tabla `foto`.
- [x] El orden de insumos (pendientes primero y por alta) y el de notas (última creada primero, estable al agregar o quitar fotos) quedan fijados por tests.
- [x] `MEMORY.md` actualizado con el estado, la decisión de `note_photo` separada y los errores a evitar.

---

## T1 · API de insumos

**Objetivo:** listar, agregar, tildar, destildar, borrar y limpiar comprados desde la API, con confirmaciones, conteos y errores en español, sin tocar stock ni búsqueda.

**RF:** RF-1 (lista única y cantidad tal como se escribió), RF-2 (listado con nombre, cantidad y tilde), RF-3 (alta sin tilde), RF-4, RF-5, RF-6, RF-7, RF-8 (rechazos y recorte), RF-9 (repetidos), RF-10 (tildar sin confirmación), RF-11 (destildar), RF-12 (borrar con confirmación), RF-13 («Limpiar comprados» con conteo y confirmación), RF-14 (conteo para saber si la acción se ofrece), RF-40 (no afecta stock ni conteos), RF-42 (sin autor ni historial) y RF-43 (orden de la lista).

**Archivos:** `backend/app.py` (rutas `GET/POST /api/supplies`, `PATCH` y `DELETE /api/supplies/<id>`, `GET /api/supplies/clear-preview`, `DELETE /api/supplies/bought`), `backend/services/errors.py` (errores de insumo), `backend/tests/test_supplies_api.py` (nuevo).

**Tests primero:**
- En `test_supplies_api.py`: la lista vacía devuelve `supplies: []` y `counts` en 0; agregar «Elástico» con «2 metros» responde 201, `bought: false` y aparece al final; «  Elástico  » y « 2 metros » se guardan recortados (RF-6); nombre y cantidad vacíos o con solo espacios se rechazan con su mensaje y no agregan nada (RF-4, RF-5); nombre de 80 se acepta y de 81 se rechaza con «el máximo es 80 caracteres» (RF-7); cantidad de 40 se acepta y de 41 se rechaza con «el máximo es 40 caracteres» (RF-8); dos «Elástico» con la misma cantidad y con distinta cantidad quedan como dos filas (RF-9); tildar y destildar no piden confirmación, cambian el grupo y siguen igual al volver a listar (RF-10, RF-11); borrar sin `confirm` responde 409 y no borra, con `confirm=true` borra solo ese insumo (RF-12); con tres comprados y dos pendientes, la vista previa informa 3, el `DELETE` sin confirmar responde 409 con `counts.bought: 3` y no borra, y al confirmar quedan los dos pendientes (RF-13); la lista ordena pendientes primero y por alta, y tildar no cambia el orden del resto (RF-43); cargar insumos no cambia el stock, los estados ni los conteos de marcas, carpetas y prendas (RF-40); un insumo con la palabra «vestido» no aparece en `GET /api/search?q=vestido` (RF-39, parte de insumos); ninguna respuesta trae autor ni historial (RF-42).
- Se agregan tests de 404 para un insumo inexistente y de `bought` no booleano.

**Hecho cuando:**
- [x] `pytest` en verde con `test_supplies_api.py` y el resto de la suite.
- [x] La lista respeta el orden de RF-43 y devuelve `counts.pending` y `counts.bought`.
- [x] Alta, tilde, destilde, borrado y limpieza responden con los códigos y mensajes de la spec; ningún borrado ocurre sin `confirm=true`.
- [x] «Limpiar comprados» informa el número exacto y conserva los pendientes; sin comprados devuelve 0 y no borra nada.
- [x] Los repetidos se aceptan y los mensajes de máximo son exactamente «el máximo es 80 caracteres» y «el máximo es 40 caracteres».
- [x] Los insumos no cambian stock, estados, conteos ni resultados de búsqueda, y no hay autor ni historial.
- [x] `MEMORY.md` actualizado con el contrato de insumos y las decisiones de confirmación.

---

## T2 · API de notas y fotos de nota

**Objetivo:** listar, abrir, crear y borrar notas; agregar y quitar fotos con el cupo de cinco, compresión a 1600 px y subida atómica; y demostrar que las fotos de nota son independientes de prendas, marcas, carpetas y búsqueda.

**RF:** RF-16 (nota y fotos propias), RF-17 (lista con título y primera foto), RF-18 (alta con título, texto y fotos), RF-19, RF-20, RF-21, RF-22 (validación), RF-23 (detalle con texto y tira), RF-24 (borrar con conteo de fotos), RF-26 (quitar foto con confirmación), RF-27 (cupo y orden de alta), RF-28 (sexta foto), RF-29 (compresión a 1600 sin agrandar ni guardar el original), RF-31 (archivo que no es imagen), RF-32 (subida cortada sin foto parcial), RF-33 (sin reemplazo de foto; el título y el texto se editan recién en T5), RF-39 (fuera de la búsqueda), RF-40 (no afecta stock ni conteos), RF-41 (se conserva al borrar o archivar prendas, variantes, marcas y carpetas), RF-42 (sin autor ni historial), RF-44 (orden de notas), RNF-3 (las notas y sus fotos sobreviven a una actualización) y RNF-4 (una sola versión comprimida por foto).

**Archivos:** `backend/app.py` (`GET /api/notes`, `GET /api/notes/<id>`, `POST /api/notes`, `GET /api/notes/<id>/deletion-preview`, `DELETE /api/notes/<id>`, `POST /api/notes/<id>/photos`, `DELETE /api/notes/<id>/photos/<photo_id>` y helpers de lectura/borrado), `backend/services/errors.py` (errores de nota), `backend/tests/test_notes_api.py` (nuevo), `backend/tests/test_note_photos_api.py` (nuevo), `backend/tests/test_notes_independence.py` (nuevo).

**Tests primero:**
- `test_notes_api.py`: crear una nota solo con título; una con texto y dos fotos; título «  Lista de compras  » se guarda recortado; título vacío y con solo espacios se rechaza con «el título es obligatorio»; título de 80 se acepta y de 81 se rechaza con «el máximo es 80 caracteres»; texto de 2000 con saltos se acepta y de 2001 se rechaza con «el máximo es 2000 caracteres»; texto vacío queda vacío; dos notas con el mismo título se aceptan; la lista devuelve la última creada primero y la miniatura es la primera foto del orden de alta (RF-44, RF-17); una nota sin fotos trae `photo: null`; abrir una nota trae título, texto completo con saltos y fotos ordenadas (RF-23); una nota sin texto trae `text: ""`; una nota sin fotos trae `photos: []`; borrar una nota con tres fotos informa 3 en la vista previa, sin `confirm` responde 409 y no borra, con `confirm=true` borra la nota y sus filas (RF-24); una nota sin fotos también pide confirmación; agregar o quitar fotos no cambia el lugar de la nota en la lista (RF-44); no hay ruta para reemplazar fotos (RF-33) —la edición de título y texto llega en T5, no acá—; ninguna respuesta trae autor ni historial (RF-42).
- `test_note_photos_api.py`: crear una nota con cinco fotos; la sexta en el alta no se guarda y la respuesta informa «el máximo es cinco», pero la nota se crea con las cinco válidas (RF-28); agregar una sexta a una nota creada responde 409 y no guarda (RF-28); quitar una foto del medio con confirmación deja las otras dos en el mismo orden y libera un lugar; quitar la única foto deja la nota sin tira y con lugar para agregar (RF-26); quitar sin `confirm` responde 409 y no borra; una foto de otra nota responde 404; una foto de 3000 px queda en 1600 px de lado mayor y una de 800 px queda igual (RF-29); el archivo original del celular sigue intacto; se guarda un solo archivo por foto y la miniatura y el visor usan la misma `url` (RNF-4); subir un PDF o un `.txt` responde `INVALID_IMAGE` y no agrega la foto (RF-31); simular una subida cortada no deja archivo parcial ni fila y permite reintentar (RF-32); al crear una nota con título, texto y un archivo inválido, la nota se crea, el título y el texto se conservan y la respuesta trae el error de esa foto (RF-31, RF-32); el intento de agregar sin archivo responde `PHOTO_REQUIRED`.
- `test_notes_independence.py`: una nota con cinco fotos y una prenda con cinco fotos conviven; la sexta de la prenda sigue rechazándose y `GET /api/brands/<id>/deletion-preview` cuenta solo las fotos de la prenda (RF-16); eliminar una marca con carpetas y prendas, una prenda, una variante, o archivar/desarchivar una prenda deja la nota, su texto y sus fotos iguales (RF-41); cargar notas no cambia stock, estados, conteos ni totales de prendas, marcas y carpetas (RF-40); una nota con la palabra «vestido» no cambia `GET /api/search?q=vestido` ni agrega filtros (RF-39); actualizar la app con notas con y sin fotos conserva todo (RNF-3, parte de notas).

**Hecho cuando:**
- [x] `pytest` en verde con los tres archivos nuevos y el resto de la suite.
- [x] Se crean notas solo con título, con texto y con cinco fotos; los límites 80/81 y 2000/2001 y el recorte funcionan con saltos de línea.
- [x] La lista ordena por alta descendente, trae la primera foto y no trae todas las fotos; el detalle sí trae la tira ordenada.
- [x] El alta conserva título y texto si una foto falla, guarda las válidas e informa el motivo; la subida cortada no deja foto parcial y se puede reintentar desde la nota creada.
- [x] La sexta foto se rechaza con 409 y «el máximo es cinco»; quitar una foto pide confirmación, libera cupo y conserva el orden.
- [x] Cada foto se guarda solo comprimida a 1600 px, sin agrandar, sin original y sin copia extra; la miniatura y el visor usan la misma `url`.
- [x] Las fotos de nota no consumen el cupo de una prenda, no suman a los conteos de la 001 y sobreviven a borrar o archivar prendas, variantes, marcas y carpetas.
- [x] Inicio no busca ni filtra insumos ni notas, y las notas no cambian stock ni conteos.
- [x] `MEMORY.md` actualizado con el contrato de notas, el modelo de `note_photo` y los errores a evitar.

---

## T3 · Interfaz de Insumos y Notas

**Objetivo:** que las dos secciones se puedan usar completas desde el celular: listas, altas, tilde, borrados, notas con texto y fotos, visor compartido y estados vacíos, siguiendo `docs/design.md`.

**RF:** RF-1 (cantidad visible tal cual), RF-2 (lista de insumos), RF-3 (alta), RF-6 (recorte y textos especiales), RF-10, RF-11 (tilde y destilde), RF-12 (borrar con confirmación), RF-13 (limpiar comprados con conteo), RF-14 (acción solo con comprados), RF-15 (vacío «Todavía no hay insumos»), RF-17 (lista de notas con miniatura), RF-18 (alta de nota), RF-19, RF-20, RF-21, RF-22 (errores visibles), RF-23 (detalle sin texto, sin tira y con agregar), RF-24 (borrar nota con conteo), RF-25 (vacío «Todavía no hay notas»), RF-26 (quitar foto), RF-27 (agregar hasta cinco), RF-28 (aviso de máximo), RF-30 (cámara o galería), RF-31 y RF-32 (avisos y reintento), RF-33 (sin reemplazo de foto; la edición de título y texto llega en T5), RF-34, RF-35, RF-36, RF-37 (visor compartido), RF-42 (sin autor ni historial), RF-43 y RF-44 (orden visible), RNF-1 (390 px y 44 px), RNF-2 (español) y RNF-4 (visor con la misma versión).

**Archivos:** `frontend/index.html` (hojas `supply-create-sheet` y `note-create-sheet`, entrada `note-photo-add-input`), `frontend/js/api.js` (insumos, notas, fotos de nota), `frontend/js/router.js` (`#/insumos`, `#/notas`, `#/notas/<id>`), `frontend/js/views/supplies.js` (nuevo), `frontend/js/views/notes.js` (nuevo), `frontend/js/ui.js` (íconos nuevos y helpers si hacen falta), `frontend/css/styles.css` (filas, tilde, lista y detalle de nota, tira de fotos), `frontend/js/photo-viewer.js` (sin cambios; solo se importa).

**Tests primero:** no aplica pytest. Antes de tocar el CSS se anota la lista de casos a revisar a 390 px: (1) Insumos vacío, (2) Insumos con pendientes y comprados, (3) «Limpiar comprados» con tres comprados, (4) nota solo con título, (5) nota con texto y tres fotos, (6) nota sin texto y sin fotos, (7) nota con cinco fotos sin acción de agregar, (8) error de foto inválida al crear, (9) visor con anterior/siguiente y «Cerrar». Se pasa `node --check` sobre `router.js`, `api.js`, `ui.js`, `supplies.js` y `notes.js` antes de abrir el navegador.

**Hecho cuando:**
- [x] Insumos lista con nombre, cantidad y tilde; el alta pide nombre y cantidad y muestra los errores de la API; tildar y destildar mueve la fila sin confirmación; borrar y «Limpiar comprados» piden confirmación y la limpieza informa cuántos borra; la acción no aparece sin comprados y el vacío dice «Todavía no hay insumos».
- [x] Notas lista con título y miniatura de la primera foto; una nota sin fotos se ve solo con su título; el vacío dice «Todavía no hay notas».
- [x] El alta de nota pide título, permite texto y hasta cinco fotos con cámara o galería; si una foto falla, el título y el texto se conservan, la nota se crea y se avisa el motivo; se puede reintentar desde el detalle.
- [x] El detalle muestra título, texto completo con saltos y tira de fotos; sin texto no muestra la sección y sin fotos no muestra tira ni placeholder, pero sí el área de agregar mientras haya menos de cinco; con cinco no se ofrece. *(Desde T25 cada foto ya subida muestra solo «Eliminar» y el área de agregar tiene los dos botones una sola vez.)*
- [x] Tocar una foto abre el visor existente con la lista de la nota; «Cerrar» vuelve a la nota y anterior/siguiente cambian de foto sin cerrarlo (probado a 390 px).
- [ ] RF-37 (zoom de dos dedos): implementado reutilizando `photo-viewer.js`, pero la prueba táctil sigue pendiente en el Android real y no se marca como verificada.
- [x] Quitar una foto pide confirmación, conserva el orden y libera cupo; borrar la nota informa cuántas fotos se pierden y vuelve a la lista.
- [x] No hay acciones para editar título/texto todavía (la edición llega en T5), ni para reemplazar foto, ni autor, fecha o historial visibles.
- [x] A 390 px las pantallas de Insumos y Notas no se desplazan de costado y las filas, tildes, campos y botones miden al menos 44 px; todos los textos están en español.
- [x] `node --check` en verde y `MEMORY.md` actualizado con las decisiones de interfaz y los casos revisados.

---

## T4 · Barra inferior de cuatro secciones, `docs/design.md` y validación a 390 px

**Objetivo:** dejar la barra inferior con Inicio, Marcas, Insumos y Notas en todas las pantallas principales, ocultarla en visor, hojas y diálogos, documentar el diseño final y validar el conjunto a 390 px.

**RF:** RF-38 (cuatro secciones, activa visible, desde cualquier pantalla principal y oculta en visor/hojas/diálogos), RF-42 (sin autor ni historial en la revisión final), RNF-1 (390 px y 44 px), RNF-2 (español), RNF-3 (actualizar la app conserva insumos, notas y fotos) y RNF-4 (el visor usa la misma versión comprimida).

**Archivos:** `frontend/index.html` (cuatro ítems y sus íconos), `frontend/js/ui.js` (`setShell` con cuatro secciones y clase de `body` para ocultar la barra con diálogos abiertos), `frontend/js/views/*.js` (estado activo de cada pantalla), `frontend/css/styles.css` (grilla de cuatro, barra oculta con diálogo abierto), `docs/design.md` (Insumos, Notas y barra final).

**Tests primero:** no aplica pytest. Antes de cambiar la barra se busca en el frontend y en los tests si algo asume dos ítems (`nav-brands`, `nav-insumos`, `nav-notas`) y se pasa `node --check` sobre los módulos tocados. La revisión manual se hace con `emulate({viewport: "390x844x3,mobile,touch"})` en Inicio, Marcas, una marca, una carpeta, una ficha, Insumos, Notas, una nota y Archivadas, y con el visor y una hoja abiertos.

**Hecho cuando:**
- [x] La barra muestra Inicio, Marcas, Insumos y Notas, con la sección activa marcada y `aria-current="page"`; se puede pasar de una a otra desde todas las pantallas principales.
- [x] Marcas, una marca, una carpeta, una ficha y Archivadas marcan Marcas; una nota marca Notas; Inicio e Insumos marcan lo suyo.
- [x] El visor de fotos, las hojas de alta y los diálogos de confirmación no muestran la barra; al cerrarlos vuelve a mostrarse.
- [x] A 390 px las cuatro secciones se ven completas, sin desplazamiento de costado y con al menos 44 px de área táctil cada una; todos los textos están en español.
- [x] `docs/design.md` describe Insumos (lista, alta, tilde, limpiar comprados, vacío), Notas (lista con miniatura, alta, detalle, fotos, visor, borrado con fotos, vacío) y la barra final de cuatro secciones oculta en visor, hojas y diálogos.
- [x] Actualizar la app con insumos pendientes y comprados y con notas con y sin fotos conserva todo, y el visor muestra la misma versión de hasta 1600 px que la miniatura (RNF-3, RNF-4).
- [x] `pytest` en verde con toda la suite, sin tests de la barra ni de la 001 a la 003 rotos.
- [x] `MEMORY.md` actualizado con el estado final de la spec 004, las decisiones de navegación y los pendientes de prueba en el Android real.

---

## T5 · Edición de insumos y notas

**Objetivo:** poder corregir el nombre y la cantidad de un insumo y el título y el texto de una nota sin borrar y volver a crear, con las mismas validaciones y mensajes del alta, sin confirmación, sin historial y sin mover la fila ni perder las fotos; y actualizar `docs/design.md` antes de implementar para que la guía no contradiga la edición.

**RF:** RF-45 (editar un insumo con los valores ya escritos), RF-46, RF-47 (nombre y cantidad obligatorios al editar), RF-48 (mismas reglas de recorte y cantidad como texto libre), RF-49, RF-50 (máximos 80/81 y 40/41 al editar), RF-51 (conserva la tilde y el lugar), RF-52 (editar una nota con los valores ya escritos, sin tocar fotos ni fecha de alta), RF-53 (título obligatorio al editar), RF-54 (mismas reglas de título y texto, incluida la normalización de los finales de línea), RF-55, RF-56 (máximos 80/81 y 2000/2001 al editar), RF-57 (misma posición, mismas fotos, misma miniatura), RF-58 (la edición no toca las fotos), RF-59 (sin confirmación ni historial) y RF-60 («Editar» en el menú de la fila y en el detalle de la nota, 44 px, cerrar sin confirmar no guarda). RNF-1 (390 px y 44 px) y RNF-2 (español) en las hojas nuevas.

**Archivos:** `docs/design.md` (primero: «Editar» en el menú de la fila de Insumos, «Editar» en el detalle de Notas, las dos hojas de edición y la aclaración de que no hay reemplazo de foto ni autor/fecha de modificación/historial), `backend/app.py` (`PATCH /api/supplies/<id>` con `name`/`quantity` y `PATCH /api/notes/<id>` con `title`/`text`), `backend/tests/test_supplies_api.py` y `backend/tests/test_notes_api.py` (tests nuevos de edición), `frontend/index.html` (hojas de edición de insumo y de nota), `frontend/js/api.js` (llamadas de edición), `frontend/js/views/supplies.js` (hoja de edición y «Editar» en el menú de la fila), `frontend/js/views/notes.js` (hoja de edición y «Editar» en el detalle), `frontend/css/styles.css` (hojas de edición y áreas táctiles).

**Tests primero:**
- API de insumos, en `test_supplies_api.py`: `PATCH` con `{name, quantity}` nuevos responde con los valores nuevos y el insumo sigue existiendo (RF-45); nombre o cantidad vacíos y con solo espacios se rechazan con «el nombre es obligatorio» y «la cantidad es obligatoria» y el insumo conserva los dos valores que tenía (RF-46, RF-47); nombre de 80 se acepta y de 81 se rechaza con «el máximo es 80 caracteres» sin cambiar nada, y cantidad de 40 se acepta y de 41 se rechaza con «el máximo es 40 caracteres» sin cambiar nada (RF-49, RF-50); «  Elástico  » y « 2 metros » editados se guardan recortados y «1/2 metro» y «un poco» quedan tal cual (RF-48); editar un insumo comprado lo deja comprado y en el mismo lugar del grupo, y uno pendiente sigue pendiente y en su lugar, comparando el orden de `GET /api/supplies` antes y después (RF-51); la edición no pide confirmación y no deja autor ni historial (RF-59); un id inexistente responde 404 `SUPPLY_NOT_FOUND`.
- API de notas, en `test_notes_api.py`: `PATCH` con `{title, text}` nuevos cambia los dos y la lista muestra el título nuevo (RF-52); título vacío o con solo espacios se rechaza con «el título es obligatorio» y la nota conserva su título y su texto, y dejar el texto vacío se acepta (RF-53, RF-54); título de 80 se acepta y de 81 se rechaza con «el máximo es 80 caracteres» sin cambiar nada, y texto de 2000 se acepta y de 2001 se rechaza con «el máximo es 2000 caracteres» sin cambiar nada, contando los saltos (RF-55, RF-56); un texto que llega con los finales de línea que envía el navegador se guarda con un salto simple por línea y 2000/2001 se resuelven con ese conteo (RF-54); editar una nota con dos fotos conserva fotos, `photo_count`, miniatura, `created_at` y su lugar en la lista: se comparan las respuestas de detalle y de lista antes y después (RF-52, RF-57, RF-58); no hay forma de agregar, quitar ni reemplazar fotos desde la edición (RF-58); la edición responde sin pedir confirmación y sin autor, fecha de modificación ni historial (RF-59); un id inexistente responde 404 `NOTE_NOT_FOUND`.

**Hecho cuando:**
- [x] `docs/design.md` está actualizado **antes** de implementar: Insumos con «Editar» en el menú de la fila y su hoja, Notas con «Editar» en el detalle y su hoja, y sigue diciendo que no hay reemplazo de foto ni autor, fecha de modificación o historial.
- [x] «Editar» está en el menú de acciones de cada fila de insumo y en el detalle de cada nota, con al menos 44 px de área táctil a 390 px, y abre la hoja con el nombre y la cantidad o el título y el texto ya escritos.
- [x] Cerrar la hoja de edición sin confirmar no guarda nada: el insumo y la nota quedan con sus valores, sus fotos y su lugar.
- [x] Las validaciones y los mensajes son idénticos al alta: vacíos, 80/81, 40/41, 80/81 de título, 2000/2001 de texto contando cada salto y normalización de los finales de línea; un error no guarda ningún cambio.
- [x] Editar no reordena ni cambia la tilde de «comprado», la fecha de alta, las fotos, su orden ni la miniatura de la lista.
- [x] Guardar una edición no pide confirmación y la interfaz no muestra autor, fecha de modificación ni historial.
- [x] No quedan frases en `plan.md`, `tasks.md` ni `docs/design.md` que digan que editar está fuera de alcance o que se resuelve borrando y volviendo a crear.
- [x] `pytest` en verde con toda la suite, incluidos los tests nuevos de edición.
- [x] Verificación a 390 px de las dos hojas de edición, sin desplazamiento de costado y con textos en español.
- [x] `MEMORY.md` actualizado con el contrato de edición y los errores a evitar.

**Resultado:** T5 cerrada. `pytest` 486 en verde (462 anteriores + 24 nuevos de edición). A 390 px se verificaron «Editar» (48 px) en el menú de la fila y en el detalle, las hojas precargadas, el cierre sin guardar y las validaciones de nombre/título vacíos; las hojas no se desplazan de costado.

---

## Corrección de campo: dos botones de foto (cámara y galería)

**RF-30 no se duplica.** La corrección se implementa en la tarea **T11 de la spec 001** (`specs/001-fichas-y-carpetas/tasks.md`), porque el componente de fotos es compartido: los mismos dos botones —«Sacar foto» y «Elegir de la galería»— se usan en prendas, variantes y notas, y duplicar la tarea dejaría dos lugares donde arreglar lo mismo. En la 004 no se agrega una tarea nueva: el alta de nota y la nota abierta se re-verifican con la prueba manual descripta en T11 (pasos 4 y 5) y con el test de contrato `backend/tests/test_frontend_photo_inputs.py`, que incluye los contextos `note-create` y `note-add`.

**Alcance en esta spec:** RF-30 (dos acciones separadas al crear una nota y al agregar una foto a una nota abierta), sin cambios en el cupo de cinco (RF-27, RF-28), en la compresión (RF-29) ni en la ausencia de reemplazo de foto (RF-33). La trazabilidad de RF-30 en `spec.md` apunta a T11 de la 001. El visor de notas hereda además la corrección del visor de la 001 (T12: «Cerrar» por encima del zoom).

---

## Cambio de campo: solo «Eliminar» por foto y un único lugar para agregar (11/12/2026)

**No se agregan tareas en la 004: RF-23, RF-26, RF-28, RF-30 y RF-33 se implementan en T24 y T25 de `specs/001-fichas-y-carpetas/tasks.md`.** El componente de fotos es compartido con prendas, conjuntos y variantes, y duplicar la tarea dejaría dos lugares donde arreglar lo mismo.

- **T24 (001)** deja el contrato de fotos: dos inputs por contexto de agregar (`photo-add`, `set-create`, `variant-create`, `variant-edit`, `note-create`, `note-add`), sin `photo-replace`, y cada foto ya subida con una sola acción, «Eliminar». El test de contrato `backend/tests/test_frontend_photo_inputs.py` cubre los contextos `note-create` y `note-add`; no se duplica acá.
- **T25 (001)** hace el cambio de interfaz de las notas y la verificación final: en el detalle, cada foto ya subida muestra solo «Eliminar» (con confirmación) y el área de agregar tiene los dos botones una sola vez, solo con menos de cinco; en el alta, al elegir cinco fotos los dos botones dejan de ofrecerse; una nota sin fotos conserva el área de agregar y una nota con cinco no ofrece agregar (RF-23, RF-26, RF-28, RF-30, RF-33).
- **En esta spec solo queda la verificación de notas dentro de T25:** recorrido a 390 px de una nota creada con cinco, una nota abierta con cinco, una nota a la que se le quita la última foto y una nota sin fotos, más la regresión del visor (RF-34 a RF-37) y del borrado con conteo de fotos (RF-24).
- **No cambian** el cupo de cinco (RF-27, RF-28), la compresión a 1600 px (RF-29), el visor (RF-34 a RF-37), el backend, el modelo (`note_photo` sigue con su tabla propia) ni `docs/design.md`, que ya describe este flujo y quedó aprobado el 11/12/2026.

---

## Al cerrar cada tarea

- `pytest` en verde antes de marcar los criterios; con rojo, la tarea no está hecha.
- Actualizar `MEMORY.md`: estado, decisiones nuevas (con su porqué) y errores a evitar; máximo ~50 líneas.
- Si aparece una regla permanente (por ejemplo, que las fotos de nota viven en su propia tabla), proponerla para `AGENTS.md` en lugar de dejarla en la memoria.
- No adelantar tareas: la barra de cuatro secciones se cambia en T4, no antes; la UI de Insumos y Notas no se mezcla con la API de T1 y T2; la edición (API, hojas y `docs/design.md`) es T5 y no se adelanta en T1 a T4.
