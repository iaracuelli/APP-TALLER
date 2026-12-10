# Tareas 002 · Stock por variante y talle

> Cinco tareas (T0 a T4), en orden, una por área: modelo y servicio puro → API de la celda → estado en las respuestas → pérdidas y movimiento → pantalla. Cada una empieza por sus tests y deja `pytest` en verde.
> **Ninguna tarea se da por hecha con `pytest` en rojo.** Al terminar cada una se actualiza `MEMORY.md` (estado, decisiones nuevas y errores a evitar).
>
> **Cambios de campo (09/12/2026):** aprobados. La 002 **no agrega tareas duplicadas**: RF-33 (columna «Único»), RF-34 (aviso de unidades al cambiar de modo) y RF-35 (borrado del stock del modo anterior) se implementan en **T14 de `specs/001-fichas-y-carpetas/tasks.md`**, porque el modo de talles vive en la prenda y la tabla de stock es el mismo componente. Las decisiones de representación (`stock.UNIQUE_TALLE = 0`), migración y cambio de modo están en `plan.md`; T13 de la 001 cubre además RF-31 (movimiento con variantes).

---

## T0 · Modelo `stock` y servicio puro

**Objetivo:** crear la tabla que guarda una cantidad por prenda, variante (o «Sin variante») y talle, con unicidad real en SQLite, y el servicio `stock.py` con todas las cuentas de la spec, probado sin base.

**RF:** RF-2 (forma de la fila y unicidad), RF-3 (mínimo de piezas), RF-6, RF-14, RF-15, RF-16, RF-17, RF-18, RF-19 (validación de la cantidad), RF-21, RF-22 (total y umbral), RF-23 (etiquetas), RF-27, RF-28, RF-29, RF-30 (conteos de pérdida), RF-31 (regla del movimiento a terceros). Habilita RNF-3.

**Archivos:** `backend/models.py` (`stock`), `backend/services/stock.py` (nuevo), `backend/services/errors.py`, `backend/app.py` (solo el import de `Stock` para que `create_all` la cree), `backend/tests/test_stock.py` (nuevo), `backend/tests/test_stock_model.py` (nuevo).

**Tests primero:**
- `test_stock.py` (puro, sin base): `normalize_quantity` con 0, 7, 9999, `" 12 "`, −1, 2,5, 2.5, `"dos"`, `None`, `True`, `""` y `"   "`; `total` con 2 variantes × 3 talles más «Sin variante»; `state`/`summary` con 0, 1, 6, 7 y 100; las cuatro etiquetas exactas; `set_total` con 8 y 3 → 3, con una pieza sola y con lista vacía; `loss_for_variant` (no suma «Sin variante»), `loss_for_sizes` (dos talles), `loss_for_garments` (incluye archivada, ignora conjunto), `removed_sizes` y `move_to_third_party_error` (prenda con 2 → error; prenda con 0 y conjunto → `None`; las carpetas no pasan por el servicio: se rechazan siempre en la ruta de la 001).
- `test_stock_model.py` (base temporal): dos filas (`prenda`, sin variante, 90) dan `IntegrityError`; (`prenda`, variante 3, 90) y (`prenda`, sin variante, 90) conviven; el `CHECK` rechaza cantidad −1 y `variante_id` incoherente con `variante_key`; arrancar la app sobre una base con marca, carpeta, prenda y variantes no pierde nada y `stock` queda vacía.

**Hecho cuando:**
- [x] `pytest` en verde con `test_stock.py` y `test_stock_model.py`, y los 180 tests anteriores siguen pasando.
- [x] Insertar dos veces la misma celda «Sin variante» (prenda, talle 90) falla en la base, y la celda con variante convive con ella.
- [x] La base rechaza una cantidad negativa y una fila con `variante_id` nulo y `variante_key` distinta de 0 (o al revés).
- [x] Arrancar la app con datos existentes no borra nada y agrega la tabla `stock` vacía (RNF-3).
- [x] `stock.py` no importa Flask ni SQLAlchemy.

---

## T1 · API: leer y editar el stock desde la ficha

