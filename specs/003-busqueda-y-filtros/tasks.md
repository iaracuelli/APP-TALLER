# Tareas 003 · Búsqueda y filtros

> Cinco tareas (T0 a T4), en orden: servicio puro → API y rendimiento → controles de la interfaz → resultados y estados vacíos → documentación de diseño y validación. Cada una empieza por sus tests (pytest o, en la interfaz, `node --check` y los casos anotados) y deja `pytest` en verde.
> **Ninguna tarea se da por hecha con `pytest` en rojo.** Al terminar cada una se actualiza `MEMORY.md` (estado, decisiones nuevas y errores a evitar).

---

## T0 · Servicio puro de búsqueda y filtros

**Objetivo:** escribir en `search.py`, sin Flask ni SQLAlchemy, la normalización del texto, la búsqueda por palabras, los seis filtros con OR dentro y AND entre ellos, la carpeta con sus subcarpetas, el resultado único y el orden estable, más las opciones de los filtros. Todo probado con datos en memoria.

**RF:** RF-2, RF-3, RF-5 (normalización, subcadena y todas las palabras), RF-6 (opciones de variante deduplicadas y sin «Sin variante»), RF-7 (OR/AND), RF-8, RF-9, RF-10 (carpeta con subcarpetas y carpetas solapadas), RF-11 (variante exacta), RF-12 (talle por la ficha), RF-13 (estado de la 002), RF-17 (ningún resultado), RF-19 (orden estable por nombre y ruta), RF-21 (un resultado por prenda o conjunto), RF-25, RF-26, RF-27, RF-28 (conjuntos, terceros y archivadas). RNF-4 (el servicio no escribe nada).

**Archivos:** `backend/services/search.py` (nuevo), `backend/tests/test_search.py` (nuevo). `backend/services/tree.py` se reutiliza sin cambios (`subtree_ids`, más el mapa de hijos por `parent_id`); `stock.py` se reutiliza para el estado, sin duplicar el umbral.

**Tests primero** en `test_search.py` (puro, sin base):
- `normalize_text`: «Bebé»→`bebe`, «VESTIDO»→`vestido`, «Niño»→`nino`, «Agüero»→`aguero`, «ÑANDÚ»→`nandu`, «  ROJO  »→`rojo`, `None`→`""` (RF-2).
- `tokens` y `matches_text`: `"   "`→`[]`; «vestido» encuentra «Vestidos» y «vestidos» **no** encuentra «Vestido»; «bebe» encuentra «Bebés»; «rojo vestido» y «vestido rojo» dan lo mismo; una palabra en el nombre y otra en la descripción o en la tela; «sarojo» no se arma con nombre «Blusa» + descripción «Rojo»; buscar «Taller» (marca) o el nombre de una carpeta o variante no trae resultados (RF-2, RF-3).
- `build_items` + `filter_items`: dos marcas suman; «Sin stock» + «Poco stock» suman; marca + talle exige las dos; tipo de marca separa propias de terceros (RF-7, RF-8, RF-9).
- Carpeta de tres niveles con subcarpetas devuelve todo; carpeta y su subcarpeta elegidas a la vez no repiten (RF-10).
- Variante «Rojo» encuentra «rojo» y no «Rojito»; «Bebé» y «Bebe» coinciden por una sola opción (la etiqueta es la grafía alfabética en español, «Bebé»); «Sin variante» no está entre las opciones; una prenda sin variantes no coincide (RF-6, RF-11).
- Talle 90 con stock 0 coincide; una prenda de terceros con talle 90 coincide con talle y no con estado; un conjunto no coincide con talle (RF-12).
- Totales 0, 1, 6 y 7 dan «Sin stock», «Poco stock», «Poco stock» y «Con stock»; un conjunto con piezas de 8 y 3 coincide con «Poco stock»; una pieza archivada cuenta en ese total (RF-13).
- Conjuntos: se encuentran por su descripción; con variante o talle no aparecen; con marca, tipo, carpeta o estado sí; un conjunto sin estado no aparece con stock y sí sin ese filtro, con `stock: null` (RF-25, RF-26).
- Prenda de terceros: no aparece con filtro de stock, sí sin él (RF-27). Prenda archivada: no aparece por texto ni por filtros, aunque sea pieza de un conjunto que sí cuenta (RF-28).
- Orden: «Blusa», «Pollera», «Vestido»; a igual nombre por ruta; dos llamadas dan el mismo orden (RF-19). Sin coincidencias: `results: []` y `total: 0` (RF-17). Una prenda que cumple por varios valores aparece una sola vez (RF-21).

