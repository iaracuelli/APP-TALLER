# Tareas 001 · Fichas de prendas y carpetas

> 26 tareas (T0 a T25): T0 a T18 implementadas, incluidas las cinco de los cambios de campo del 09/12/2026 (T14 a T18), aprobados el 10/12/2026; **T19 quedó verificada en local y pendiente de la prueba en Android** (corrección de campo del 10/12/2026). **T20, T21, T22 y T23 implementadas y verificadas en local**; T22 cierra el cambio de conjuntos y T23 el alta tolerante, ambos aprobados por QA el 10/12/2026 y 11/12/2026. **T24 implementada y verificada en local** (cambio de fotos de prendas y conjuntos, aprobado el 11/12/2026) y **T25 implementada y verificada en local** (variantes, notas y verificación final); el cambio de fotos y de alta tolerante queda completo en local. Se hacen en orden: cada una deja `pytest` en verde y la app usable.
> **Ninguna tarea se da por hecha con `pytest` en rojo.** La última de las originales (T9, rendimiento) es la recortable si hay que reducir alcance: las nueve anteriores funcionan sin ella. De las nuevas, T18 es la de integración; T15 y T16 se detallan en `specs/003-busqueda-y-filtros/tasks.md` para no duplicar el mismo componente.

---

## T0 · Base del proyecto ✅

**Objetivo:** dejar la app Flask arrancando con la base, la carpeta de subidas y pytest configurados, sin ninguna función de negocio.

**RF:** ninguno (habilita todo el resto y es la base de RNF-3).

**Archivos:** `requirements.txt`, `pytest.ini`, `backend/config.py`, `backend/db.py`, `backend/models.py` (vacío), `backend/app.py` (`create_app()` y `GET /`), `frontend/index.html` (esqueleto), `frontend/css/styles.css` (vacío), `backend/tests/conftest.py`, `.gitignore`, `uploads/.gitkeep`.

**Tests primero:** `backend/tests/test_base.py` con (1) `GET /` responde 200 y contiene "App del Taller"; (2) la app se crea con una base temporal y las tablas se crean sin error; (3) `uploads/` configurable apunta a la carpeta temporal del test. `conftest.py` con fixtures `app`, `client` y base por test.

**Hecho cuando:**
- [x] `pytest` corre en verde con los 3 tests de `test_base.py`.
- [x] `flask --app backend.app run` levanta y `GET /` devuelve el esqueleto.
- [x] La base y `uploads/` quedan fuera de git y no se borran al arrancar.
- [x] `requirements.txt` fija flask, flask-sqlalchemy, pytest y pillow.

---

## T1 · Marcas ✅

**Objetivo:** crear, listar y renombrar marcas con tipo fijo y nombres validados, y eliminarlas pidiendo confirmación.

**RF:** RF-1, RF-2, RF-3, RF-4 (marca vacía; el conteo con contenido se completa en T2), RF-53 (marca), RF-54, RF-55 (marca), RF-56, RF-57, RF-59.

**Archivos:** `backend/models.py` (`marca`), `backend/services/names.py`, `backend/services/errors.py`, `backend/app.py` (rutas `/api/brands`), `frontend/js/api.js`, `frontend/js/views/brands.js` (mínimo, listado y alta), `backend/tests/test_names.py`, `backend/tests/test_brands_api.py`.

**Tests primero:** `test_names.py`: recorte (" Vestidos " → "Vestidos"), vacío y solo espacios, clave sin distinguir mayúsculas, "Bebé" ≠ "Bebe", 80 aceptado y 81 rechazado, "Ñandú Béis 100 %" igual. `test_brands_api.py`: crear propia y de terceros, nombre vacío, nombre repetido con otro caso, renombrar conservando el tipo, borrar marca vacía pide confirmación y no borra sin confirmar, ninguna respuesta expone autor ni historial.

**Hecho cuando:**
- [x] `pytest` en verde con los tests de nombres y de marcas.
- [x] Crear una marca con `""` y con `"   "` devuelve el mensaje "el nombre es obligatorio".
- [x] "vestidos" sobre una marca "Vestidos" se rechaza como repetida; "Bebé" y "Bebe" conviven.
- [x] `DELETE` sin confirmación responde 409 con los conteos y la marca sigue existiendo.
- [x] En 390 px se ve el listado de marcas con su tipo y botones de 44 px.

---

## T2 · Carpetas y lógica del árbol ✅

**Objetivo:** crear, renombrar, mover y eliminar carpetas en un árbol sin límite de profundidad, con ruta, control de ciclos y conteo de bajas.

**RF:** RF-4 (conteo con contenido y piezas), RF-5, RF-6, RF-7 (ruta y contenido), RF-8, RF-9, RF-10, RF-11, RF-12, RF-13, RF-14. RF-11: los vínculos con conjuntos se comprueban de nuevo en T7.

**Archivos:** `backend/models.py` (`carpeta`), `backend/services/tree.py`, `backend/app.py` (rutas `/api/folders`), `frontend/js/views/folders.js`, `frontend/js/router.js`, `backend/tests/test_tree.py`, `backend/tests/test_folders_api.py`.

**Tests primero:** `test_tree.py` (servicio puro, sin base): ruta de tres niveles, 20 niveles de profundidad, descendientes completos, ciclo consigo misma y con una subcarpeta, conteos de carpetas/prendas/variantes/fotos. `test_folders_api.py`: crear en marca y en carpeta, nombre vacío y repetido en el mismo lugar, mismo nombre en otra rama aceptado, renombrar conserva el contenido, mover conserva subárbol, mover a nombre ocupado rechazado, borrar carpeta vacía pide confirmación, borrar marca con contenido informa los cuatro conteos y recién borra al confirmar.

**Hecho cuando:**
- [x] `pytest` en verde con `test_tree.py` y `test_folders_api.py`.
- [x] Un árbol de 20 niveles se crea, se abre y se borra informando todas las subcarpetas.
- [x] Mover una carpeta dentro de sí misma o de una subcarpeta responde error y no cambia nada.
- [x] Borrar una marca con 3 niveles informa carpetas, prendas, variantes y fotos, y no borra sin confirmar.
- [x] La ruta "Marca > Carpeta > Subcarpeta" se ve en 390 px sin desbordar a lo ancho.

---

## T3 · Prendas y fichas ✅

**Objetivo:** crear prendas de tipo prenda con nombre y carpeta, y abrir y editar su ficha (descripción, tela, talles) con las reglas de nombres.

**RF:** RF-15, RF-16, RF-17, RF-31 (lo que ya existe: descripción, tela y talles; fotos en T4, variantes en T5), RF-32, RF-33, RF-34 (prenda), RF-35 (conteo de variantes y fotos se completa en T4 y T5), RF-36 (lista vacía de carpeta), RF-53 (prenda), RF-54, RF-55 (prendas sin unicidad), RF-56, RF-57, RF-58, RF-59.

**Archivos:** `backend/models.py` (`prenda`, `talle`), `backend/services/sizes.py`, `backend/app.py` (rutas `/api/garments`), `frontend/js/views/garment.js`, `backend/tests/test_sizes.py`, `backend/tests/test_garments_api.py`.

**Tests primero:** `test_sizes.py`: 90, 85, 95 → 85, 90, 95; repetido no se duplica; 0 y negativos se rechazan; lista vacía. `test_garments_api.py`: crear sin nombre o sin carpeta se rechaza; nombre vacío y de 81 caracteres se rechazan; dos prendas con el mismo nombre en la misma carpeta se aceptan; descripción con saltos de línea se guarda completa; editar conserva lo no tocado; vaciar descripción, tela y talles no borra la prenda; mover a otra carpeta conserva la ficha; borrar prenda pide confirmación con conteos.

**Hecho cuando:**
- [x] `pytest` en verde con `test_sizes.py` y `test_garments_api.py`.
- [x] Una prenda se crea con nombre, carpeta, descripción, tela y talles 90/85/95, y los muestra 85/90/95.
- [x] Vaciar descripción y tela deja la prenda intacta con el resto de sus datos.
- [x] Mover la prenda la quita de la carpeta anterior y la muestra en la nueva.
- [x] Abrir una carpeta vacía devuelve lista vacía y la app no muestra un error.

---

## T4 · Fotos con compresión ✅

**Objetivo:** subir, reemplazar y eliminar fotos de una prenda comprimidas en el servidor a 1600 px, con cupo de cinco y sin guardar archivos parciales.

**RF:** RF-18 (fotos de prenda), RF-19, RF-20, RF-21, RF-22, RF-23, RF-24 (foto de prenda), RF-25 (foto de prenda), RF-36 (placeholder), RF-35 (conteo de fotos). RF-18, RF-24 y RF-25 en variantes quedan para T5.

**Archivos:** `backend/models.py` (`foto`), `backend/services/images.py`, `backend/services/photos.py`, `backend/app.py` (rutas de fotos y `GET /uploads/<filename>`), `frontend/js/views/garment.js` (galería y `<input type="file" accept="image/*">`), `backend/tests/test_images.py`, `backend/tests/test_photos.py`, `backend/tests/test_photos_api.py`.

**Tests primero:** `test_images.py`: 3000 px → 1600 de lado mayor, 800 px queda igual, orientación EXIF respetada, archivo inválido rechazado, el original del celular no se toca. `test_photos.py`: cupo de cinco, sexta rechazada, eliminar libera un lugar, reemplazar no cambia el total. `test_photos_api.py`: subir cinco y rechazar la sexta con "el máximo es cinco"; PDF y `.txt` rechazados con el motivo; subida cortada no deja fila ni archivo (se simula un flujo truncado) y el reintento funciona; eliminar pide confirmación; reemplazar conserva el total en cinco.

**Hecho cuando:**
- [x] `pytest` en verde con los tres archivos de test de fotos.
- [x] Una foto de 3000 px queda en 1600 px en `uploads/` y el archivo original sigue intacto.
- [x] La sexta foto se rechaza en prenda y el cupo vuelve a cinco al eliminar una.
- [x] Un corte a mitad de subida no deja foto ni archivo huérfano y el reintento funciona.
- [x] En el celular se puede tomar la foto con la cámara y elegir de la galería, y la prenda sin fotos muestra un placeholder.

---

## T5 · Variantes ✅

**Objetivo:** registrar, renombrar y eliminar variantes con nombre único en la prenda y foto opcional que no consume el cupo de la prenda.

**RF:** RF-18 (fotos de variante), RF-24 y RF-25 (foto de variante), RF-26, RF-27, RF-28, RF-29, RF-30, RF-31 (ficha completa), RF-32 (variantes editables), RF-35 (aviso con variantes y fotos). RF-53 (variante).

**Archivos:** `backend/models.py` (`variante`, relación de `foto` con variante), `backend/services/photos.py` (dueño prenda/variante), `backend/app.py` (rutas `/api/variants`), `frontend/js/views/garment.js` (sección variantes), `backend/tests/test_variants_api.py`.

**Tests primero:** `test_variants_api.py`: crear variante con nombre y sin foto, y otra con foto; nombre vacío y repetido en la misma prenda (incluso con otro caso) rechazados; el mismo nombre en otra prenda se acepta; renombrar y cambiar foto conserva descripción y talles; eliminar pide confirmación, borra su foto y deja las demás; eliminar la foto de una variante la deja sin foto y no libera cupo; reemplazarla no suma al máximo; borrar la prenda informa 2 variantes y 3 fotos (una de variante).

**Hecho cuando:**
- [x] `pytest` en verde con `test_variants_api.py`.
- [x] Una prenda con cinco fotos y una variante con foto la rechaza como sexta y sigue en cinco.
- [x] Eliminar la foto de la variante la deja sin foto y la prenda no recupera cupo.
- [x] La ficha muestra fotos, descripción, tela, talles y variantes en 390 px, con botones de 44 px.
- [x] El aviso de borrar la prenda informa variantes y fotos de variantes.

---

## T6 · Interfaz móvil: navegación, estados vacíos y 390 px ✅

**Objetivo:** dejar todas las pantallas de la spec usables a 390 px, en español, con navegación y estados vacíos explícitos.

**RF:** RNF-1, RNF-4, RF-7 (ruta visible), RF-36, RF-51 (no ofrecer archivar en marcas ni carpetas), RF-59 (no mostrar autor ni historial).

**Archivos:** `frontend/index.html`, `frontend/css/styles.css`, `frontend/js/router.js`, `frontend/js/ui.js`, `frontend/js/views/home.js`, `brands.js`, `folders.js`, `garment.js` (las vistas que falten de T1–T5). Sin tests de pytest (es interfaz): se valida a mano.

**Tests primero:** no aplica pytest; antes de tocar el CSS, listar en la tarea las cinco pantallas y los tres estados vacíos que hay que ver.

**Hecho cuando:**
- [x] En 390 px no hay scroll horizontal en Inicio, Marcas, Carpetas y Ficha (Archivadas llega en T8).
- [x] Todos los botones y enlaces de acción miden al menos 44 px de alto.
- [x] Marca sin carpetas, carpeta vacía y prenda sin fotos muestran un texto en español (la prenda, con placeholder).
- [x] La navegación entre Inicio, Marcas, marca, carpeta y ficha funciona con el celular en vertical.
- [x] Se recorre la app y no queda ningún texto en inglés ni dato de autor.

---

## T7 · Conjuntos ✅