**Objetivo:** que el detalle de una prenda traiga sus cantidades y que se pueda guardar una celda, con todos los rechazos y sin tocar nada más de la ficha.

**RF:** RF-1 (solo marcas propias), RF-2, RF-6, RF-7, RF-8, RF-9, RF-10, RF-11, RF-12, RF-13, RF-14, RF-19, RF-20 (rechazos en conjuntos y terceros), RF-26, RF-32, RNF-2 (mensajes en español).

**Archivos:** `backend/app.py` (`GET /api/garments/<id>` extendido, `PUT /api/garments/<id>/stock`, helper de lectura del stock), `backend/services/stock.py` (`should_create_unvariant_row`), `backend/services/errors.py`, `backend/tests/test_stock_api.py` (nuevo).

**Tests primero:** en `test_stock_api.py`: la ficha de una prenda propia trae `stock.rows`, `total`, `state` y `editable`; guardar 5 en el talle 90 lo devuelve y reabrir la ficha lo muestra (RF-13); guardar 0 se acepta (RF-14); −1, 2,5, 2.5, «dos», vacío y solo espacios responden con su código y la cantidad anterior no cambia (RF-15 a RF-19); guardar sin variantes crea la fila «Sin variante» una sola vez y guardar 0 sin variantes no crea ninguna (RF-2); agregar una variante después deja el stock anterior en «Sin variante» y la variante nueva aparece en 0 (RF-10); agregar un talle lo muestra en 0 en cada variante y en «Sin variante» (RF-8); agregar una segunda variante la muestra en 0 (RF-11); renombrar la variante conserva (RF-12); archivar y desarchivar conserva y devuelve la misma etiqueta (RF-32); un talle fuera de la ficha, una variante de otra prenda, un conjunto (`STOCK_ON_SET`) y una prenda de terceros (`STOCK_ON_THIRD_PARTY`) se rechazan; una prenda de terceros trae `state: "ficha_tecnica"`, `rows: []` y `editable: false` (RF-1, RF-20); ninguna respuesta trae autor ni historial (RF-26).

**Hecho cuando:**
- [x] `pytest` en verde con `test_stock_api.py` (y el resto de la suite).
- [x] Guardar una celda devuelve `{"cell": …, "stock": {total, state, label}}` y la ficha siguiente dice lo mismo.
- [x] Cada valor inválido (negativo, decimal con coma y con punto, texto, vacío, solo espacios) se rechaza con su mensaje y deja intacta la última cantidad válida.
- [x] Sin variantes, el primer guardado mayor que 0 crea una sola fila «Sin variante»; guardar 0 no la crea y, si ya existe, la deja en 0.
- [x] Agregar un talle o una variante no reinventa cantidades: los valores anteriores siguen en su lugar y lo nuevo se lee en 0.
- [x] Conjunto y prenda de terceros no aceptan la celda, y la ficha de terceros no expone filas.

---

## T2 · Estado de stock en ficha, listas y conjuntos (en bloque)

**Objetivo:** que cada prenda y cada conjunto traigan su total y su etiqueta en la ficha y en las listas, con el mismo cálculo y sin sumar consultas por prenda.

**RF:** RF-3, RF-4, RF-5, RF-21, RF-22, RF-23, RF-25, RNF-4.

**Archivos:** `backend/app.py` (resumen de stock en bloque, total de conjuntos, `stock` en `GET /api/folders/<id>` y `GET /api/archived`), `backend/tests/test_stock_api.py` (casos nuevos), `backend/tests/test_performance.py` (cota de consultas).

**Tests primero:** en `test_stock_api.py`: un conjunto de marca propia con piezas propias de 8 y 3 trae `stock.total == 3` y «Poco stock»; una pieza de terceros no cambia el total; con una sola pieza el total es el de la pieza; con una pieza propia archivada de 5 y otra de 8 da 5 y la pieza sigue marcada archivada (RF-5); sin piezas propias, vacío o en marca de terceros trae `stock: null` (RF-4); umbrales 0, 1, 6 y 7 en un conjunto y en una prenda (RF-22); la misma prenda da el mismo `total` y `label` en la ficha, en la carpeta y en archivadas (RF-21, RF-25). En `test_performance.py`: la lista de 25 prendas con stock usa el mismo número de consultas que una sin stock, `big_queries == small_queries` y `big_queries <= 11`.