**Hecho cuando:**
- [x] `pytest` en verde con `test_search.py` y los 259 tests anteriores siguen pasando.
- [x] `search.py` no importa Flask, SQLAlchemy ni accede a la base: todos sus tests corren con listas y diccionarios.
- [x] Todos los casos límite de «Búsqueda», «Filtros», «Combinación» y «Resultados» de la spec que sean verificables por código tienen su test, con los textos exactos de la tabla de trazabilidad.
- [x] El estado y las etiquetas salen de `stock.py` (`stock.summary`, `stock.set_total`, `STATE_LABELS`); no hay umbrales ni textos de estado nuevos en `search.py`.
- [x] Los descendientes de una carpeta se calculan con `tree.subtree_ids` sobre el mapa `parent_id → hijos`, sin recursión escrita de nuevo.

---

## T1 · Endpoint global `GET /api/search` y rendimiento

**Objetivo:** servir en una sola petición la lista filtrada de todas las marcas y carpetas, con el total exacto, la miniatura, la ruta, el estado y las opciones de los filtros, con un número fijo de consultas en cada pedido —snapshot nuevo, sin caché entre pedidos— y sin tocar las rutas existentes.

**RF:** RF-1 (datos para Inicio), RF-2 a RF-28 tal como los sirve el servicio, RF-8, RF-10, RF-13, RF-19, RF-20 (`total` exacto), RF-21 (miniatura/placeholder, ruta y etiquetas), RF-24 (solo Inicio; marca, carpeta y Archivadas no cambian), RF-28; RNF-2 (mensajes en español), RNF-3 (500 prendas en 3 s), RNF-4 (solo lectura).

**Archivos:** `backend/app.py` (ruta `GET /api/search`, armado del snapshot y los helpers en bloque ya existentes), `backend/services/errors.py` (`SEARCH_INVALID_FILTER`, `SEARCH_INVALID_BRAND_TYPE`, `SEARCH_INVALID_STATE`), `backend/tests/test_search_api.py` (nuevo), `backend/tests/test_performance.py` (cota y presupuesto).

**Tests primero:** en `test_search_api.py`: una búsqueda seguida de crear una prenda con `POST /api/garments` y una segunda búsqueda que ya la encuentra, sin reiniciar la app ni invalidar nada (el snapshot se arma en cada pedido; RF-18), y lo mismo al revés: borrar o archivar una prenda la saca de la búsqueda siguiente (RF-28); sin texto ni filtros devuelve todas las prendas y conjuntos no archivados con `total` exacto y el orden por nombre (RF-18, RF-19); `?brand=1&brand=2` suma y `?brand=1&size=90` exige las dos (RF-7); `?folder=` con subcarpetas de tres niveles y dos carpetas solapadas devuelve cada prenda una vez (RF-10); `?variant=bebe` trae la prenda con «Bebé» y con «Bebe» y no «Rojito» (RF-11); `?state=` con un conjunto sin estado y con una prenda de terceros no los trae (RF-26, RF-27); una prenda archivada no aparece (RF-28); cada resultado trae `garment`, `path`, `photo` (o `null`) y `stock` (o `null`) (RF-21); `filters` trae las marcas, tipos, carpetas con ruta, variantes sin «Sin variante», talles y los tres estados (RF-6); `?q=   ` es como sin texto (RF-5); `?q=` con palabras en campos distintos coincide (RF-3); un id inexistente da lista vacía, `total: 0` y **no** un error (RF-17); `?size=abc`, `?brand_type=otra` y `?state=casi` responden 400 con su mensaje en español (RNF-2); `GET /api/folders/<id>`, `GET /api/brands/<id>/folders` y `GET /api/archived` conservan su forma (RF-24). En `test_performance.py`: con 500 prendas no archivadas en varias marcas y carpetas, la búsqueda sin filtros usa el mismo número de consultas que una con texto y filtros, `big_queries == small_queries`, `<= 12`, y responde en menos de 2 s en local (RNF-3).