**Objetivo:** crear y mantener conjuntos como prendas de tipo conjunto que enlazan piezas existentes, sin talles, stock ni variantes, y sin romper nada al borrar piezas.

**RF:** RF-34 (mover conjunto conserva piezas), RF-37, RF-38, RF-39, RF-40, RF-41, RF-42, RF-43, RF-44, RF-45, RF-46, RF-47, RF-48, RF-49. RF-11 (mover carpeta conserva vínculos) se re-verifica acá. RF-43 se prueba marcando `archived` en la base, porque la acción de archivar llega en T8.

**Archivos:** `backend/models.py` (`pieza_conjunto`), `backend/services/sets.py`, `backend/app.py` (rutas `/api/sets`), `frontend/js/views/sets.js`, `backend/tests/test_sets.py`, `backend/tests/test_sets_api.py`.

**Tests primero:** `test_sets.py`: un conjunto no acepta conjuntos como pieza, una pieza archivada no se puede enlazar, quitar la última pieza deja el conjunto vacío. `test_sets_api.py`: crear conjunto con nombre, carpeta, fotos, descripción y una pieza; sin piezas se rechaza; sin nombre se rechaza; no acepta talle ni variante; piezas de marca propia y de terceros; la misma prenda en dos conjuntos; abrir la prenda lista sus conjuntos; abrir el conjunto muestra ficha y piezas con foto; editar nombre, descripción y fotos conserva piezas; mover conserva piezas; borrar el conjunto deja las piezas en sus carpetas; borrar una pieza la quita del conjunto y avisa si queda vacío; borrar una marca o carpeta con piezas las quita de sus conjuntos.

**Hecho cuando:**
- [x] `pytest` en verde con `test_sets.py` y `test_sets_api.py`.
- [x] Un conjunto con piezas de dos marcas se arma y se ve completo.
- [x] Intentar meter un conjunto dentro de otro y enlazar una pieza archivada devuelve error con mensaje.
- [x] Borrar el conjunto no borra ninguna pieza; borrar la última pieza avisa "conjunto vacío" y el conjunto sigue.
- [x] La ficha del conjunto en 390 px no ofrece talles, stock ni variantes.

---

## T8 · Archivo ✅

**Objetivo:** archivar y desarchivar prendas y conjuntos, ocultarlos de la carpeta y verlos en la vista de archivadas.

**RF:** RF-50, RF-51, RF-52, RF-43 (re-verificación con la acción real), RF-7 (las archivadas no se listan en la carpeta).

**Archivos:** `backend/models.py` (`prenda.archived`), `backend/app.py` (rutas `/api/garments/<id>/archive`, `/unarchive`, `GET /api/archived`), `frontend/js/views/archived.js`, `frontend/js/views/garment.js` (botón archivar/desarchivar), `backend/tests/test_archive_api.py`.

**Tests primero:** `test_archive_api.py`: archivar oculta la prenda de la lista de su carpeta y la muestra en `/api/archived`; desarchivar la devuelve; archivar un conjunto no archiva sus piezas; la ficha de una prenda en conjuntos se sigue viendo; un conjunto con una pieza archivada la muestra marcada; el endpoint de archivo no existe para marcas ni para carpetas; una prenda archivada no se puede enlazar a un conjunto nuevo hasta desarchivarla.

**Hecho cuando:**
- [x] `pytest` en verde con `test_archive_api.py`.
- [x] Archivar una prenda la quita de su carpeta y la deja en Archivadas, y desarchivarla la devuelve.
- [x] Archivar un conjunto no cambia el estado de sus piezas.
- [x] Una pieza archivada se ve marcada dentro del conjunto en 390 px.
- [x] No hay ninguna opción de archivar en marcas ni en carpetas.

---

## T9 · Rendimiento con 500 prendas *(recortable)* 🟡

**Objetivo:** sostener 500 prendas con fotos en una carpeta dentro de los 3 segundos y verificar que actualizar la app no pierde datos.

**RF:** RNF-2, RNF-3.

**Archivos:** `backend/app.py` (paginación de la lista de carpeta, 24 por pedido), `frontend/js/views/folders.js` (`loading="lazy"`, `width`/`height` fijos), `backend/tests/test_performance.py` (script de datos de prueba: 500 prendas, 20 carpetas, 3 fotos cada una), `docs/` (registro de la medición si hace falta).

**Tests primero:** `test_performance.py`: cargar 500 prendas con fotos y comprobar que la respuesta paginada trae 24 prendas, que la consulta no crece con el total (una consulta por lista, sin N+1) y que el primer pedido responde en un tiempo acotado en el runner local. La medición real de 3 segundos es manual.

**Hecho cuando:**
- [x] `pytest` en verde con `test_performance.py` (179 tests en total).
- [ ] Con 500 prendas cargadas, en el Android real del taller con el Wi-Fi del local, las primeras 10 miniaturas se ven en 3 segundos o menos (RNF-2). **Pendiente de prueba manual en el Android real.**
- [x] La lista de carpeta trae 24 prendas por pedido y las imágenes se cargan de forma diferida.
- [x] Se actualiza la app con marcas, carpetas, prendas, fotos y conjuntos cargados y todo sigue igual (RNF-3, cubierto por `test_restarting_with_data_keeps_everything`).

> Medición local en `docs/performance-t9.md`: primer pedido 20,4 ms, siguientes ~5–7 ms y 6 consultas fijas con 25 prendas o con 3. A 390 px la carpeta con 30 prendas muestra 24, el botón «Ver más prendas» (44 px) carga el resto y no hay scroll horizontal. Falta medir RNF-2 en el Android real.

> Si hay que recortar alcance, esta tarea se cae completa: las tareas T0 a T8 dejan la app funcionando. En ese caso, igual hay que hacer a mano la verificación de RNF-3.

---

## T10 · Visor de fotos ✅

**Objetivo:** tocar la foto de una ficha (prenda, conjunto o variante) y verla a pantalla completa con la versión guardada de hasta 1600 px, pasar a la anterior o a la siguiente y ampliarla con dos dedos, sin tocar el backend.

**RF:** RF-60, RF-61, RF-62, RF-63. Re-verifica RF-20 (la versión que se muestra es la comprimida), RNF-1 (390 px) y RNF-4 (textos en español).

**Archivos:** `frontend/index.html` (un `<dialog id="photo-viewer">` vacío), `frontend/js/photo-viewer.js` (nuevo: abrir, cerrar, anterior/siguiente y zoom con dos dedos), `frontend/js/views/garment.js` (foto de la prenda y de la variante envueltas en un botón que abre el visor), `frontend/css/styles.css` (estilos del visor y de sus botones, siguiendo `docs/design.md`), `backend/tests/test_photos_api.py` (test nuevo de contrato; no se escribe código de backend).

**Tests primero:** en `backend/tests/test_photos_api.py`, un test que (1) sube una foto de 3000 × 2000 px con el helper `upload_photo`, (2) toma la `url` de la foto que devuelve la API —la misma que usa el visor—, (3) pide esa URL con el cliente de Flask y comprueba que los bytes son idénticos al archivo de `uploads/` que dejó la subida, que ese archivo tiene un lado mayor ≤ 1600 px y que la respuesta coincide con el archivo guardado (no con la imagen original de 3000 px), y (4) comprueba que no hay miniatura: el JSON de la foto no trae campo de thumbnail y `GET /api/photos/<id>/thumbnail` responde 404. Es un test de contrato: se espera que pase ya, porque el backend no cambia; su trabajo es impedir que alguien resuelva el visor con una miniatura o con un endpoint nuevo, y si falla hay que arreglarlo antes de tocar el frontend. El zoom y los botones son interfaz y se validan a mano.

**Hecho cuando:**
- [x] `pytest` en verde con el test nuevo (179 + 1), sin cambios de backend.
- [x] Tocar la foto de una prenda, de un conjunto y de una variante abre el visor a pantalla completa con la versión guardada de hasta 1600 px, no una miniatura (RF-60).
- [x] El botón «Cerrar» cierra el visor y vuelve a la ficha desde la que se abrió, con sus fotos como estaban (RF-61).
- [x] Con una sola foto no aparecen «anterior» ni «siguiente»; con dos o más cambian la foto sin cerrar el visor y en el orden de la ficha (RF-62).
- [x] No se agregó deslizar, contador, compartir, descargar ni editar.
- [x] Manual a 390 px: el visor ocupa la pantalla, la foto vertical y la horizontal se ven enteras sin recortes, no hay scroll horizontal, los botones miden al menos 44 px, el foco visible se ve y todos los textos están en español (RNF-1, RNF-4, `docs/design.md`).
- [x] Manual a 390 px: abrir el visor desde la foto de una variante y desde la de un conjunto, y comprobar que «Cerrar» devuelve a la misma ficha.
- [ ] **Pendiente de prueba manual en el Android real:** ampliar con dos dedos, volver a reducir y cerrar el visor; la ficha sigue como estaba y la página no quedó ampliada (RF-63).

---

## T11 · Dos botones de foto (cámara y galería) 🟡

**Objetivo:** que en el Android real cada acción de foto tenga su propio botón —«Sacar foto» abre la cámara y «Elegir de la galería» abre la galería—, al cargar una ficha o una nota y también al agregar una foto en una ficha o una nota ya abierta, sin cambiar la compresión, el cupo de cinco ni los avisos. Corrección de campo del 09/12/2026 pedida por el usuario. **Flujo vigente desde el 11/12/2026 (T24):** el reemplazo por foto ya no existe; los dos botones viven una sola vez en el área de agregar, cada foto ya subida muestra solo «Eliminar» y con cinco no se ofrece agregar. Lo de esta tarea queda como historia y no contradice ese flujo.

**RF:** RF-21 de la 001 (prenda, conjunto y variante; agregar —el reemplazo que se agregó acá se retira en T24—) y RF-30 de la 004 (alta de nota y nota abierta). Re-verifica RF-18, RF-20, RF-25 y RF-38 de la 001 y RF-27, RF-29 y RF-33 de la 004 (mismo cupo, misma compresión, sin reemplazo de foto en notas), RNF-1 (44 px) y RNF-4 (textos en español).

**Archivos:** `frontend/index.html` (cada input de foto se parte en dos, con un `data-photo-context` por lugar: `photo-add` → `photo-add-camera`/`photo-add-gallery`, `photo-replace` → `photo-replace-camera`/`-gallery` —**este par se retira en T24**—, `set-create` → `set-create-photos-camera`/`-gallery`, `variant-create` → `variant-create-photo-camera`/`-gallery`, `variant-edit` → `variant-edit-photo-camera`/`-gallery`, `note-create` → `note-create-photos-camera`/`-gallery`, `note-add` → `note-photo-add-camera`/`-gallery`; y dos botones de 44 px en cada lugar), `frontend/js/views/garment.js` (tira de fotos, «Reemplazar» de cada foto —retirado en T24— y hojas de variante), `frontend/js/views/sets.js` (alta de conjunto, si conserva su propio input), `frontend/js/views/notes.js` (alta de nota y «Agregar foto» de la nota abierta), `frontend/css/styles.css` (dos botones por lugar, de 44 px, sin tocar colores), `docs/design.md` (ficha de prenda y Notas: «Cámara o galería» pasa a «Sacar foto» y «Elegir de la galería», sin cambiar colores ni medidas), `backend/tests/test_frontend_photo_inputs.py` (nuevo: test de contrato que lee `frontend/index.html`).

**Tests primero:**
- En `backend/tests/test_frontend_photo_inputs.py`, un test de contrato que lea `frontend/index.html` con `Path(...).read_text(encoding="utf-8")`, agrupe los `<input type="file" accept="image/*">` por su `data-photo-context` y exija, para cada contexto de agregar (`photo-add`, `set-create`, `variant-create`, `variant-edit`, `note-create`, `note-add`), exactamente dos inputs: uno con `capture="environment"` y otro sin `capture`. Además, que no quede ningún contexto con un solo input. Se escribe antes del frontend y se espera **en rojo** (hoy hay un input por contexto); no toca backend ni la base. El contexto `photo-replace` que agregó esta tarea se retira en T24 y el contrato deja de exigirlo.
- `node --check` sobre `garment.js`, `sets.js`, `notes.js` y `ui.js` antes de abrir el navegador, y `pytest` completo en verde con el test nuevo.

**Prueba manual (Android real, después de los tests):**
1. Ficha de prenda sin fotos: en la tira se ven «Sacar foto» y «Elegir de la galería»; «Sacar foto» abre la cámara y guarda la foto comprimida, y «Elegir de la galería» abre la galería y guarda la elegida.
2. *(Histórico, ya no aplica desde T24)* Ficha de prenda con una foto: «Reemplazar» ofrecía las dos acciones. **Hoy cada foto ya subida muestra solo «Eliminar»**; para cambiar una foto se elimina —liberando un lugar del cupo— y se agrega otra desde el área de agregar.
3. Variante: al crearla y al editarla —si todavía no tiene foto—, cada botón abre lo que corresponde y la variante queda con su foto sin consumir cupo de la prenda.
4. Nota nueva: los dos botones están en la hoja; «Elegir de la galería» permite elegir varias y «Sacar foto» toma una por vez, respetando el máximo de cinco.
5. Nota abierta con menos de cinco fotos: el área de agregar ofrece los dos botones y la foto aparece al final de la tira; con cinco, no se ofrece.
6. Conjunto: se comporta igual que una prenda.
En todos los casos, ningún botón abre la opción del otro y los avisos de error son los mismos de antes.