**Hecho cuando:**
- [x] `pytest` en verde con los tests nuevos y `test_performance.py` actualizado.
- [x] Un conjunto de marca propia con piezas propias de totales 8 y 3 devuelve 3; con piezas de terceros no cambia; sin piezas propias, vacío o de terceros devuelve `stock: null`.
- [x] La ficha, la lista de carpeta y la de archivadas devuelven el mismo `total` y la misma `label` para la misma prenda.
- [x] La lista de una carpeta con 25 prendas con stock no hace más consultas que una sin stock, y el número no depende del total de prendas.
- [x] Las cuatro etiquetas salen del servicio (`STATE_LABELS`) y no hay textos de estado duplicados en el backend.

---

## T3 · Pérdidas de stock y movimiento entre marcas

**Objetivo:** que toda baja avise cuántas unidades se pierden antes de borrar y que mover a una marca de terceros no esconda stock sin aviso.

**RF:** RF-27, RF-28, RF-29, RF-30, RF-31.

**Archivos:** `backend/app.py` (previews y borrados de variante, prenda, marca y carpeta; `PATCH /api/garments/<id>` con talles y `folder_id`), `backend/services/stock.py` (usar `loss_for_*`, `removed_sizes`, `move_to_third_party_error`), `backend/services/errors.py`, `backend/tests/test_stock_api.py`, `backend/tests/test_variants_api.py`, `backend/tests/test_garments_api.py`, `backend/tests/test_brands_api.py`, `backend/tests/test_folders_api.py`.

**Tests primero:** variante con 4 unidades y «Sin variante» con 9: el preview informa 4, el `DELETE` sin confirmar responde 409 con ese conteo y no borra, y al confirmar borra la variante, su foto y sus filas (RF-27). Quitar en el mismo `PATCH` dos talles con 3 y 5 unidades informa 8 en un solo aviso y no borra hasta confirmar; con `?confirm=true` las filas desaparecen y los talles también; quitar un talle en 0 no pide confirmación; re-agregar el talle lo muestra en 0 (RF-28). El preview de prenda suma el total de unidades a los conteos de variantes y fotos; el de marca y el de carpeta suman las prendas archivadas y no las de conjuntos (RF-29, RF-30). Mover a una carpeta de marca de terceros una prenda con 2 unidades responde `STOCK_TO_THIRD_PARTY`; con 0 se mueve y conserva; mover dentro de propias conserva (RF-31). Mover una carpeta a otra marca responde `FOLDER_OTHER_BRAND` tanto con stock en su subárbol como con todo el stock en 0: es la regla que ya trae la 001, así que el test de `test_folders_api.py` es de regresión y no pide código ni error nuevo.

**Hecho cuando:**
- [x] `pytest` en verde con los tests de pérdidas y movimiento.
- [x] Borrar una variante con 4 unidades avisa 4 (sin contar «Sin variante»), y la fila «Sin variante» con 9 sigue existiendo después.
- [x] Quitar varios talles con stock muestra **un solo** aviso con la suma; confirmado, borra sus filas; un talle en 0 se quita sin aviso.
- [x] Los avisos de prenda, marca y carpeta suman las unidades (incluidas las de prendas archivadas, sin unidades de conjuntos) y ningún 409 borra nada.
- [x] Mover una prenda con stock a una marca de terceros se rechaza; con 0 se permite y el stock dentro de marcas propias nunca cambia.
- [x] Mover una carpeta a otra marca se rechaza con `FOLDER_OTHER_BRAND` con o sin stock (también con todo en 0): ya lo hace la 001 y se cubre con un test de regresión, sin implementar un caso «carpeta en 0 se mueve».

---

## T4 · Tabla de stock en la ficha y etiquetas a 390 px

**Objetivo:** cargar y corregir cantidades desde la ficha en el celular, ver la tabla solo donde corresponde y ver la misma etiqueta de estado en la ficha y en las listas.