**Hecho cuando:**
- [x] `pytest` en verde con `test_search_api.py`, `test_performance.py` actualizado y el resto de la suite.
- [x] Una sola petición devuelve `results`, `total` (`== len(results)`) y `filters`; no se pagina y el contador es exacto (RF-20).
- [x] El endpoint hace un número fijo de consultas (8 en total) en cada pedido y ninguna por prenda: `big_queries == small_queries` con 25 y con 500 prendas, y `<= 12` (RNF-3).
- [x] El snapshot se arma en cada `GET /api/search`, sin caché global ni TTL: una prenda creada desde otro celular después de una búsqueda ya aparece en la búsqueda siguiente sin reiniciar la app (RF-18), y una borrada o archivada deja de aparecer (RF-28).
- [x] Los parámetros repetidos (`brand`, `folder`, `variant`, `size`, `state`) se leen con `getlist` y un valor con coma no se parte.
- [x] Un id inexistente de marca o carpeta deja la lista vacía sin descartar el filtro; un parámetro inválido responde 400 con mensaje en español (RF-17, RNF-2).
- [x] `GET /api/search` no escribe en la base y las rutas existentes responden igual que antes (RNF-4, RF-24).

---

## T2 · Interfaz: buscador, hoja de filtros, chips y «Limpiar todo»

**Objetivo:** poder escribir y filtrar desde Inicio con el pulgar: buscador visible al abrir, botón de filtros con la cantidad de activos, hoja que sube con los seis filtros de selección múltiple, carpeta con subcarpetas, resumen de chips y limpiar todo de una vez.

**RF:** RF-1, RF-4 (actualizar sin recargar ni perder lo escrito), RF-5, RF-6, RF-7, RF-10 (carpeta con subcarpetas en la lista de opciones), RF-14 (actualizar al elegir o quitar), RF-15, RF-16, RF-24 (solo Inicio), RNF-1, RNF-2.

**Archivos:** `frontend/js/api.js` (`searchGarments()`), `frontend/js/data.js` (`loadHome` usa la búsqueda, se quita la caché de Inicio), `frontend/js/views/home.js` (buscador, botón de filtros, chips, «Limpiar todo», pedido con retardo y token), `frontend/js/filters.js` (nuevo: hoja de filtros y resumen de chips), `frontend/index.html` (contenedor de la hoja), `frontend/css/styles.css` (buscador, hoja, chips).

**Tests primero:** no aplica pytest (es interfaz; los datos ya están cubiertos por T0 y T1). Antes de tocar el CSS se anotan los casos a revisar a 390 px y se pasa `node --check` sobre cada módulo tocado.

> Casos anotados para la revisión a 390 px: (1) Inicio recién abierto con el buscador a la vista; (2) texto escrito con una palabra y una tilde; (3) hoja de filtros con las seis secciones y varias casillas marcadas; (4) carpeta y su subcarpeta marcadas a la vez; (5) chips de resumen con texto, dos marcas, un talle y un estado; (6) «Limpiar todo» visible con filtros y oculto sin ellos.