**Hecho cuando:**
- [x] El test de contrato nuevo arranca en rojo y queda en verde; `pytest` completo en verde y `node --check` sin errores.
- [ ] En prenda, conjunto y variante hay dos botones separados, «Sacar foto» y «Elegir de la galería», al agregar, y cada uno abre lo que dice (RF-21). El reemplazo que se agregó en esta tarea se retira en T24. **Pendiente de prueba manual en el Android real.**
- [ ] En el alta de una nota y en una nota abierta hay dos botones separados, con el mismo cupo y los mismos avisos (RF-30 de la 004). **Pendiente de prueba manual en el Android real.**
- [x] La compresión a 1600 px, el cupo de cinco y el rechazo de archivos inválidos no cambian; no se tocó el backend ni el modelo de datos.
- [x] `docs/design.md` dice en la ficha y en Notas «Sacar foto» y «Elegir de la galería», sin cambios de colores ni de medidas.
- [x] A 390 px los dos botones se ven completos, miden al menos 44 px y no generan scroll horizontal (RNF-1); los textos están en español.
- [ ] La prueba manual del Android real de arriba quedó hecha y recién entonces se marcan los criterios de RF-21 y RF-30.

> Verificación local (09/12/2026): `pytest` 487 tests en verde y `node --check` sin errores. En Chrome DevTools a 390 px se comprobaron los dos botones en tira de prenda/conjunto, en el reemplazo (retirado en T24), en alta/edición de variante, en alta de conjunto, en alta de nota y en nota abierta (con y sin fotos): todos miden al menos 44 px, sin scroll horizontal y con los textos en español; cada botón dispara su input (cámara con `capture="environment"`, galería sin `capture`) y la galería conserva `multiple` en alta de nota y de conjunto. Falta la prueba física en el Android real (T11, pasos 1 a 6).

---

## T12 · Controles del visor por encima del zoom 🟡

**Objetivo:** que «Cerrar», «anterior» y «siguiente» del visor estén siempre visibles y por encima de la foto y reciban el toque con cualquier ampliación (1× a 4×), sin cambiar el zoom, la navegación ni el tamaño de los controles. Corrección de campo del 09/12/2026 pedida por el usuario.

**RF:** RF-61 de la 001. Re-verifica RF-60, RF-62, RF-63, RNF-1 (44 px) y RNF-4 (textos en español), y RF-34 a RF-37 de la 004 (el visor es compartido).

**Archivos:** `frontend/css/styles.css` (capas del visor: `.viewer` con `isolation: isolate`, `.viewer-bar` con `position: relative` y `z-index` por encima de `.viewer-photo`/`.viewer-image`, `.viewer-arrow` en la misma capa y `pointer-events` explícitos), `frontend/index.html` (solo si hace falta reordenar la barra y las flechas; sin cambiar textos ni `aria-label`), `frontend/js/photo-viewer.js` (solo si el `setPointerCapture` de la imagen sigue robando el toque después del arreglo de capas; el zoom y la navegación no se reescriben). Sin cambios de backend.

**Tests primero:** no aplica pytest (es CSS y capas). Antes de tocar el CSS, reproducir el fallo en Chrome DevTools: abrir una ficha con fotos, abrir el visor, aplicar `transform: scale(4)` sobre `#viewer-image` por `evaluate` y comprobar que `document.elementFromPoint(x, y)` en el centro de «Cerrar» devuelve la imagen y no el botón. Después del cambio, el mismo chequeo debe devolver el botón y `element.click()` sobre `#viewer-close` debe dejar `#photo-viewer` sin `open`. Si se toca `photo-viewer.js`, pasar `node --check`.

**Prueba manual (Chrome DevTools a 390 px y Android real):**
1. Chrome DevTools con `emulate({viewport: "390x844x3,mobile,touch"})`: abrir el visor de una ficha con dos fotos, aplicar `scale(2)` y `scale(4)` por `evaluate` y comprobar que «Cerrar» y las flechas se ven por encima de la foto, que `document.elementFromPoint` en el centro de cada control devuelve el control y que al tocarlo responde (cierra o cambia de foto).
2. Android real, foto con dos o más: ampliar con dos dedos hasta 2× y tocar «Cerrar» → el visor se cierra y vuelve a la ficha desde la que se abrió. Repetir con 4×.
3. Android real, con la foto en 2× y 4×: tocar «anterior» y «siguiente» → cambia la foto sin cerrar el visor y el zoom vuelve a 1×; la ficha de abajo no quedó ampliada ni desplazada (RNF-1).
4. Con una sola foto no aparecen las flechas y «Cerrar» funciona igual con zoom.
5. La foto sigue siendo la versión guardada de hasta 1600 px (RF-60) y todos los textos siguen en español.

**Hecho cuando:**
- [x] El chequeo en Chrome DevTools con `transform: scale(2)` y `scale(4)` devuelve «Cerrar» y las flechas (no la imagen) y los botones responden al toque.
- [ ] En el Android real, con zoom 2× y 4×, «Cerrar» cierra el visor y «anterior»/«siguiente» cambian de foto sin cerrarlo (RF-61, RF-62, RF-63).
- [x] Los controles siguen midiendo al menos 44 px, el visor sigue a pantalla completa con la foto entera y no hay scroll horizontal (RNF-1).
- [x] No se cambió la lógica del zoom (1 a 4), ni los textos, ni el backend; `pytest` sigue en verde.

> Verificación local (09/12/2026): antes del cambio, con `scale(2)` y `scale(4)` sobre `#viewer-image`, `document.elementFromPoint` en el centro de «Cerrar» devolvía la imagen (fallo reproducido); las flechas ya devolvían su botón por el `z-index: 1` previo. Después del cambio, el mismo chequeo con `scale(2)` y `scale(4)` devuelve `viewer-close`, `viewer-prev` y `viewer-next`; `next.click()` con 4× cambia la foto sin cerrar el visor (el zoom vuelve a 1×) y `close.click()` con 2× deja `#photo-viewer` sin `open`. «Cerrar» mide 84×48 px y las flechas 44×44 px; la página queda en 390 px, sin scroll horizontal (`scrollWidth = 390`, `visualViewport.scale = 1`). `pytest`: 487 en verde. Falta la prueba física en el Android real (pasos 2 a 4).

---

## T13 · Terceros sin variantes

**Objetivo:** que una prenda de marca de terceros sea solo ficha técnica: la API rechaza variantes, la ficha no muestra la sección, las variantes guardadas de antes se conservan pero se ignoran en ficha, conteos, filtros y stock, y el movimiento entre tipos de marca respeta las reglas nuevas. Sin migración ni borrado de datos.

**RF:** RF-26 y RF-34 de la 001; re-verifica RF-4, RF-14 y RF-35 (conteos de variantes y fotos). RF-31 y RF-1/RF-20 de la 002. RF-6 y RF-11 de la 003. RNF-1 y RNF-4 de la 001.

**Archivos:** `backend/app.py` (detalle y edición de prenda, rutas de variantes, conteos de prenda/marca/carpeta, movimiento), `backend/services/stock.py` (`move_to_third_party_error` con variantes y `move_from_third_party_error`), `backend/services/errors.py` (`VARIANT_ON_THIRD_PARTY`, `THIRD_PARTY_VARIANTS`), `backend/services/search.py` (variantes solo de marcas propias), `frontend/js/views/garment.js` (ocultar la sección y las hojas), `backend/tests/test_variants_api.py`, `test_garments_api.py`, `test_brands_api.py`, `test_folders_api.py`, `test_stock.py`, `test_stock_api.py`, `test_search.py`, `test_search_api.py`.

**Tests primero:**
- En `test_variants_api.py`: crear, renombrar, borrar y pedir el preview de una variante de una prenda de terceros responde `VARIANT_ON_THIRD_PARTY` y no cambia nada; en una prenda propia sigue funcionando igual. Sembrar a mano 2 variantes con foto en una prenda de terceros y comprobar que `GET /api/garments/<id>` devuelve `variants: []` y que las filas siguen en la base.
- En `test_garments_api.py`, `test_brands_api.py` y `test_folders_api.py`: con 2 variantes ignoradas y 3 fotos (una de una variante ignorada), el preview de borrar la prenda, la marca y la carpeta informa `variants: 0` y `photos: 3`; al confirmar, las filas de variante y sus fotos se borran y los archivos también. Sin confirmar no se borra nada.
- En `test_stock.py`: propia con 2 unidades → `STOCK_TO_THIRD_PARTY`; propia con stock 0 y una variante → también error; propia con 0 y sin variantes → `None`; terceros con una variante guardada y destino propia → `THIRD_PARTY_VARIANTS`; terceros sin variantes → `None`; propia→propia → `None`.
- En `test_stock_api.py`: filas de stock sembradas en una prenda de terceros no aparecen en la ficha (sigue «Ficha técnica», `rows: []`, `editable: false`), ni en la carpeta, ni en archivadas, ni en la búsqueda, ni en los conteos de pérdida de la prenda, la marca o la carpeta.
- En `test_garments_api.py`: mover una prenda propia con 2 unidades a una carpeta de terceros responde `STOCK_TO_THIRD_PARTY`; con stock 0 y una variante, lo mismo; con 0 y sin variantes se mueve; mover de terceros a propia con una variante guardada responde `THIRD_PARTY_VARIANTS` aunque el stock sea 0; con 0 variantes se mueve; mover dentro de propias conserva stock, talles, variantes, fotos y conjuntos.
- En `test_search.py` y `test_search_api.py`: una prenda de terceros con variantes sembradas no coincide con `?variant=rojo`, `filters.variants` no las ofrece, y una prenda propia con la misma variante sí coincide.
- `pytest` completo en verde antes de tocar el frontend.

**Prueba manual (390 px):**
1. Crear una prenda en una marca de terceros: la ficha no muestra «Variantes» ni «+ Variante».
2. Abrir una prenda de terceros que ya tiene una variante sembrada: no se ve, no hay aviso que la mencione y la ficha muestra «Ficha técnica» sin tabla de stock.
3. Intentar mover una prenda propia con variantes a una marca de terceros y leer el mensaje de que primero hay que quitarlas; con una prenda de terceros con variantes, el intento de moverla a una propia se rechaza siempre.
4. El texto de los errores está en español y los botones siguen midiendo al menos 44 px.

**Hecho cuando:**
- [x] `pytest` en verde con los tests nuevos y el resto de la suite.
- [x] La API rechaza crear, editar, borrar y previsualizar variantes de una prenda de terceros, y la ficha no expone `variants`.
- [x] Las variantes guardadas de una prenda de terceros no aparecen en ficha, conteos de variantes, avisos (salvo el de movimiento), filtros de variante ni stock; sus fotos sí se cuentan al borrar, según RF-35.
- [x] Mover de propia a terceros exige stock 0 **y** ninguna variante; de terceros a propia se rechaza siempre con variantes guardadas; los demás movimientos se comportan como antes.
- [x] A 390 px la ficha de terceros no ofrece la sección de variantes y todos los textos están en español.

> Verificación local (10/12/2026): `pytest` 502 tests en verde y `node --check` sobre `garment.js` sin errores. En Chrome DevTools con `emulate({viewport: "390x844x3,mobile,touch"})`: la ficha de una prenda de terceros muestra «Ficha técnica», sin «Variantes» ni «Variante», sin tabla de stock y sin scroll horizontal (`scrollWidth = 390`) aunque tenga dos variantes sembradas a mano; los botones visibles miden 44 px o más. La misma ficha de una marca propia sigue mostrando la sección con su variante. Los `PATCH` de movimiento devuelven los mensajes en español de `STOCK_TO_THIRD_PARTY` y `THIRD_PARTY_VARIANTS`. Falta solo la prueba en el Android real si se quiere repetir a mano.

---

## T14 · Talles sin comas, «Talle único» y modo persistente ✅

**Objetivo:** cargar talles de a uno con etiquetas quitables y atajos, marcar una prenda como de talle único de forma excluyente, recordar el modo al reabrir y actualizar, y mostrar una sola columna «Único» en el stock. El cambio de modo pide una sola confirmación, informa las unidades que se pierden y borra talles y stock del modo anterior.

**Prerrequisito de modelo (aprobado por el usuario el 10/12/2026):** agregar `prenda.size_mode` (`numeric`/`unique`, por defecto `numeric`) y una migración idempotente al arrancar (`PRAGMA table_info(prenda)` + `ALTER TABLE prenda ADD COLUMN size_mode VARCHAR(10) NOT NULL DEFAULT 'numeric'`), porque `create_all` no agrega columnas a una tabla existente. Las bases viejas quedan en `numeric` sin perder nada. La columna «Único» del stock se guarda en `stock` con `talle = 0` (`stock.UNIQUE_TALLE`), sin columna nueva: los talles numéricos son positivos y 0 no puede chocar.

**RF:** RF-58, RF-64, RF-65 y RF-66 de la 001; re-verifica RF-15, RF-32 y RF-33. RF-2, RF-6, RF-33, RF-34 y RF-35 de la 002. RF-12 de la 003. RNF-1, RNF-3 y RNF-4 de la 001; RNF-1, RNF-2 y RNF-3 de la 002; RNF-1 y RNF-2 de la 003.