**RF:** RF-1 (sin tabla en terceros), RF-6, RF-7, RF-10, RF-12, RF-13, RF-14, RF-18, RF-20, RF-23, RF-24, RF-25, RNF-1, RNF-2.

**Archivos:** `frontend/js/views/garment.js` (bloque y tabla de stock, total del conjunto, etiqueta y avisos de pérdida), `frontend/js/views/folders.js` y `home.js` (etiqueta en la fila), `frontend/js/views/brands.js` (aviso de pérdida de la marca), `frontend/js/ui.js` (`stockTag` y `stockQuantityLabel`), `frontend/js/api.js` (`updateStock`, preview de variante y `confirm` en `updateGarment`), `frontend/css/styles.css` (tabla, celdas y tonos de estado), `frontend/index.html` (solo si hace falta un contenedor).

**Tests primero:** no aplica pytest (es interfaz, y los datos ya están cubiertos por T1–T3). Antes de tocar el CSS, anotar en la tarea los cinco casos a revisar a 390 px: prenda con variantes y talles, prenda con «Sin variante», prenda sin talles, prenda de terceros y conjunto con total calculado; y los tres estados más «Ficha técnica». Se pasa `node --check` sobre los módulos tocados antes de abrir el navegador.

> Casos anotados para la revisión a 390 px: (1) propia con 2 variantes y 3 talles, (2) propia con «Sin variante», (3) propia sin talles, (4) de terceros con «Ficha técnica» y (5) conjunto con total calculado y conjunto sin estado. Etiquetas: «Sin stock», «Poco stock», «Con stock» y «Ficha técnica».

**Hecho cuando:**
- [x] La ficha de una prenda propia muestra la tabla con filas = variantes + «Sin variante» (si existe) y columnas = talles de menor a mayor; la primera columna queda fija y solo la tabla scrollea de costado (RNF-1).
- [x] Cada celda tiene `−`, el campo numérico y `+`, todos de al menos 44 px; guardar una celda no pide confirmación y el campo vacío se rechaza y vuelve el último valor (RF-12, RF-18).
- [x] Prenda sin talles: aviso de agregar talles y ninguna fila de carga (RF-7). Prenda de terceros y conjunto: sin tabla ni campos editables (RF-1, RF-20).
- [x] La ficha de un conjunto con piezas propias dice cuántos conjuntos completos se pueden armar y no muestra tabla (RF-3, RF-20); sin piezas propias no muestra total ni estado.
- [x] La etiqueta de estado se ve junto al nombre en la ficha y en cada prenda de Inicio y de carpeta, con texto además del color, y es la misma que devuelve el backend (RF-23, RF-24, RF-25).
- [x] Avisos de pérdida con un único texto (`stockQuantityLabel`, «1 unidad de stock» / «N unidades de stock»): eliminar una variante informa solo las unidades de esa variante, sin «Sin variante» (RF-27); eliminar una prenda suma las unidades de stock a variantes y fotos (RF-29); eliminar una marca o carpeta suma las unidades, archivadas incluidas y sin unidades propias de conjuntos, y no dice «vacía» si hay stock (RF-30).
- [x] Quitar talles con stock abre un solo diálogo con la suma de todas las variantes y «Sin variante»; al confirmar reintenta el `PATCH` con `?confirm=true` y al cancelar no cambia nada (RF-28). Si los talles no tienen stock, se quitan sin diálogo.
- [x] Manual a 390 px (`emulate({viewport: "390x844x3,mobile,touch"})`): los cuatro avisos y el diálogo de quitar talles se ven completos, la página no se desplaza de costado en ninguna pantalla con stock, y todos los textos están en español (RNF-1, RNF-2).
- [x] `pytest` en verde y `MEMORY.md` actualizado con el estado y las decisiones de esta spec.

---

## Al cerrar cada tarea

- `pytest` en verde antes de marcar los criterios; con rojo, la tarea no está hecha.
- Actualizar `MEMORY.md`: estado, decisiones nuevas (con su porqué) y errores a evitar; máximo ~50 líneas.
- Si aparece una regla permanente (por ejemplo, cómo se representa una fila sin variante), proponerla para `AGENTS.md` en lugar de dejarla en la memoria.