**Hecho cuando:**
- [x] `pytest` sigue en verde (no se toca el backend) y `node --check` pasa en `home.js`, `filters.js`, `api.js` y `data.js`.
- [x] Al abrir Inicio se ve el buscador sin desplazarse y escribir reduce la lista sin recargar la pantalla ni perder lo escrito (RF-1, RF-4).
- [x] El botón de filtros muestra la cantidad de filtros activos en su texto y abre una hoja que sube con Marca, Tipo de marca, Carpeta, Variante, Talle y Estado, todas de selección múltiple y con casillas de 44 px (RF-6, RNF-1).
- [x] La lista de carpetas muestra la ruta (`Taller > Vestidos`) y avisa «Incluye sus subcarpetas»; se pueden marcar una carpeta y su subcarpeta sin repetir resultados (RF-6, RF-10).
- [x] «Aplicar» cierra la hoja y actualiza la lista y el contador; elegir y quitar un valor no borra los demás filtros ni el texto (RF-14).
- [x] «Limpiar todo» aparece con texto o algún filtro, y al tocarlo borra el campo, los seis filtros y vuelve la lista completa (RF-15, RF-16).
- [x] Los chips de resumen listan cada valor activo con su texto en español; se quitan desde la hoja o con «Limpiar todo» (RF-15, RNF-2).
- [x] `loadHome` hace una sola petición a `/api/search` en lugar de pedir ficha por prenda y carpeta por carpeta.
- [x] Ninguna otra pantalla cambia y Archivadas sigue sin buscador (RF-24).

> **RF-14 y «Aplicar»:** por decisión del usuario se mantiene el botón «Aplicar»: la lista y el contador se actualizan al tocarlo, no al marcar cada casilla, y elegir o quitar un valor no pierde los demás filtros ni el texto. La spec se alinea con esta decisión en la próxima revisión; el código de `filters.js` y `home.js` no cambia.

---

## T3 · Resultados: fila, etiquetas, contador y estados vacíos

**Objetivo:** que cada resultado se reconozca sin abrir la ficha y que se distinga «no encontré nada» de «todavía no hay nada cargado».

**RF:** RF-17, RF-18, RF-19, RF-20, RF-21, RF-22, RF-23, RNF-5.

**Archivos:** `frontend/js/views/home.js` (lista de resultados, contador y estados vacíos; sección distinta de la de T2), `frontend/css/styles.css` (fila de resultado y estado vacío). Se reutilizan `ui.thumbnail`, `ui.stockTag`, `ui.tag` y `ui.emptyState`; no se escriben colores ni textos de estado nuevos.

**Tests primero:** no aplica pytest (los datos ya están cubiertos por T0 y T1). Se anotan los casos a revisar y se pasa `node --check` en `home.js`.

> Casos anotados: (1) prenda con foto y «Poco stock»; (2) prenda sin fotos con placeholder; (3) conjunto con «Conjunto» y sin etiqueta de estado; (4) prenda de terceros con «Ficha técnica» y sin «Terceros»; (5) un solo resultado (contador en singular); (6) palabra inexistente → «Ningún resultado» con el texto intacto; (7) base sin marcas; (8) base con marcas pero sin prendas.

**Hecho cuando:**
- [x] Cada resultado muestra miniatura o placeholder, nombre, ruta con « > » y `stockTag` cuando hay estado; un conjunto agrega «Conjunto»; no aparecen «Propia» ni «Terceros» (RF-21, RF-22).
- [x] Las etiquetas son las mismas de la ficha y las listas, con el mismo texto y color, siempre con texto además del color (RNF-5).
- [x] Tocar un resultado abre su ficha, tanto de prenda como de conjunto (RF-23).
- [x] El contador dice la cantidad de resultados en singular o plural y coincide con `total` (RF-20).
- [x] Los resultados respetan el orden que llega del backend (alfabético por nombre, desempate por ruta) y el frontend no reordena (RF-19).
- [x] Con texto o filtros y cero resultados se ve «Ningún resultado», el contador en 0 y «Limpiar todo», sin borrar el texto ni los filtros (RF-17).
- [x] Sin texto ni filtros y sin prendas se ve «Todavía no hay marcas» + «Crear la primera marca», o «Todavía no hay prendas» + «Ir a Marcas» si hay marcas (RF-18); una marca sin carpetas no se confunde con base vacía.
- [x] `pytest` sigue en verde.