**Archivos:** `backend/models.py` (`size_mode` y `Stock.talle = 0` documentado), `backend/app.py` (migración al arrancar, crear/editar prenda con `size_mode`, confirmación de cambio de modo, celda de stock, JSON de la ficha y snapshot de búsqueda), `backend/services/sizes.py` (un solo valor y validación de modo), `backend/services/stock.py` (`UNIQUE_TALLE`, `loss_for_mode`, cambio de modo), `backend/services/errors.py` (`SIZES_ON_UNIQUE`, `SET_SIZE_MODE`, `SIZE_MODE_INVALID` si hace falta), `backend/services/search.py` (filtro `unico`), `frontend/index.html` (hoja de talles), `frontend/js/views/garment.js` (campo + Agregar, etiquetas, atajos, selector de modo, tabla «Único»), `frontend/js/api.js` (`sizeMode` y `confirm`), `frontend/js/filters.js` (opción «Único»), `frontend/css/styles.css`, `backend/tests/test_sizes.py`, `test_stock.py`, `test_stock_model.py`, `test_garments_api.py`, `test_stock_api.py`, `test_search.py`, `test_search_api.py`, `test_performance.py` (si cambia la forma del snapshot).

**Tests primero (obligatorio):** correr **toda** la suite existente antes de tocar el stock y no avanzar con `pytest` en rojo.
- `test_sizes.py`: un valor `"90"` → 90; `" 90 "` → 90; `"0"`, `"-1"`, `"2,5"`, `"2.5"`, `"dos"`, `""` y `"   "` → `INVALID_SIZE`; agregar dos veces 90 no duplica; la lista se sigue guardando ordenada.
- `test_stock.py`: `UNIQUE_TALLE == 0`; `loss_for_mode(rows)` suma todas las filas, incluidas «Sin variante»; el helper de cambio de modo devuelve la suma y, al confirmar, el conjunto de borrado correcto.
- `test_stock_model.py` y un test de migración: una base con el esquema anterior (sin `size_mode`) arranca, gana la columna, las prendas existentes quedan en `numeric` y conservan talles, stock, fotos y conjuntos; reiniciar dos veces no falla; la unicidad `(prenda, variante_key, talle)` acepta `talle = 0` y lo distingue de un talle numérico.
- `test_garments_api.py`: crear sin `size_mode` da `numeric`; crear con `unique` y sin talles funciona y devuelve el modo; crear con `unique` y talles → `SIZES_ON_UNIQUE`; un conjunto sigue rechazando talles y modo (`SET_TALLES`/`SET_SIZE_MODE`). Cambiar de numérico a único con 5 en el 90, 3 en el 95 y 2 en «Sin variante» → 409 con `counts.stock = 10` y nada cambia; con `?confirm=true` se borran talles, etiquetas y todas las filas, el modo queda `unique` y la ficha reabierta muestra «Único» vacío. Cambiar de único a numérico con 4 → 409 con 4; confirmado, se borra el stock de «Único», el modo queda `numeric` y no reaparecen talles ni cantidades. Con 0 unidades, el cambio igual pide confirmación e informa 0. Cancelar no cambia nada.
- `test_stock_api.py`: en `unique`, `PUT` con `talle: 0` se guarda y se lee; con 90 → `STOCK_UNKNOWN_SIZE`; en `numeric`, `talle: 0` → `STOCK_UNKNOWN_SIZE`; el total y el estado usan los mismos cortes 0 / 1–6 / 7+; la fila «Sin variante» sigue igual.
- `test_search.py` y `test_search_api.py`: `?size=unico` coincide con prendas de talle único propias y de terceros y no con numéricas; `?size=90` no coincide con una única; `unico` + 90 trae ambas; `filters.sizes` ofrece `{value: "unico", label: "Único"}` solo si hay alguna prenda no archivada de talle único; los conjuntos no coinciden con ningún talle ni con «Único»; una prenda única archivada no aporta la opción.
- `pytest` completo en verde y `node --check` sobre `garment.js`, `filters.js` y `api.js` antes de abrir el navegador.

**Prueba manual (390 px):**
1. En la hoja de talles, escribir 90 y tocar «Agregar»: aparece una etiqueta; repetir 90 no la duplica; el atajo 95 agrega 95 si falta; el campo abre teclado numérico y rechaza 0, negativo, decimal y texto con un mensaje de entero positivo.
2. Quitar una etiqueta sin stock no pide confirmación; con stock pide confirmación e informa las unidades.
3. Activar «Talle único»: un solo diálogo informa las unidades (0 incluidas); al confirmar desaparecen los talles y la tabla muestra una sola columna «Único» vacía; al cancelar no cambia nada. Volver a numérico borra «Único» y deja la ficha sin talles.
4. Reabrir la ficha y recargar la app conservan el modo; una prenda numérica sigue numérica y una única sigue única.
5. El filtro de Inicio ofrece «Único» y trae las prendas de talle único; «Único» y 90 juntos traen ambas.

**Hecho cuando:**
- [x] `pytest` completo en verde **antes** de tocar el stock y al terminar; ningún paso avanzó con tests en rojo.
- [x] Los talles se cargan de a uno con «Agregar», etiquetas quitables, atajos 85–115 y teclado numérico; 0, negativos, decimales y texto se rechazan con el mensaje de entero positivo.
- [x] «Talle único» es excluyente, no acepta talles numéricos y un conjunto no lo ofrece.
- [x] El modo se guarda en `prenda.size_mode` y sobrevive a reabrir la ficha, reiniciar la app y actualizarla; una base existente gana la columna sin perder datos (RNF-3).
- [x] El cambio de modo pide una sola confirmación con la suma exacta (incluida «Sin variante» y 0), borra talles y etiquetas y todas las filas/cantidades del modo anterior, deja la tabla con el modo nuevo vacío y no recupera nada al volver; cancelar no cambia nada.
- [x] La tabla de stock muestra una sola columna «Único» (`talle = 0`) en una prenda única y las columnas numéricas en una numérica; el total, el estado y el umbral no cambian.
- [x] El filtro de talle ofrece «Único», se suma por OR con los números y no coincide con prendas numéricas ni con conjuntos.
- [x] A 390 px no hay scroll horizontal, los controles miden al menos 44 px y todos los textos están en español.

> Verificación local (10/12/2026): línea base de 502 tests en verde antes de tocar el stock (una repetición de la suite; dos corridas previas mostraron fallos intermitentes de T13 que no se reprodujeron aislados ni volvieron a aparecer). Al cerrar, `pytest` 539 tests en verde y `node --check` sin errores en `garment.js`, `folders.js`, `filters.js`, `api.js` y `ui.js`. Migración: una base con el esquema anterior gana `size_mode` sin perder talles, stock, fotos, variantes ni conjuntos; arrancar dos veces no falla. Manual en Chrome DevTools a 390 px: campo numérico, «Agregar» sin duplicar 90, atajos, error de entero positivo para 0, «Talle único» excluyente, un solo diálogo con 5 y con 4 unidades (y 0 desde la API), cancelar sin cambios, columna «Único» con total/estado, vuelta a numérico sin talles ni cantidades, y filtro «Único» solo y junto con 90. Sin scroll horizontal (`scrollWidth = 390`) y celdas y botones de 44 px.

---

## T17 · `docs/design.md` y verificación final de las tres specs

**Objetivo:** dejar la guía visual igual a lo construido y comprobar que los cambios de T13–T16 no rompieron la experiencia móvil, los estados vacíos, la accesibilidad ni la identidad visual.

**RF:** RNF-1, RNF-2, RNF-3 y RNF-4 de la 001; RNF-1, RNF-2 y RNF-3 de la 002; RNF-1, RNF-2, RNF-4 y RNF-5 de la 003 (RNF-3 de la 003 se mide en T16). Documenta RF-26/34/58/64/65/66 de la 001, RF-2/6/31/33/34/35 de la 002 y RF-6/11/12/18/19/29/30/31/32/33 de la 003.

**Archivos:** `docs/design.md`, `frontend/css/styles.css` y las vistas solo si la revisión detecta una desviación, `MEMORY.md`. Sin cambios de backend salvo un error encontrado y probado.

**Tests primero:** no aplica pytest nuevo (es documentación y validación). Antes de mirar la interfaz, escribir el guion de revisión con estos casos:
1. Ficha de terceros sin variantes, con «Ficha técnica» y sin tabla de stock.
2. Talles numéricos con etiquetas, atajos y error de entero positivo; prenda de talle único y su columna «Único».
3. Diálogo único de cambio de modo con 0 y con unidades; cancelar y confirmar.
4. Inicio sin búsqueda: tarjetas de marcas, acceso a Archivadas y últimas 4 en miniatura con estado/«Ficha técnica»/«Conjunto»; sin lista completa.
5. Inicio con texto o filtros: lista o miniaturas según la preferencia, contador, chips y «Limpiar todo».
6. Carpeta en miniaturas y en lista, con la misma preferencia que Inicio.
7. Estados vacíos: sin marcas; con marcas y sin prendas; todo archivado; «Ningún resultado».
8. Filtro «Único» y filtro de variante sin las variantes de terceros.
9. Recorrido de textos en español, foco visible de 2 px, botones de 44 px y ausencia de scroll horizontal.

**Hecho cuando:**
- [x] `docs/design.md` coincide con lo implementado; si hubo una desviación, se corrigió la guía o el código, no las dos a medias.
- [x] Los nueve casos del guion se ven completos a 390 px (`emulate({viewport: "390x844x3,mobile,touch"})`), sin scroll horizontal.
- [x] Todos los textos están en español y las etiquetas de estado siguen llevando texto además del color.
- [x] Los botones, campos, celdas y opciones miden al menos 44 px; el foco visible sigue siendo de 2 px.
- [x] No se tocaron colores, tipografías, radios ni márgenes de `docs/design.md`; cualquier cambio de medida quedó justificado y aprobado.
- [x] Los estados vacíos de Inicio distinguen «Todavía no hay marcas», «Todavía no hay prendas» (incluidas todas archivadas) y «Ningún resultado».
- [x] `pytest` completo en verde y `MEMORY.md` actualizado con el estado y las decisiones de T13–T17.

> **Verificación de T17 (10/12/2026):** `pytest` **548** en verde, sin tocar backend, tests ni CSS. `docs/design.md` se ajustó a lo implementado: los chips y «Limpiar todo» se ven solo con texto o filtros e incluyen «Texto: …»; la carpeta tiene «+ Carpeta», «+ Prenda» y «+ Conjunto»; los talles son etiquetas quitables en la hoja de edición y se muestran separados por coma en la ficha; el botón Lista/Miniaturas tampoco aparece en Archivadas, subcarpetas ni selector de piezas; y la carga de talles se ubica en la hoja. No hubo desvíos de CSS: no se cambió ningún color, tipografía, radio ni medida. Guion a 390 px con Chrome DevTools: (1) terceros sin sección de variantes, con «Ficha técnica» y sin tabla de stock; (2) ficha numérica con etiquetas 90/95/100, atajos de 44 px, `inputmode="numeric"` y error «El talle debe ser un entero positivo.»; (3) cambio de modo con un único diálogo de 0 y de 5 unidades, cancelar sin cambios y confirmar con la tabla vacía; (4) Inicio sin búsqueda con 6 tarjetas de marca de 174×64, Archivadas de 358×64 y últimas 4 de 174 px en miniatura, sin lista completa; (5) «alba» → contador «3 prendas», chips «Texto: alba», lista con ruta y miniaturas sin ruta; (6) carpeta en miniaturas y lista con la misma preferencia, «Lista» 82×44 y «Miniaturas» 118×44; (7) los cuatro estados vacíos se distinguen en una base temporal; (8) «Único» aparece en el filtro de talle solo con una prenda única y las variantes ofrecidas no incluyen terceros; (9) `scrollWidth` 390 en todos los estados, filtros y hoja de edición, foco de 2 px de acento, sin controles menores a 44 px (salvo los inputs de archivo de 1 px, ocultos a propósito) y sin errores de consola salvo `favicon.ico` 404. RNF-3 local se unificó en T18 (ver «Cierre de validación T13–T18», al final); la medición en el Android real con Wi-Fi queda pendiente, sin marcar como medida.

---

## T18 · Integración y regresión de T13–T17 ✅

**Objetivo:** cerrar las interacciones entre las tres specs y demostrar que una base existente se actualiza sin perder nada y que el rendimiento no se degradó.

**RF:** RNF-3 de la 001 y de la 002; RNF-4 de la 003; re-verifica RF-26/34/35/58/64/65/66 de la 001, RF-1/2/6/20/31/33/34/35 de la 002 y RF-6/11/12/18/19/28/30/31/32/33 de la 003.

**Archivos:** `backend/tests/test_performance.py`, `backend/tests/test_search_api.py`, `backend/tests/test_stock_model.py` o el test de migración, `backend/tests/test_frontend_*.py` si se agrega un contrato de la vista, `MEMORY.md`. Solo se toca código de producto si un test de integración encuentra un fallo.

