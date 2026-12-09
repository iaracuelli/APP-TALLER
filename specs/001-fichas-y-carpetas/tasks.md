# Tareas 001 · Fichas de prendas y carpetas

> 13 tareas (T0 a T12): once de implementación, una ronda de correcciones de la validación y dos correcciones de campo pedidas por el usuario. Se hacen en orden: cada una deja `pytest` en verde y la app usable.
> **Ninguna tarea se da por hecha con `pytest` en rojo.** La última (T9, rendimiento) es la recortable si hay que reducir alcance: las nueve anteriores funcionan sin ella.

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

**Objetivo:** que en el Android real cada acción de foto tenga su propio botón —«Sacar foto» abre la cámara y «Elegir de la galería» abre la galería—, al cargar una ficha o una nota y también al agregar o reemplazar una foto en una ficha o una nota ya abierta, sin cambiar la compresión, el cupo de cinco ni los avisos. Corrección de campo del 09/12/2026 pedida por el usuario.

**RF:** RF-21 de la 001 (prenda, conjunto y variante; agregar y reemplazar) y RF-30 de la 004 (alta de nota y nota abierta). Re-verifica RF-18, RF-20, RF-25 y RF-38 de la 001 y RF-27, RF-29 y RF-33 de la 004 (mismo cupo, misma compresión, sin reemplazo de foto en notas), RNF-1 (44 px) y RNF-4 (textos en español).

**Archivos:** `frontend/index.html` (cada input de foto se parte en dos, con un `data-photo-context` por lugar: `photo-add` → `photo-add-camera`/`photo-add-gallery`, `photo-replace` → `photo-replace-camera`/`photo-replace-gallery`, `set-create` → `set-create-photos-camera`/`-gallery`, `variant-create` → `variant-create-photo-camera`/`-gallery`, `variant-edit` → `variant-edit-photo-camera`/`-gallery`, `note-create` → `note-create-photos-camera`/`-gallery`, `note-add` → `note-photo-add-camera`/`-gallery`; y dos botones de 44 px en cada lugar), `frontend/js/views/garment.js` (tira de fotos, «Reemplazar» de cada foto y hojas de variante), `frontend/js/views/sets.js` (alta de conjunto, si conserva su propio input), `frontend/js/views/notes.js` (alta de nota y «Agregar foto» de la nota abierta), `frontend/css/styles.css` (dos botones por lugar, de 44 px, sin tocar colores), `docs/design.md` (ficha de prenda y Notas: «Cámara o galería» pasa a «Sacar foto» y «Elegir de la galería», sin cambiar colores ni medidas), `backend/tests/test_frontend_photo_inputs.py` (nuevo: test de contrato que lee `frontend/index.html`).

**Tests primero:**
- En `backend/tests/test_frontend_photo_inputs.py`, un test de contrato que lea `frontend/index.html` con `Path(...).read_text(encoding="utf-8")`, agrupe los `<input type="file" accept="image/*">` por su `data-photo-context` y exija, para cada contexto (`photo-add`, `photo-replace`, `set-create`, `variant-create`, `variant-edit`, `note-create`, `note-add`), exactamente dos inputs: uno con `capture="environment"` y otro sin `capture`. Además, que no quede ningún contexto con un solo input. Se escribe antes del frontend y se espera **en rojo** (hoy hay un input por contexto); no toca backend ni la base.
- `node --check` sobre `garment.js`, `sets.js`, `notes.js` y `ui.js` antes de abrir el navegador, y `pytest` completo en verde con el test nuevo.

**Prueba manual (Android real, después de los tests):**
1. Ficha de prenda sin fotos: en la tira se ven «Sacar foto» y «Elegir de la galería»; «Sacar foto» abre la cámara y guarda la foto comprimida, y «Elegir de la galería» abre la galería y guarda la elegida.
2. Ficha de prenda con una foto: «Reemplazar» ofrece las dos acciones; reemplazar con la cámara y con la galería mantiene el total de fotos y el cupo.
3. Variante: al crearla y al editarla, cada botón abre lo que corresponde y la variante queda con su foto sin consumir cupo de la prenda.
4. Nota nueva: los dos botones están en la hoja; «Elegir de la galería» permite elegir varias y «Sacar foto» toma una por vez, respetando el máximo de cinco.
5. Nota abierta con menos de cinco fotos: «Agregar foto» ofrece los dos botones y la foto aparece al final de la tira; con cinco, no se ofrece ninguno.
6. Conjunto: se comporta igual que una prenda.
En todos los casos, ningún botón abre la opción del otro y los avisos de error son los mismos de antes.

**Hecho cuando:**
- [x] El test de contrato nuevo arranca en rojo y queda en verde; `pytest` completo en verde y `node --check` sin errores.
- [ ] En prenda, conjunto y variante hay dos botones separados, «Sacar foto» y «Elegir de la galería», al agregar y al reemplazar, y cada uno abre lo que dice (RF-21). **Pendiente de prueba manual en el Android real.**
- [ ] En el alta de una nota y en una nota abierta hay dos botones separados, con el mismo cupo y los mismos avisos (RF-30 de la 004). **Pendiente de prueba manual en el Android real.**
- [x] La compresión a 1600 px, el cupo de cinco y el rechazo de archivos inválidos no cambian; no se tocó el backend ni el modelo de datos.
- [x] `docs/design.md` dice en la ficha y en Notas «Sacar foto» y «Elegir de la galería», sin cambios de colores ni de medidas.
- [x] A 390 px los dos botones se ven completos, miden al menos 44 px y no generan scroll horizontal (RNF-1); los textos están en español.
- [ ] La prueba manual del Android real de arriba quedó hecha y recién entonces se marcan los criterios de RF-21 y RF-30.

> Verificación local (09/12/2026): `pytest` 487 tests en verde y `node --check` sin errores. En Chrome DevTools a 390 px se comprobaron los dos botones en tira de prenda/conjunto, en reemplazar, en alta/edición de variante, en alta de conjunto, en alta de nota y en nota abierta (con y sin fotos): todos miden al menos 44 px, sin scroll horizontal y con los textos en español; cada botón dispara su input (cámara con `capture="environment"`, galería sin `capture`) y la galería conserva `multiple` en alta de nota y de conjunto. Falta la prueba física en el Android real (T11, pasos 1 a 6).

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