---

## T4 · `docs/design.md`, accesibilidad y validación a 390 px

**Objetivo:** dejar la guía visual alineada con lo construido y comprobar en el celular que la pantalla se usa cómoda, sin scroll de costado y con todos los textos en español.

**RF:** RNF-1, RNF-2, RNF-3, RNF-4, RNF-5; documenta RF-6, RF-15, RF-16, RF-21 y RF-22.

**Archivos:** `docs/design.md`, `frontend/css/styles.css` y `frontend/js/views/home.js` (solo correcciones que surjan de la revisión), `MEMORY.md`.

**Tests primero:** no aplica pytest (documentación y validación). Se anotan los ocho casos de T3 y los seis de T2 como guion de la revisión manual, y se mide RNF-3 con el corpus de 500 prendas.

**Hecho cuando:**
- [x] `docs/design.md` ya no dice «chips de filtro de stock (Todas, Con stock, Poco, Sin stock)»: en Inicio figuran el buscador global, el botón de filtros con su hoja, los chips de resumen de filtros activos y «Limpiar todo» en lugar de «Todas», con la aclaración de que «Todas» y «Limpiar todo» harían lo mismo.
- [x] `docs/design.md` documenta los seis filtros nuevos —marca, tipo de marca, carpeta con sus subcarpetas, variante, talle y estado de multiselección— y el buscador global de Inicio con la regla de que no busca marca, carpeta ni variante.
- [x] `docs/design.md` documenta las etiquetas de los resultados: estado («Sin stock», «Poco stock», «Con stock», «Ficha técnica») y «Conjunto», y dice expresamente que **no** se muestra el tipo de marca.
- [x] A 390 px (`emulate({viewport: "390x844x3,mobile,touch"})`) la página no se desplaza de costado en ninguno de los estados del guion, y el buscador, el botón de filtros, las casillas y cada resultado miden al menos 44 px (RNF-1).
- [x] Todos los textos de Inicio, la hoja de filtros, los chips y los estados vacíos están en español (RNF-2).
- [x] Los ocho casos de T3 y los seis de T2 se ven completos en la vista móvil, con foco visible de 2 px y sin etiquetas de estado solo por color (RNF-5).
- [ ] RNF-3 medido con 500 prendas no archivadas con fotos: Inicio sin texto ni filtros muestra la lista, el contador y las miniaturas visibles en 3 segundos o menos (o queda anotado el fallback de paginación como pendiente de decisión).
- [x] Buscar y filtrar no modifica fichas, fotos, variantes, talles, conjuntos ni stock (RNF-4), comprobado después de recorrer el guion.
- [x] `pytest` en verde y `MEMORY.md` actualizado con el estado y las decisiones de esta spec.

> **RNF-3 local (T4):** con 500 prendas no archivadas con fotos, en Chrome con vista móvil de 390 px, desde la navegación hasta la lista de 500, el contador «500 prendas» y las 7 miniaturas visibles cargadas: **331 ms** (API `/api/search`: 60 ms). En local no hace falta el fallback de paginación; la medición en el **Android real con Wi-Fi** del taller sigue pendiente y por eso este criterio queda sin marcar.

---

## Al cerrar cada tarea

- `pytest` en verde antes de marcar los criterios; con rojo, la tarea no está hecha.
- Actualizar `MEMORY.md`: estado, decisiones nuevas (con su porqué) y errores a evitar; máximo ~50 líneas.
- Si aparece una regla permanente (por ejemplo, cómo se normaliza el texto de búsqueda), proponerla para `AGENTS.md` en lugar de dejarla en la memoria.