**Tests primero:**
- Correr la suite completa y comprobar que sigue en verde con los tests nuevos de T13–T17.
- Migración: partir de una base temporal con el esquema anterior, datos de los cuatro tipos (marca propia con variantes y stock, marca de terceros con variantes sembradas, prenda numérica, prenda única futura) y arrancar la app dos veces; todo sigue igual, el modo por defecto es `numeric` y las variantes de terceros siguen ignoradas.
- Corpus de 500 prendas mezclando propias, terceros, numéricas, únicas, conjuntos y archivadas: la búsqueda sigue con 8 consultas fijas (`big_queries == small_queries`, `<= 12`), la lista de carpeta sigue en `<= 11` y no hay N+1; el presupuesto local de 2 s se mantiene.
- Contrato: Inicio sin texto ni filtros sigue devolviendo `results`, `total`, `filters` y `latest`; `total == len(results)`; `latest` tiene como máximo 4 y solo no archivadas; las rutas de marca, carpeta y Archivadas conservan su forma.
- Manual de punta a punta a 390 px: crear marca propia y de terceros, prenda numérica con stock, prenda única con stock, variante, conjunto, archivar/desarchivar, buscar y filtrar por «Único», cambiar de vista y volver a Inicio.

**Hecho cuando:**
- [x] `pytest` completo en verde, sin tests omitidos ni fallos intermitentes.
- [x] Una base con el esquema anterior se actualiza sin perder marcas, carpetas, prendas, fotos, talles, stock, variantes ni conjuntos; el modo de talles queda en `numeric` y las variantes ignoradas siguen ignoradas.
- [x] La búsqueda y la carpeta mantienen sus cotas de consultas y el presupuesto local; no aparecieron consultas por prenda.
- [x] El recorrido manual de punta a punta a 390 px funciona y no hay scroll horizontal.
- [x] No quedan referencias a tareas viejas ni duplicadas: T15/T16 están solo en la 003 y T13/T14 solo en la 001; la 002 remite a T14.
- [x] `MEMORY.md` queda con el estado final, las decisiones de `size_mode`/`talle = 0`/`latest` y los errores a evitar.

> **Verificación de T18 (10/12/2026):** línea base **548 tests** en verde; al cerrar, **553 tests** en verde en tres corridas completas consecutivas, sin omitidos ni fallos intermitentes (5 nuevos: 1 de migración con la base anterior completa y 4 de integración del corpus mixto). Migración: una base sin `size_mode` con propia con variantes/stock/fotos, tercera con dos variantes sembradas y su foto, prenda numérica, prenda sin talles (futura única), conjunto con pieza, archivada con stock, dos insumos y una nota con foto arranca dos veces; la columna se agrega una sola vez, todo se conserva, las prendas quedan en `numeric` y la prenda de terceros sigue con `variants: []`, `Ficha técnica`, `stock` ignorado en ficha/listas/filtros/conteos y movimiento a propia rechazado con `THIRD_PARTY_VARIANTS`. Corpus de **500 activos** (460 prendas + 52 conjuntos − 12 archivados) mezclando propias y terceros, numéricas y únicas, con y sin stock/variantes: búsqueda con **8 consultas fijas** (`big_queries == small_queries == 8`, `<= 12`) y carpeta con **8** (`<= 11`), sin N+1; contrato `results/total/filters/latest` con `total == len(results) == 500`, últimas 4 por alta y no archivadas, etiquetas y filtros coherentes, incluido «Único» (136 prendas) y variantes de terceros fuera. RNF-3 local quedó unificado en la medición de cierre de la segunda vuelta (ver «Cierre de validación T13–T18», al final de este archivo); el Android real sigue pendiente. Recorrido manual a 390 px: Inicio sin búsqueda, marcas, carpeta, ficha numérica, cambio a talle único con confirmación de **7 unidades** y tabla «Único» vacía, ficha de terceros sin variantes, alta y edición de prenda con talles 90/95/100, búsqueda «camisa» + «Único» (1 resultado), lista/miniaturas con preferencia compartida y recordada, Archivadas con archivar y desarchivar, insumos, notas y visor con anterior/siguiente y «Cerrar»; `scrollWidth = 390` en todas las pantallas, controles de 44 px (los checkboxes de insumos van dentro de un label de 64 px), textos en español y consola limpia (solo el 404 de `favicon.ico`).

---

## T19 · Foto de variante y limpieza del formulario 🟡 *(local verificado; falta Android)*

**Objetivo:** que crear o editar una variante con foto funcione igual que subir una foto de una prenda, un conjunto o una nota, y que un intento fallido no deje la foto elegida en la hoja para que la suba la variante siguiente. Corrección de campo del 10/12/2026 detectada en el Android real.

**RF:** RF-26 y RF-67 de la 001. Re-verifica RF-18, RF-20, RF-21, RF-22, RF-23, RF-24, RF-25, RF-29, RNF-1 y RNF-4 de la 001, y RF-27 a RF-30 de la 004 (notas y sus fotos no cambian).

**Archivos:** `frontend/js/api.js` (`createVariant` y `updateVariant` con `readResponse(await fetch(...))`), `frontend/js/views/garment.js` (al fallar el alta o la edición, limpiar los dos inputs de foto y la etiqueta «Foto elegida» además de mostrar el error), `frontend/js/ui.js` (solo si conviene centralizar el reset del selector junto a `bindPhotoPicker`/`pickedPhoto`), `backend/tests/test_frontend_variant_photo_api.py` (nuevo: test de contrato que lee `frontend/js/api.js`). Sin cambios de backend, del modelo de datos, de la compresión ni del cupo de cinco.

**Tests primero:**
- En `backend/tests/test_frontend_variant_photo_api.py`, un test de contrato que lea `frontend/js/api.js` con `Path(...).read_text(encoding="utf-8")` y compruebe que, en las ramas que mandan `FormData`, `createVariant` y `updateVariant` usan `readResponse(await fetch(...))`; de forma complementaria, que en todo el archivo no exista el patrón `readResponse(fetch(`. Debe fallar antes del arreglo, porque hoy las dos funciones pasan la promesa sin `await` (es el «response.json is not a function» del Android real).
- En el mismo archivo, comprobar que `sendPhoto`, `createSet` y `createNote` siguen con `await fetch(` dentro de `readResponse(` (hoy ya lo tienen; el test impide que un arreglo las rompa).
- `node --check` sobre `api.js`, `garment.js` y `ui.js`, y `pytest` completo en verde con el test nuevo.

**Prueba manual (Android real, después de los tests):**
1. Crear una variante con «Sacar foto»: se guarda con su foto, sin el error «response.json is not a function» y sin consumir cupo de la prenda.
2. Crear otra variante con «Elegir de la galería»: se guarda igual que con la cámara.
3. Abrir una variante existente **sin foto**, elegir una foto y guardar: la foto aparece en la ficha y el cupo de la prenda no cambia. Si la variante ya tiene foto, desde T25 la fila la muestra con «Eliminar» y la hoja no ofrece cámara ni galería hasta quitarla; después se agrega otra desde la hoja, sin reemplazo.
4. Forzar un fallo de subida (archivo inválido o error de red): se muestra el error, la variante no se guarda y la hoja queda con el nombre vacío y sin «Foto elegida».
5. Cerrar la hoja y crear una variante sin foto: queda sin foto; no hereda la foto del intento fallido.
6. Repetir la foto con cámara y con galería en una prenda, en un conjunto y en una nota: siguen funcionando como antes (su código de subida no cambió).

**Hecho cuando:**
- [x] El test de contrato nuevo arranca en rojo y queda en verde; `pytest` completo en verde y `node --check` sin errores.
- [x] `createVariant` y `updateVariant` esperan la respuesta (`readResponse(await fetch(...))`), ninguna función de `api.js` pasa `fetch(` sin `await` a `readResponse`, y `sendPhoto`, `createSet` y `createNote` siguen igual (RF-26, RF-67).
- [ ] En el Android real, una variante nueva con foto de cámara y otra con foto de galería se guardan sin error (RF-26, RF-67).
- [ ] En el Android real, agregar una foto a una variante existente **sin foto** se guarda y no altera el cupo de la prenda; si ya tiene foto, la fila la muestra con «Eliminar» y la hoja no ofrece cámara ni galería hasta quitarla, sin reemplazo (RF-26, RF-29; T25).
- [ ] Si el alta o la edición falla, se muestra el error en español, no se guarda la variante ni el cambio, la hoja queda sin nombre ni foto elegida y la siguiente variante sin foto no hereda la anterior (RF-67).
- [ ] Prendas, conjuntos y notas siguen subiendo fotos con cámara y de la galería sin cambios, y no se tocó el backend (RF-20, RF-21 de la 001; RF-30 de la 004).
- [ ] La prueba manual del Android real de arriba quedó hecha; sin ella no se marcan los criterios de RF-26 ni de RF-67. **T19 no se marca como hecha hasta entonces.**

> **Verificación local (10/12/2026):** el test de contrato nuevo arrancó en rojo (las dos funciones de variante) y quedó en verde; `pytest` **559** en verde (556 + 3) y `node --check` sin errores en `api.js`, `garment.js` y `ui.js`. En Chrome DevTools a 390 px (`emulate({viewport: "390x844x3,mobile,touch"})`) sobre una copia temporal de la base y `uploads/`: una variante nueva con foto simulada de galería se guardó con su foto (la prenda siguió con 1 foto), otra sin foto quedó con `photo: null`, editar una variante agregando foto la guardó, y con un archivo inválido el alta y la edición mostraron «el archivo no es una imagen», no guardaron nada y dejaron el nombre vacío, los dos inputs sin archivo y «Foto elegida» oculta; la variante siguiente sin foto no heredó nada. Prenda, conjunto y nota siguieron subiendo fotos (galería simulada): 2 fotos en la prenda, conjunto nuevo con 1 foto y nota nueva con 1 foto. Sin scroll horizontal (`scrollWidth = 390`); botones de la hoja de variante de 48 px. Las fotos de cámara y la prueba física siguen pendientes en el Android real (pasos 1 a 6 de arriba).

---

## T20 · Reglas de conjuntos en backend ✅

**Objetivo:** que las reglas de los conjuntos vivan en `sets.py` y la API las haga cumplir: creación condicional (en una marca propia, al menos una pieza propia; en una de terceros, sin piezas o con piezas de terceros), agregar y quitar piezas solo del mismo tipo de marca, conjuntos mixtos heredados que se conservan y solo se pueden depurar, un conjunto que se queda vacío sin bloquearse y movimientos entre tipos rechazados con los mensajes exactos. Sin frontend, sin tablas ni columnas nuevas y sin tocar el stock: un conjunto sigue sin filas propias en `stock`.

**RF:** RF-34, RF-37, RF-39, RF-40, RF-41, RF-46, RF-48, RF-68 y RF-69 de la 001; re-verifica RF-31 de la 002. RNF-4 (mensajes en español).

**Archivos:** `backend/services/sets.py` (funciones puras nuevas: error de creación por tipo de marca, error de pieza de otro tipo, definición única de mixto, error de movimiento de conjunto y de prenda que es pieza; `can_link` recibe los tipos de marca), `backend/services/errors.py` (mensaje exacto de `SET_PIECE_REQUIRED` y códigos nuevos `SET_PIECE_OTHER_TYPE`, `SET_MOVE_PIECES` y `GARMENT_MOVE_PIECE`), `backend/app.py` (`POST /api/sets`, `POST /api/sets/<id>/pieces`, `PATCH /api/garments/<id>` en el movimiento y `_piece_json` con `brand_type`), `backend/tests/test_sets.py`, `backend/tests/test_sets_api.py`, `backend/tests/test_garments_api.py` y `backend/tests/test_stock_api.py` (o `test_stock.py`) para el conjunto sin total. No se toca el frontend.

**Tests primero:**
- En `test_sets.py` (puro, sin base): la creación en propia sin pieza propia devuelve `SET_PIECE_REQUIRED` y con al menos una propia, `None`; en terceros sin piezas devuelve `None` y con una propia, `SET_PIECE_OTHER_TYPE`; agregar una pieza de otro tipo devuelve `SET_PIECE_OTHER_TYPE` y una del mismo tipo, `None`; el conjunto se reconoce como mixto cuando tiene piezas de los dos tipos y deja de serlo cuando todas son del mismo tipo, incluso si ese tipo no es el de su marca; el movimiento devuelve `SET_MOVE_PIECES` para un conjunto con piezas y `None` para uno vacío, y `GARMENT_MOVE_PIECE` para una prenda que es pieza, comparando los mensajes exactos.
- En `test_sets_api.py`: en una marca propia, `POST /api/sets` sin piezas responde 400 `SET_PIECE_REQUIRED` con «Un conjunto de una marca propia necesita al menos una pieza propia.» y con una pieza propia responde 201; con una pieza de terceros responde 400 `SET_PIECE_OTHER_TYPE`. En una marca de terceros, sin piezas responde 201 con `pieces: []` y la ficha se abre válida, y con piezas de terceros también; con una pieza propia responde `SET_PIECE_OTHER_TYPE`. `POST /api/sets/<id>/pieces` acepta una pieza del mismo tipo y rechaza la del otro tipo en los dos sentidos. Un conjunto mixto sembrado directo en la base (una fila de `SetPiece` a una pieza del otro tipo, sin pasar por la API) se abre con sus dos piezas —cada una con su `brand_type`—, rechaza agregar otra del otro tipo y permite quitar las que tiene sin borrar la prenda; un conjunto propio al que solo le quedan piezas de terceros y uno de terceros con solo piezas propias se conservan visibles y editables; si se quitan todas, el conjunto sigue con `pieces: []` y su aviso. Editar nombre, descripción o fotos con `PATCH` no cambia las piezas.
- En `test_garments_api.py`: mover a una marca de otro tipo un conjunto con piezas responde 400 `SET_MOVE_PIECES` con «No se puede mover un conjunto con piezas a una marca de otro tipo.» y no borra ni cambia nada; un conjunto vacío sí se mueve y queda en el destino; mover a una marca de otro tipo una prenda que es pieza de uno o más conjuntos responde 400 `GARMENT_MOVE_PIECE` con «No se puede mover una prenda que es pieza de un conjunto a una marca de otro tipo.» aunque no tenga stock, y después de quitarla de todos sus conjuntos se aplican las reglas de stock de la 002. Se reemplaza `test_set_can_move_to_a_third_party_brand_even_with_piece_stock`, que hoy espera que el movimiento se permita, por el caso nuevo; los movimientos dentro del mismo tipo conservan piezas, ficha y fotos, y los casos de T13/002 RF-31 siguen intactos.
- En `test_stock_api.py` (o `test_stock.py`): un conjunto propio con solo piezas de terceros no muestra total ni estado (`stock: null`), uno de terceros vacío tampoco, y un conjunto propio con al menos una pieza propia sigue mostrando el mínimo de sus piezas propias. No se agrega ninguna fila a `stock` ni se cambia `set_total`.
- `pytest` completo en verde. Los tests de T7 que hoy arman un conjunto propio con piezas de terceros se actualizan para sembrar el mixto directo en la base, sin dejar de comprobar que no se borra nada.

**Hecho cuando:**
- [x] `pytest` completo en verde y ningún test viejo quedó tapando las reglas nuevas.
- [x] En una marca propia no se crea un conjunto sin una pieza propia y el rechazo usa el mensaje exacto; con una pieza propia se crea. En una marca de terceros se crea sin piezas o con piezas de terceros, y su ficha vacía se abre válida (RF-37, RF-39, RF-48).
- [x] Agregar piezas solo acepta el mismo tipo de marca que el conjunto, en los dos sentidos; quitar siempre se permite y no borra la prenda (RF-40, RF-41, RF-69).
- [x] Un conjunto mixto sembrado en la base se abre como está, no acepta piezas del otro tipo, sí permite quitarlas y deja de ser mixto cuando todas son del mismo tipo; si queda vacío, avisa y no se borra (RF-68).
- [x] Mover a una marca de otro tipo un conjunto con piezas o una prenda que es pieza se rechaza con los mensajes exactos y sin borrar nada; un conjunto vacío sí se mueve y el movimiento dentro del mismo tipo conserva todo (RF-34).
- [x] Editar nombre, descripción o fotos de un conjunto no toca sus piezas, y un conjunto vacío no se bloquea (RF-46, RF-48).
- [x] No se agregó ninguna fila a `stock` ni se tocó el total calculado; un conjunto sin piezas propias o con solo piezas de terceros no muestra total ni estado (RF-68; 002 RF-3, RF-4).
- [x] Los textos de los errores están en español y se muestran tal cual los devuelve la API (RNF-4).

> **Verificación local (10/12/2026):** `pytest` **578** en verde (559 de la línea base + 19 tests nuevos o reemplazados). `sets.py` incorpora `create_error`, `piece_type_error`, `is_mixed` y `move_error`; `can_link` recibe los tipos de marca. `POST /api/sets` distingue propia (exige una pieza propia) de terceros (permite vacío) y `POST /api/sets/<id>/pieces` rechaza el otro tipo con `SET_PIECE_OTHER_TYPE`. Los mixtos heredados se sembraron directo en `SetPiece` (también los dos residuos) y se comprobó que se abren con `brand_type` por pieza, se pueden depurar y no se borran. `PATCH /api/garments/<id>` evalúa primero conjuntos (`SET_MOVE_PIECES`, `GARMENT_MOVE_PIECE`) y después las reglas de stock de 002 RF-31; un conjunto vacío se mueve entre tipos. El test de T18 del corpus mixto se ajustó a la prioridad nueva y conserva `THIRD_PARTY_VARIANTS` después de quitar la prenda de sus conjuntos. No se tocó el frontend, ni el modelo, ni las filas de `stock`.

---

## T21 · Interfaz de conjuntos ✅

**Objetivo:** que la hoja de alta y el detalle de un conjunto sigan las reglas nuevas en el celular: «Crear sin piezas» solo en marcas de terceros, selector filtrado al mismo tipo de marca, validación con el mensaje exacto en una marca propia, agregar y quitar piezas desde el detalle, conjunto mixto heredado visible y depurable, conjunto vacío con su aviso y la acción correcta, y la etiqueta «Conjunto» sin stock en Inicio y en la búsqueda. Solo frontend.

**RF:** RF-37, RF-39, RF-40, RF-41, RF-45, RF-46, RF-48, RF-68 y RF-69 de la 001; RNF-1 y RNF-4. No cambia el backend.

**Archivos:** `frontend/js/views/sets.js` (hoja de alta: «Crear sin piezas» solo en terceros, selector del mismo tipo y validación al guardar; detalle: agregar y quitar piezas, mixto heredado y vacío), `frontend/js/views/garment.js` (si el detalle del conjunto se dibuja ahí, incluida la etiqueta «Conjunto» y el aviso de vacío), `frontend/js/api.js` o `frontend/js/data.js` (solo si el selector necesita pedir las piezas candidatas por tipo, sin rutas nuevas), `frontend/index.html` (botones y avisos de la hoja y del detalle), `frontend/css/styles.css` (solo lo necesario para los botones y el aviso, sin tocar colores, tipografía ni medidas), `MEMORY.md`. Sin cambios en `backend/`.

**Tests primero:** no aplica pytest (es interfaz). Antes de tocar el código, escribir el guion manual y comprobar en la implementación actual qué falta:
1. Alta en marca propia: no hay «Crear sin piezas»; guardar sin piezas muestra «Un conjunto de una marca propia necesita al menos una pieza propia.» y no crea nada; con una pieza propia se crea.
2. Alta en marca de terceros: está «Crear sin piezas»; guardar sin piezas crea el conjunto vacío y su detalle muestra el aviso; el selector solo ofrece piezas de marcas de terceros.
3. Alta en marca propia: el selector solo ofrece piezas de marcas propias y no ofrece conjuntos.
4. Detalle con piezas: «Agregar pieza» ofrece solo del mismo tipo, agrega sin copiar ni borrar y «Quitar» quita sin borrar la prenda.
5. Detalle mixto heredado (sembrado en la base): se ven las piezas de los dos tipos, se pueden quitar, no se ofrece agregar del otro tipo y el conjunto se conserva.
6. Detalle vacío: aviso de conjunto vacío, la acción de agregar es del tipo correcto y el conjunto no se borra solo.
7. Inicio y búsqueda: un conjunto vacío de terceros se ve como «Conjunto» sin etiqueta de stock; con un filtro de estado no aparece.
8. A 390 px: sin scroll horizontal, botones de al menos 44 px, textos en español y foco visible.

**Prueba manual (390 px y `node --check`):** después de los cambios, recorrer los ocho casos con el guion de arriba y `emulate({viewport: "390x844x3,mobile,touch"})`; comprobar en la hoja y en el detalle que el selector no ofrece el otro tipo ni conjuntos, que el mensaje de propia es el exacto, que el mixto solo permite quitar y que el vacío conserva su aviso y su acción. Pasar `node --check` sobre `sets.js`, `garment.js` y los módulos tocados antes de abrir el navegador.

**Hecho cuando:**
- [x] En una marca propia la hoja no ofrece «Crear sin piezas» y al guardar sin piezas se ve el mensaje exacto, sin crear el conjunto; con una pieza propia se crea.
- [x] En una marca de terceros la hoja ofrece «Crear sin piezas», el conjunto vacío se crea y su ficha es válida con el aviso.
- [x] El selector de piezas, en el alta y en el detalle, ofrece solo prendas del mismo tipo de marca que el conjunto, nunca conjuntos, y no deja agregar una del otro tipo.
- [x] El detalle muestra las piezas con su foto, permite agregar y quitar sin borrar ni copiar prendas, y editar nombre, descripción o fotos no toca las piezas (RF-45, RF-46, RF-69).
- [x] Un conjunto mixto heredado se abre con sus dos tipos, permite quitar y no agregar del otro tipo; si queda con solo piezas del otro tipo que su marca, sigue visible y sin total ni estado; si queda vacío, avisa y no se borra (RF-68, RF-48).
- [x] En Inicio y en la búsqueda el conjunto se ve con la etiqueta «Conjunto» y sin etiqueta de stock cuando no tiene stock calculado, y con un filtro de estado no aparece.
- [x] A 390 px no hay scroll horizontal, los botones miden al menos 44 px, los textos están en español y el foco visible se ve; `node --check` pasa sin errores.
- [x] No se tocó el backend ni se agregaron rutas, tablas o dependencias.

> **Verificación local (10/12/2026):** `pytest` **578** en verde (sin cambios de backend) y `node --check` sin errores en `sets.js` y `garment.js`. Los candidatos del selector salen de `GET /api/search?brand_type=…` (la opción que ya existía; sin ruta nueva) y se filtran a `kind = prenda`, que ya excluye conjuntos y archivadas; en el detalle se descartan las piezas enlazadas. Hoja de alta en propia: sin «Crear sin piezas», solo piezas propias y, al guardar vacío, el mensaje exacto «Un conjunto de una marca propia necesita al menos una pieza propia.» con la hoja abierta y el total de conjuntos sin cambiar; con «Blusa P» se creó y la ficha mostró la pieza. En terceros: «Crear sin piezas» (358×48 px), solo «Falda T» y «Vestido T» en el selector, conjunto vacío creado con el aviso y `stock: null`; agregar «Falda T» la enlazó sin copiarla ni borrarla y quitarla devolvió el aviso sin borrar la prenda. Conjunto mixto sembrado en la base: abre con las dos piezas (`brand_type` propia y terceros), «Agregar pieza» ofrece solo el mismo tipo y excluye la ya enlazada, y quitar deja el residuo visible y sin total/estado. Un conjunto propio con solo piezas de terceros siguió visible y su selector ofreció solo prendas propias. Editar nombre y descripción conservó la pieza; subir una foto la conservó. Inicio y búsqueda: «Conjunto vacío prueba» apareció como «Conjunto» sin estado, con `stock: null`, y no apareció con `state=sin_stock`. A 390 px (`emulate({viewport: "390x844x3,mobile,touch"})`) `scrollWidth = 390` en hoja y ficha, 11 botones de la ficha con alto ≥44 px y foco visible de 2 px en «Crear sin piezas». No se cambiaron colores, tipografía ni medidas; el backend no se tocó.

---

> **Flujo de fotos (11/12/2026):** la tira de fotos de la hoja de alta y del detalle del conjunto no se toca en esta tarea; desde T24 rige el flujo nuevo: los dos botones de agregar una sola vez en el área de agregar, cada foto ya subida solo con «Eliminar», sin reemplazo y sin ofrecer agregar con cinco fotos (RF-21, RF-25). Editar nombre, descripción o fotos sigue sin tocar las piezas (RF-46).

---

## T22 · `docs/design.md` y verificación final de los conjuntos ✅

**Objetivo:** comprobar que la sección «Conjuntos: alta y detalle» de `docs/design.md` se cumple tal como está escrita y corregir solo los desvíos de implementación, sin cambiar colores, tipografía ni medidas, y sin perder lo que ya funcionaba en stock, búsqueda e Inicio.

**RF:** RNF-1 y RNF-4 de la 001; re-verifica RF-34, RF-37, RF-39, RF-40, RF-41, RF-45, RF-46, RF-48, RF-68 y RF-69 de la 001, RF-3, RF-4 y RF-31 de la 002, y RF-25, RF-26 y RF-30 de la 003.

**Archivos:** `docs/design.md` solo si la revisión encuentra una diferencia entre la guía aprobada y la implementación; `frontend/js/views/sets.js`, `garment.js`, `home.js`, `frontend/css/styles.css` e `index.html` solo para corregir un desvío comprobado; `backend/app.py` o los tests solo si la regresión encuentra un fallo; `MEMORY.md`. Sin funciones nuevas ni cambios de modelo.

**Tests primero:** no aplica pytest nuevo. Antes de mirar la interfaz, escribir el guion de revisión con estos casos:
1. Hoja de alta en propia y en terceros: «Crear sin piezas», selector filtrado, mensaje exacto y estado después de guardar.
2. Detalle: piezas con foto, agregar y quitar, editar sin tocar piezas.
3. Conjunto vacío y conjunto mixto heredado: aviso, acción correcta, piezas de ambos tipos, quitar y no agregar del otro tipo.
4. Inicio y búsqueda: «Conjunto» sin stock, ausencia con filtro de estado, últimas 4.
5. Estados vacíos que ya existen (sin marcas, sin prendas, ningún resultado) y los mensajes en español.
6. 390 px: sin scroll horizontal, botones de 44 px, foco de 2 px y etiquetas con texto además del color.
7. Accesibilidad: botones reales, `aria-label` en los de solo ícono y campos con su `label`.
8. Regresión: stock de una prenda propia, búsqueda con filtros e Inicio sin búsqueda siguen igual.

**Hecho cuando:**
- [x] La sección «Conjuntos: alta y detalle» de `docs/design.md` coincide con la implementación; si hubo un desvío, se corrigió el código o la guía, no las dos a medias.
- [x] Los ocho casos del guion se ven completos a 390 px (`emulate({viewport: "390x844x3,mobile,touch"})`), sin scroll horizontal y con botones de al menos 44 px.
- [x] Los mensajes de creación y de movimiento son los de la spec, en español, y los estados vacíos distinguen conjunto vacío, mixto heredado y piezas del mismo tipo.
- [x] La etiqueta «Conjunto» y la ausencia de stock se ven igual en Inicio, búsqueda, carpetas y últimas 4.
- [x] No se cambiaron colores, tipografía, radios ni medidas; cualquier cambio de medida quedó justificado.
- [x] `pytest` completo en verde, incluida la regresión de stock (conjunto sin total), búsqueda e Inicio.
- [x] `MEMORY.md` actualizado con el estado del cambio de conjuntos y lo aprendido.

> **Verificación de T22 (10/12/2026):** `pytest` **578** en verde, sin tocar backend, tests, CSS ni JS. La revisión de `docs/design.md` contra la implementación no encontró desvíos: la hoja de alta muestra «Crear sin piezas» solo en terceros, el selector pide `GET /api/search?brand_type=…` y filtra `kind = prenda`, el mensaje exacto de propia es «Un conjunto de una marca propia necesita al menos una pieza propia.», el detalle agrega/quita piezas sin copiarlas ni borrarlas, el mixto heredado muestra sus dos tipos y solo permite quitar, el vacío conserva su aviso y su acción, y Inicio/búsqueda/carpetas muestran «Conjunto» sin stock. Guion a 390 px con Chrome DevTools (`emulate({viewport: "390x844x3,mobile,touch"})`) sobre una base temporal con marca propia y de terceros, prendas con y sin stock, conjuntos con pieza, vacíos, mixto y residuo: (1) alta propia sin «Crear sin piezas», selector con solo «Blusa P» y, al guardar vacío, el mensaje exacto con la hoja abierta; con una pieza se creó y navegó a la ficha; (2) alta en terceros con «Crear sin piezas» (48 px), selector solo con «Falda T» y «Vestido T», conjunto vacío creado y ficha válida con el aviso; (3) detalle con pieza, foto, ruta y «Quitar», sin talles, variantes ni tabla de stock; editar nombre y descripción conservó la pieza; (4) conjunto propio vacío con aviso y sin stock; mixto con «Blusa P» y «Falda T», quitar en ambas y agregar solo propias; residuo propio con «Falda T» visible, sin total/estado y con agregar solo propias; (5) Inicio con las últimas 4, «Conjunto vacío» de terceros con solo «Conjunto»; búsqueda «Conjunto» con 6 resultados y etiquetas correctas; estado «Sin stock» → «Ningún resultado»; talle 90 → los conjuntos quedan excluidos; (6) estados vacíos «Todavía no hay marcas», «Todavía no hay prendas» + «Ir a Marcas» y «Ningún resultado»; (7) `scrollWidth = 390` en Inicio, carpetas, fichas, hojas y estados vacíos; botones de 44/48 px, foco visible de 2 px de acento, etiquetas con texto, barra inferior con Marcas activa en la ficha y oculta en hojas, y consola limpia (solo favicon); (8) regresión: stock de una prenda propia (90/95, total 7 y edición de una celda), búsqueda con texto y filtros, e Inicio sin búsqueda siguen igual. Los mensajes de movimiento se mantienen cubiertos por los tests de T20; la interfaz no ofrece mover una prenda a otra marca. No hubo cambios de colores, tipografía, radios ni medidas.

---

## T23 · Alta de conjunto tolerante a piezas ausentes o lista no disponible ✅

**Objetivo:** que el alta de un conjunto abra siempre y permita crear: si no hay prendas para elegir o la lista de prendas no está disponible, la hoja sigue abierta, el selector muestra «No hay prendas para elegir» y no aparece un error de la app; en una marca de terceros se crea vacío y en una propia se mantiene el mínimo de una pieza con su mensaje exacto. Solo frontend.

**RF:** RF-70 de la 001; re-verifica RF-37, RF-39 y RF-48 (ficha vacía válida, mensaje de propia y aviso de conjunto vacío), RNF-1 y RNF-4. No cambia el backend: `POST /api/sets` ya responde `SET_PIECE_REQUIRED` en propia sin piezas.

**Archivos:** `frontend/js/views/sets.js` (`pieceChecks` y `loadPieceOptions`, más sus dos llamadas), `backend/tests/test_frontend_set_pieces.py` (opcional: test de contrato que lee `sets.js`). Sin cambios en `backend/app.py`, en el modelo ni en `docs/design.md` (la sección «Conjuntos: alta y detalle» ya describe el comportamiento).

**Tests primero:**
- `node --check frontend/js/views/sets.js` antes de abrir el navegador.
- Test de contrato opcional en `backend/tests/test_frontend_set_pieces.py`: lee `frontend/js/views/sets.js` y comprueba que `loadPieceOptions` normaliza la respuesta con `Array.isArray(results)` y que el texto del estado vacío es exactamente «No hay prendas para elegir». No se intenta detectar el `...` con una expresión regular: sería frágil, y ese caso se verifica a mano (paso 1). Antes del arreglo el texto dice «Todavía no hay prendas para elegir.».
- `pytest` completo en verde antes y después.

**Prueba manual (390 px, `emulate({viewport: "390x844x3,mobile,touch"})`):**
1. Marca de terceros sin prendas: abrir «+ Conjunto» → la hoja se abre, el selector dice «No hay prendas para elegir» y no hay error de la app; «Crear sin piezas» crea el conjunto y su detalle muestra el aviso de conjunto vacío (RF-48).
2. Marca propia sin prendas: la hoja se abre con el mismo texto, sin «Crear sin piezas»; guardar sin piezas muestra «Un conjunto de una marca propia necesita al menos una pieza propia.» y no crea nada (RF-39).
3. Lista no disponible: bloquear `GET /api/search` en DevTools (o forzar `results` no-lista) y abrir el alta → la hoja se abre igual, con «No hay prendas para elegir» y sin el error de la app; en terceros se crea vacío (RF-70).
4. Con prendas disponibles: el selector sigue mostrando las casillas y el alta con piezas funciona como antes, sin conjuntos en la lista (RF-42).
5. Detalle de un conjunto vacío: se abre sin errores y conserva su acción de agregar (RF-48).

**Hecho cuando:**
- [x] `pieceChecks` devuelve siempre un arreglo y `...pieceChecks(items)` no rompe ni en el alta ni en el detalle; `loadPieceOptions` tolera `results` ausente o que no sea lista.
- [x] Sin prendas o sin lista, la hoja se abre, muestra «No hay prendas para elegir» y no muestra un error de la app; en terceros se crea vacío.
- [x] En una marca propia se mantiene el mínimo de una pieza y el mensaje exacto, y no se crea nada sin piezas.
- [x] El alta con prendas disponibles y el detalle vacío siguen funcionando, con el aviso de conjunto vacío.
- [x] A 390 px no hay scroll horizontal ni botones menores a 44 px, los textos están en español y `node --check` pasa sin errores.
- [x] `pytest` completo en verde; no se tocó el backend ni el modelo de datos.

> **Verificación local (11/12/2026):** el test de contrato `test_frontend_set_pieces.py` arrancó en rojo (sin `Array.isArray` y con el texto viejo) y quedó en verde; `pytest` **580** en verde (578 + 2) y `node --check frontend/js/views/sets.js` sin errores. En Chrome DevTools a 390 px (`emulate({viewport: "390x844x3,mobile,touch"})`) sobre una base temporal: (1) tercero sin prendas → hoja abierta, «No hay prendas para elegir», «Crear sin piezas» creó el conjunto vacío y su detalle mostró el aviso; (2) propia sin prendas → el mismo texto, sin «Crear sin piezas», y guardar sin piezas dejó el mensaje exacto «Un conjunto de una marca propia necesita al menos una pieza propia.» sin crear nada; (3) lista no disponible (se reemplazó `window.fetch` para rechazar `/api/search`) → hoja abierta con el texto, sin errores de consola y creación vacía en terceros; (4) con prendas disponibles → casillas de Blusa y Falda, sin conjuntos, y el alta con una pieza la enlazó; (5) detalle vacío → se abrió sin errores y conservó el aviso y la acción «Pieza». En las hojas `scrollWidth = 390` y los botones miden 48 px de alto. Además del `Array.isArray`, `loadPieceOptions` atrapa el fallo de red de la lista y lo trata como «no hay prendas» (RF-70), porque bloquear la respuesta hace que `fetch` rechace; no se tocó el backend ni el modelo.

---

## T24 · Fotos en prendas y conjuntos: solo «Eliminar» y un único lugar para agregar ✅

**Objetivo:** que en una prenda o en un conjunto los dos botones de foto estén una sola vez, en el área de agregar; que cada foto ya subida muestre solo «Eliminar» con confirmación; que con cinco fotos no se ofrezca agregar —tampoco al crear con cinco—; y que no quede ninguna acción de reemplazo por foto. El cupo de cinco, la compresión y el visor no cambian.

**RF:** RF-21, RF-24 y RF-25 (y RF-18, RF-20 y RF-23 siguen igual). Re-verifica RF-19 (con cinco no se ofrece agregar) y RF-62 (anterior/siguiente del visor siguen recorriendo el mismo orden). RNF-1 y RNF-4.

**Archivos:** `frontend/index.html` (se retiran los dos inputs `photo-replace-camera`/`photo-replace-gallery`), `frontend/js/views/garment.js` (tarjeta de foto: solo «Eliminar»; área de agregar: `photoChoiceButtons` una vez y solo si hay cupo; se retiran `replaceTarget` y el listener de los inputs `photo-replace-*`), `frontend/js/api.js` (se quita `replacePhoto`, que queda sin uso), `frontend/js/views/sets.js` (en el alta, cuando las fotos elegidas llegan a cinco, se dejan de ofrecer los dos botones), `frontend/css/styles.css` (solo si queda una clase sin uso), `backend/tests/test_frontend_photo_inputs.py` (contrato actualizado). Sin cambios de backend, modelo, compresión ni cupo: `PUT /api/photos/<id>` y su test de T4 quedan como están, pero la interfaz ya no los usa.

**Tests primero:**
- Actualizar `backend/tests/test_frontend_photo_inputs.py` **antes** del frontend y esperar **en rojo**: los contextos que exigen dos inputs pasan a ser solo los de agregar (`photo-add`, `set-create`, `variant-create`, `variant-edit`, `note-create`, `note-add`); se elimina `photo-replace` de la lista y se agrega la comprobación de que no quede ningún input `data-photo-context="photo-replace"` ni ningún `id="photo-replace…"`, y de que `frontend/js/api.js` ya no exporte `replacePhoto`.
- `pytest` completo en verde al terminar y `node --check` sobre `garment.js`, `sets.js` y `api.js`.

**Prueba manual (390 px):**
1. Prenda sin fotos: el área de agregar muestra «Sacar foto» y «Elegir de la galería» una sola vez y una tarjeta de placeholder; subir una foto la agrega al final.
2. Cada foto ya subida muestra una sola acción, «Eliminar»; al tocarla pide confirmación, elimina la foto y deja las demás en su orden.
3. Con cuatro fotos el área de agregar sigue ofreciéndose y la quinta se agrega; con cinco el área desaparece y queda el aviso de máximo, sin botones.
4. Al crear un conjunto con cinco fotos elegidas, los dos botones dejan de ofrecerse; con cuatro se ofrecen y el alta guarda las cinco.
5. Un conjunto se comporta igual que una prenda, y el visor se sigue abriendo desde cada foto, con anterior/siguiente en el mismo orden.
6. No hay ningún botón ni input de reemplazo por foto.

**Hecho cuando:**
- [x] El test de contrato actualizado arranca en rojo y queda en verde; `pytest` completo en verde.
- [x] En prenda y conjunto los dos botones de foto están una sola vez, en el área de agregar, y cada foto ya subida muestra solo «Eliminar» con confirmación (RF-21, RF-24).
- [x] Con cinco fotos el área de agregar no se ofrece, tampoco al crear con cinco, y para agregar otra hay que eliminar una; eliminar libera el lugar y la nueva queda al final (RF-19, RF-21, RF-24).
- [x] Se retiraron `replaceTarget`, el listener de `photo-replace-*`, los dos inputs y `replacePhoto`; no queda ninguna acción de reemplazo (RF-25).
- [x] Cupo de cinco, compresión a 1600 px, visor y confirmaciones de borrado no cambian; no se tocó el backend ni el modelo (RF-18, RF-20, RF-23, RF-62).
- [x] A 390 px no hay scroll horizontal, los botones miden al menos 44 px y los textos están en español; `node --check` sin errores.

> **Verificación local (11/12/2026):** el test de contrato arrancó en rojo (`photo-replace` y `replacePhoto` todavía presentes) y quedó en verde; `pytest` **581** en verde (580 + el test nuevo) y `node --check` sin errores en `garment.js`, `sets.js` y `api.js`. En Chrome DevTools a 390 px (`emulate({viewport: "390x844x3,mobile,touch"})`) sobre una base temporal: prenda sin fotos con el área de agregar una sola vez, dos botones (44 y 51,6 px) y placeholder; con una foto, solo «Eliminar» y el área de agregar; con cuatro, el área sigue y la quinta se sube; con cinco, el área desaparece, queda el aviso de máximo y las cinco tarjetas muestran solo «Eliminar»; eliminar la primera con confirmación deja las fotos 2 a 5 en orden, devuelve el área de agregar y la foto nueva queda al final (posición 6). El visor abrió en la primera foto de la tira y «siguiente» pasó a la segunda. El conjunto se comportó igual (cinco fotos, sin talles, stock ni variantes). En el alta de conjunto, con cuatro fotos elegidas se ven «4 fotos elegidas» y los dos botones (48 px), con cinco se ocultan ambos y se conserva la etiqueta; el alta con cinco guardó el conjunto y su ficha abrió sin área de agregar, y al reabrir la hoja los botones vuelven a ofrecerse. `scrollWidth = 390` en todas las pantallas, sin errores de consola y sin acciones de reemplazo.

---

## T25 · Fotos en variantes y notas, y verificación final ✅

**Objetivo:** cerrar el flujo nuevo en las dos fichas que faltan: una variante con foto la muestra con «Eliminar» en su fila y no ofrece cámara ni galería hasta quitarla, y su hoja de edición solo agrega foto si no tiene; una nota con fotos ya subidas muestra solo «Eliminar» por foto y el área de agregar una sola vez, y con cinco no se ofrece —tampoco al crear—. Después, la verificación final a 390 px de prendas, conjuntos, variantes y notas.

**RF:** RF-26, RF-29 y RF-33 de la 001; RF-23, RF-26, RF-28, RF-30 y RF-33 de la 004. Re-verifica RF-21, RF-24, RF-25 y RF-62 de la 001 y RF-27, RF-29 y RF-34 a RF-37 de la 004 (cupo y visor no cambian), RNF-1 y RNF-4 de la 001, y RNF-1, RNF-2 y RNF-4 de la 004.

**Archivos:** `frontend/js/views/garment.js` (fila de la variante: «Eliminar» de la foto, con confirmación, junto a «Eliminar variante»; hoja de edición: sin selector de foto si ya tiene), `frontend/js/views/notes.js` (tarjeta de foto: solo «Eliminar»; alta: los dos botones se ocultan al llegar a cinco; detalle: área de agregar una vez con menos de cinco), `frontend/js/views/sets.js` solo si la verificación final encuentra un desvío, `frontend/css/styles.css` solo si hace falta para los botones, `docs/design.md` solo si la verificación encuentra una diferencia con la guía aprobada. Sin cambios de backend, modelo, compresión ni cupo.

**Tests primero:** no aplica pytest nuevo (es interfaz). Antes de tocar el código, escribir el guion manual con estos casos y comprobar en la implementación actual qué falta:
1. Variante con foto: la fila muestra la foto con «Eliminar» (hoy dice «Quitar») y «Eliminar variante» aparte; «Eliminar» pide confirmación, deja la variante sin foto y no la borra.
2. Variante con foto: la hoja de edición no ofrece cámara ni galería (hoy sí las muestra); al quitar la foto desde la fila, la hoja vuelve a ofrecerlas y se agrega una nueva, sin reemplazo.
3. Variante sin foto: la hoja ofrece «Sacar foto» y «Elegir de la galería» y la foto se guarda sin consumir el cupo de la prenda (RF-26 sigue igual).
4. Nota con fotos: cada foto muestra solo «Eliminar» (hoy dice «Quitar»), pide confirmación y conserva el orden; el área de agregar aparece una vez con menos de cinco.
5. Nota en el alta: al elegir cinco fotos, los dos botones dejan de ofrecerse (hoy solo cambia la etiqueta); con menos se ofrecen y la nota se crea con las fotos.
6. Nota abierta con cinco: no se ofrece agregar; al eliminar una, el área vuelve.
7. Nota sin fotos: no hay tira ni placeholder, pero sí el área de agregar.
8. Regresión: prenda y conjunto con el flujo de T24, cupo de cinco, visor con anterior/siguiente y «Cerrar», y borrados con confirmación.

**Prueba manual (390 px, `emulate({viewport: "390x844x3,mobile,touch"})`), después de los cambios:** recorrer los ocho casos; comprobar que «Eliminar» de la foto de la variante no la borra y que el cupo de la prenda no cambia; que el visor abre las fotos de variante y de nota con la versión de hasta 1600 px; que con cinco fotos no se ofrece agregar en prenda, conjunto, variante ni nota; y que no hay acciones de reemplazo en ninguna pantalla. `node --check` sobre `garment.js`, `notes.js` y `sets.js` antes de abrir el navegador.

**Hecho cuando:**
- [x] Una variante con foto la muestra con «Eliminar» en su fila, con confirmación; ese «Eliminar» no borra la variante y no cambia el cupo de la prenda, y «Eliminar variante» sigue siendo otra acción (RF-26, RF-29, RF-33).
- [x] La hoja de edición de una variante con foto no ofrece cámara ni galería hasta quitarla; sin foto sí las ofrece y la nueva se guarda sin consumir el cupo de la prenda (RF-26, RF-29).
- [x] Una nota con fotos ya subidas muestra solo «Eliminar» por foto, con confirmación, y el área de agregar con los dos botones una sola vez; con cinco no se ofrece, tampoco al crear (004 RF-23, RF-26, RF-28, RF-30, RF-33).
- [x] Una nota sin fotos conserva el área de agregar, y al quitarle la última foto queda sin tira y con el área.
- [x] Cupo de cinco, compresión a 1600 px, visor y borrados con confirmación no cambian, y no hay ninguna acción de reemplazo por foto en prendas, conjuntos, variantes ni notas (001 RF-21, RF-24, RF-25, RF-62; 004 RF-27, RF-29, RF-34 a RF-37).
- [x] La verificación final a 390 px de prendas, conjuntos, variantes y notas está hecha: sin scroll horizontal, controles de al menos 44 px y textos en español (001 RNF-1, RNF-4; 004 RNF-1, RNF-2).
- [x] `pytest` completo en verde y `node --check` sin errores; no se tocó el backend ni el modelo de datos.

> **Verificación local (11/12/2026):** `pytest` **581** en verde y `node --check` sin errores en `garment.js`, `notes.js` y `sets.js` (el test de contrato de `index.html`/`api.js` sigue igual y pasa). En Chrome DevTools a 390 px (`emulate({viewport: "390x844x3,mobile,touch"})`) sobre una base y `uploads/` temporales: la fila de una variante con foto muestra «Editar», «Eliminar» (foto) y «Eliminar variante»; «Eliminar» pide confirmación con el aviso de que la variante queda sin foto y el cupo no cambia, quita solo la foto y la variante sigue existiendo. La hoja de edición de esa variante no muestra «Sacar foto» ni «Elegir de la galería» y explica que la foto se quita desde la fila; al quitarla, la hoja vuelve a ofrecer los dos botones. Una variante sin foto los ofrece desde el alta y la edición. En las notas, cada foto muestra solo «Eliminar» con confirmación, el área de agregar aparece una sola vez con menos de cinco, con cinco no se ofrece (se comprobó la nota abierta con cinco y el alta al elegir cinco archivos, donde los dos botones se ocultan y queda «Fotos elegidas: 5 de 5»), al eliminar una foto el área vuelve y el orden se conserva, y una nota sin fotos no tiene tira ni placeholder pero sí el área. En el alta se ofrecen con menos de cinco y la nota se creó con tres fotos (alta verificada por API porque el servidor de desarrollo rechaza el `multipart` en chunks que genera la carga de archivos por CDP; el camino de `createNote` no cambió). Regresión: prenda y conjunto con el flujo de T24 (área de agregar una vez, solo «Eliminar» por foto), visor con anterior/siguiente y «Cerrar», y cupo, compresión y confirmaciones sin cambios. `scrollWidth = 390`, sin botones visibles menores a 44 px y todo en español. No se tocó backend, modelo, compresión ni cupo.

---

## Correcciones de la validación (primera vuelta) ✅

**RF:** RF-2, RF-8, RF-11, RF-21, RF-27, RF-34, RF-35, RF-38, RF-49.

**Archivos:** `frontend/js/views/garment.js`, `folders.js`, `brands.js`, `archived.js`, `home.js`, `sets.js`, `frontend/js/data.js`, `frontend/js/ui.js`, `frontend/index.html`, `backend/app.py`, `backend/services/errors.py`, tests de marcas, carpetas, prendas, variantes, conjuntos y fotos.

**Hecho cuando:**
- [x] Borrar prenda, carpeta o marca muestra el aviso con los conjuntos que quedaron vacíos antes de navegar.
- [x] Los inputs de foto ya no fuerzan la cámara (`capture` eliminado); queda pendiente la prueba en el Android real. **Reemplazado por T11 (corrección de campo del 09/12/2026):** en el Android real eso dejó solo la galería, así que ahora hay dos botones, «Sacar foto» y «Elegir de la galería».
- [x] `PATCH /api/garments/<set>` rechaza `fabric` con `SET_FABRIC`.
- [x] La ruta de la interfaz usa `>` en ficha, migas, opciones y Archivadas.
- [x] Las confirmaciones de borrado muestran siempre carpetas, prendas, variantes y fotos, aunque sean 0.
- [x] El borrado masivo devuelve `photo_file_errors` si no pudo borrar algún archivo, sin dejar de borrar la fila.
- [x] Tests nuevos de renombrar vacío (marca, carpeta, variante), mover carpeta/prenda con ficha, fotos, variantes y conjuntos, y fallo al borrar archivos.
- [x] `pytest` en verde: 179 tests.

---

## Al cerrar cada tarea

- `pytest` en verde antes de marcar los criterios; con rojo, la tarea no está hecha.
- Actualizar `MEMORY.md`: estado, decisiones nuevas (con su porqué) y errores a evitar; máximo ~50 líneas.
- Si aparece una regla permanente, proponerla para `AGENTS.md` en lugar de dejarla en la memoria.

---

## Cierre de la validación T13–T18 (segunda vuelta, corregida) ✅

**Frontend/back:** cerrar los puntos de código de la validación sin agregar funciones nuevas.

**Stock viejo en terceros (decisión del usuario, corregida):**
- `stock.move_from_third_party_error(kind, stored_variants, target_type, has_stock_rows=False)` rechaza al pasar una prenda de terceros a una marca propia si hay **al menos una fila** de stock guardada, aunque su cantidad sea 0. Si hay variantes guardadas responde `THIRD_PARTY_VARIANTS`; si solo hay filas, `THIRD_PARTY_STOCK` (mensaje en español). No se borra nada.
- `PATCH /api/garments/<id>` le pasa `_stock_has_rows_for_garment` (consulta `first`, no el total). Una prenda de terceros sin variantes ni filas se puede mover; propia→terceros sigue rechazando stock > 0 o variantes con `STOCK_TO_THIRD_PARTY`.
- Tests: `test_stock.py` cubre la función pura (fila guardada aunque sea 0, prioridad de variantes, conjunto, terceros→terceros); `test_garments_api.py` siembra filas de `Stock` y comprueba el 400 `THIRD_PARTY_STOCK` sin borrar nada, la prioridad `THIRD_PARTY_VARIANTS` con filas y variantes, y que sin filas ni variantes se permite. La ida y vuelta con una fila en 0 ahora se rechaza al volver a propia, aunque el total sea 0.

**Limpieza:** se quitó `ui.parseSizes` (sin usos) y se agregó `decoding="async"` a `ui.thumbnail`, que mantiene `loading="lazy"` y los tamaños fijos; era lo pedido por el plan de la 003 (RF-31/32/33).

**RNF-3 local unificado (evidencia indicativa, no Android):**
- Corpus único de **500 activos**: 450 prendas activas + 50 conjuntos activos; 10 prendas y 2 conjuntos archivados. Se sembró con `seed_mixed_corpus` de `test_performance.py` sobre una base y un `uploads/` temporales.
- Fotos reales: `seed_mixed_corpus` ahora escribe **512 archivos JPEG** en `uploads/` (uno por fila `Photo`, incluidos conjuntos), no solo nombres; el test de presupuesto local comprueba que el archivo existe.
- Método: servidor Flask local con esa base temporal, Chrome DevTools con `emulate({viewport: "390x844x3,mobile,touch"})`, marcas de DOM y Resource Timing, dos corridas. Inicio se mide hasta las 3 tarjetas de marca + 4 últimas tarjetas; resultados con `q=n` hasta `total 500`, contador y miniaturas visibles cargadas (incluye los 250 ms de debounce).
- Resultado local: Inicio **113 ms** (DOM) y **132–142 ms** pintado; resultados: contador **439–625 ms** y miniaturas visibles **485–629 ms**, API `/api/search` **39–99 ms**; `scrollWidth = 390`. Todo por debajo de 3 s en local; la medición en el **Android real sigue pendiente y no se marca**. Estas cifras reemplazan las mediciones locales anteriores de T4, T16, T17 y T18.

**Cierre:** `pytest` **556** en verde (553 de la línea base + 3 nuevos) y `node --check` en `ui.js`.
