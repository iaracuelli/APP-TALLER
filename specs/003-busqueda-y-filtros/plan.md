# Plan 003 · Búsqueda y filtros

> Estado: aprobado. Tecnología y decisiones de implementación de la spec 003 (aprobada en `spec.md`).
> Sigue la arquitectura de las specs 001 y 002: Flask + SQLite + frontend sin frameworks ni build; la lógica vive en `backend/services/` como funciones puras y las rutas solo orquestan.
>
> **Cambios de campo (09/12/2026):** aprobados con `spec.md` y `docs/design.md`. Este plan agrega **T15 (vista de lista o miniaturas)** y **T16 (nuevo Inicio)**, más el impacto de **T13/T14** (variantes de terceros y talle «Único») en la búsqueda. T13/T14 se detallan en el plan y las tareas de la 001 para no duplicar el mismo componente.
>
> **Cambio de conjuntos (10/12/2026):** aprobado; la 003 **no agrega tareas ni cambia el snapshot**. RF-25, RF-26 y RF-30 (etiqueta «Conjunto», conjunto vacío o sin piezas propias visible y sin etiqueta de estado, y ausencia con un filtro de estado) se re-verifican en **T20** de la 001 (datos y `stock: null`) y en la regresión de **T22**. El selector de piezas de un conjunto usa el mismo snapshot filtrado por tipo de marca; ese ajuste es de interfaz y se hace en **T21**, sin endpoint nuevo.

## Arquitectura

Se agrega **un endpoint global** y **un servicio puro**. No hay tablas nuevas, ni columnas nuevas, ni migración: la búsqueda solo lee lo que ya está guardado (RNF-4).

```text
navegador → GET /api/search (app.py) → snapshot de lectura por pedido (8 consultas fijas)
          → search.py (puro: normaliza, filtra, ordena, arma opciones) → JSON
```

```text
backend/
  services/search.py          # NUEVO: normalización, palabras, filtros, orden y opciones
  services/tree.py            # SIN CAMBIOS: se reutilizan subtree_ids() y children_map (skill folder-tree)
  services/errors.py          # errores de los parámetros de búsqueda, en español
  app.py                      # NUEVA ruta GET /api/search; el resto de las rutas no cambia
  tests/test_search.py        # NUEVO: servicio puro, sin base
  tests/test_search_api.py    # NUEVO: contrato del endpoint
  tests/test_performance.py   # cota de consultas y presupuesto local de la búsqueda
frontend/
  js/views/home.js            # buscador, filtros, chips, contador y lista de resultados
  js/views/sets.js            # se adaptó a loadHome({results}): el selector de piezas del conjunto sale de la búsqueda
  js/filters.js               # NUEVO: hoja de filtros y resumen de chips (sin tocar la API)
  js/data.js                  # loadHome() deja de pedir ficha por ficha; usa searchGarments()
  js/api.js                   # searchGarments()
  js/ui.js                    # reutiliza tag(), stockTag() y thumbnail(); no se duplica el tono
  css/styles.css              # buscador, hoja, chips, contador y fila de resultado
docs/design.md                # chip «Todas» → «Limpiar todo»; buscador y filtros nuevos
```

**Qué no cambia:** `GET /api/brands`, `GET /api/brands/<id>/folders`, `GET /api/folders/<id>`, `GET /api/archived` y las pantallas de marca, carpeta y Archivadas quedan igual (RF-24). El filtro y la búsqueda no escriben nada (RNF-4).

## Carga de datos para filtrar: snapshot en memoria, no SQL filtrado

**Decisión: en cada pedido se arma un snapshot de lectura nuevo, con un número fijo de consultas planas, y se filtra en Python. El snapshot es por pedido y no se guarda entre pedidos.**

En cada `GET /api/search` se consultan las filas una vez (`Brand`, `Folder`, prendas no archivadas, `Variant`, `Size`, primera foto) y se calcula el estado con `_stock_summaries`, que internamente usa las dos agregadas que ya existen (`_stock_totals` y `_set_totals`). Con ese snapshot se arma una lista de **ítems** (una prenda o conjunto por ítem) y `search.filter_items()` decide.

**No hay caché del snapshot: no se guarda en el proceso, no hay TTL ni invalidación que mantener.** Cada búsqueda vuelve a leer la base con las ocho consultas, aunque el texto y los filtros sean los mismos que en el pedido anterior. Es la única forma sencilla de que una prenda guardada desde el otro celular —o una edición, un archivado, un cambio de stock o de fotos— aparezca en la búsqueda siguiente sin reiniciar la app ni esperar a que expire nada (RF-18). El costo está acotado: con 500 prendas las ocho consultas y el recorrido en memoria tardan milisegundos y caben de sobra en RNF-3. La alternativa —cachear el snapshot— obligaría a invalidarlo en cada alta, edición, archivo, borrado, cambio de stock y cambio de fotos de todas las rutas de escritura, y cualquier olvido se vería como una prenda que «desapareció» de la lista.

Por qué no se filtra en SQL:

- **La normalización no existe en SQLite.** Para comparar sin tildes, ñ ni diéresis hay que normalizar en Python con `unicodedata` (RF-2). En SQL habría que encadenar `REPLACE()` por cada letra acentuada o guardar una columna normalizada, que sería un cambio de modelo y de datos guardados (⚠ de `AGENTS.md`), y además no cubriría la ñ ni la diéresis de forma general.
- **Las reglas no son una consulta.** OR dentro de un filtro y AND entre filtros, variante por forma normalizada exacta, talle por la ficha y no por el stock, carpeta con todos sus descendientes, conjuntos incluidos salvo variante/talle, terceros fuera del stock y conjunto sin estado fuera del filtro de stock: son reglas encadenadas. En SQL quedaría un `WHERE` ilegible y duplicaría la cuenta de estado que ya vive en `stock.py`.
- **Volumen acotado.** 500 prendas no archivadas significan, con holgura, ~500 ítems, ~1 000 variantes, ~3 000 talles, ~3 000 filas de stock y 500 fotos: unos pocos MB en memoria y un recorrido O(n) de milisegundos. No hay paginación que obligue a filtrar antes en la base.
- **Una sola fuente de verdad.** El estado, la etiqueta y el total salen de `stock.py` (spec 002) tanto para el filtro como para la lista; el filtro no puede decir algo distinto de la etiqueta.

### Consultas del snapshot en cada pedido (fijas, sin N+1)

| # | Consulta | Para |
| --- | --- | --- |
| 1 | `Brand.query.all()` | nombre y tipo (`propia`/`terceros`) de cada marca (RF-8, RF-9) |
| 2 | `Folder.query.all()` | árbol completo: `parent_id`, `brand_id` y ruta (RF-8, RF-10) |
| 3 | `Garment.query.filter_by(archived=False).all()` | prendas y conjuntos no archivados (RF-28) |
| 4 | `_stock_totals(ids)` | unidades de cada prenda (RF-13) |
| 5 | `_set_totals(ids_conjunto)` | mínimo de las piezas propias de cada conjunto, archivadas incluidas (RF-13) |
| 6 | `Variant.query.filter(garment_id.in_(ids))` | variantes para el filtro y para la deduplicación (RF-6, RF-11) |
| 7 | `Size.query.filter(garment_id.in_(ids))` | talles de la ficha (RF-12) |
| 8 | `_first_garment_photo_map(ids)` | miniatura de cada resultado (RF-21) |

Ocho consultas, independientes de la cantidad de prendas y ejecutadas en cada pedido. `app.py` ya tiene las ocho piezas: la ruta solo las encadena y pasa diccionarios planos al servicio. `latest` sale de los ítems ya armados: **no agrega una novena consulta**. `test_performance.py` amplía la cota (de `<= 11` a `<= 12`) y exige `big_queries == small_queries` con el corpus de Inicio.

**Los descendientes de una carpeta** se calculan con `tree.subtree_ids(folder_id, children_map)`, la función pura que ya existe (skill folder-tree), sobre la lista de carpetas del snapshot. No se usa SQL recursivo ni una consulta por carpeta; `children_map` se arma una vez por pedido con `parent_id`.

## Servicio puro `backend/services/search.py`

Sin Flask ni SQLAlchemy: recibe listas y diccionarios, devuelve ítems y opciones. Tests en `backend/tests/test_search.py` (primero en rojo).

| Función | Qué hace | RF | Tests |
| --- | --- | --- | --- |
| `normalize_text(value)` | minúsculas, sin diacríticos (`unicodedata.normalize("NFKD")` + descarte de marcas combinantes), espacios colapsados; `None` → `""` | RF-2, RF-11 | «Bebé»→`bebe`, «Agüero»→`aguero`, «Niño»→`nino`, «ÑANDÚ»→`nandu`, «  ROJO  »→`rojo`, `None`→`""` |
| `tokens(text)` | recorta, normaliza y parte por espacios; solo espacios → lista vacía | RF-3, RF-5 | `"   "`→`[]`; `" rojo   vestido "`→`["rojo","vestido"]` |
| `matches_text(fields, words)` | cada palabra debe ser subcadena de **al menos un** campo; todas las palabras, en cualquier orden | RF-2, RF-3 | «bebe» encuentra «Bebés»; «vestidos» no encuentra «Vestido»; «rojo» en nombre + «vestido» en descripción; «sarojo» no coincide con nombre «Blusa» + descripción «Rojo» (no se arma entre campos) |
| `item_fields(garment)` | campos buscables: nombre + descripción + tela (la tela de un conjunto es vacía) | RF-2, RF-25 | un conjunto se encuentra por su descripción; escribir el nombre de una marca, carpeta o variante no trae resultados |
| `build_items(...)` | arma un ítem por prenda/conjunto con `{id, name, kind, folder_id, brand_id, brand_type, path, fields, variants, sizes, state, stock, photo}` | RF-8, RF-13, RF-21 | una fila de `prenda` → un ítem; el ítem trae la ruta con «>» y el estado ya calculado |
| `item_matches(item, filters)` | AND entre filtros, OR dentro de cada filtro | RF-7 | dos marcas suman; dos estados suman; marca + talle exige los dos |
| `filter_items(items, filters)` | aplica texto + filtros; excluye conjuntos con variante/talle, terceros y conjuntos sin estado con filtro de stock | RF-25, RF-26, RF-27, RF-28 | conjuntos con variante o talle no aparecen; prenda de terceros no aparece con stock; conjunto sin estado no aparece con stock |
| `sort_items(items)` | orden estable: nombre normalizado, nombre, ruta normalizada, `id` | RF-19 | «Blusa», «Pollera», «Vestido» en ese orden; igual nombre → por ruta; dos llamadas dan el mismo orden |
| `build_options(items, brands, folders)` | opciones de los seis filtros: marcas, tipos, carpetas con ruta, variantes deduplicadas, talles y estados | RF-6 | «Bebé» y «Bebe» dan una sola opción; «Sin variante» no aparece; una marca sin carpetas sigue en la lista; talle 90 de la ficha sin stock aparece |
| `search(...)` | compone snapshot → ítems → filtros → orden → `{results, total, filters}` | RF-17, RF-20 | ningún resultado → `results: []`, `total: 0` |

Reglas que quedan escritas en el servicio (y en sus tests):

- **Un resultado por fila de `prenda`.** Al armar un ítem por prenda, dos variantes «Bebé»/«Bebe», dos valores del mismo filtro o dos carpetas solapadas no pueden duplicar: no se itera por variante ni por carpeta (RF-21).
- **Variante exacta sobre la forma normalizada.** La opción se identifica por su clave normalizada (`bebe`) y se muestra con **una sola grafía**, elegida por **orden alfabético español** —el mismo criterio que `localeCompare("es")` en el cliente— y nunca por el `id` de la variante, para que la opción no cambie de texto según el orden en que se cargaron las prendas. La clave viaja en la URL y el backend la vuelve a normalizar (idempotente). «Sin variante» no es una fila de `variante`, así que no puede ofrecerse (RF-6, RF-11).
- **Talle por la ficha.** Sale de `Size`, no de `Stock`; los conjuntos no tienen talles (RF-12).
- **Estado con el corte de la 002.** `item["stock"]["state"]` viene de `stock.summary` o del mínimo de piezas; el filtro de estado compara contra ese valor. `ficha_tecnica` y `None` no coinciden con «Sin/Poco/Con stock» (RF-13, RF-26, RF-27).
- **Archivadas afuera por consulta.** La consulta 3 ya excluye archivadas; las piezas archivadas solo entran por el cálculo de conjuntos (RF-28).
- **Carpeta con subcarpetas.** `folder_ids` del filtro se expande a `{id} ∪ subtree_ids(...)` y se compara con el `folder_id` del ítem; carpetas solapadas dan el mismo conjunto de ids (RF-10).

### Impacto de T13 y T14 en la búsqueda (mismo snapshot, sin consultas nuevas)

- **Variantes de terceros (T13):** `build_items` solo guarda `variants`/`variant_names` cuando el ítem es `kind == "prenda"` **y** `brand_type == "propia"`; una prenda de terceros nunca coincide con `?variant=` y `_variant_options` no la ofrece. El ítem sigue llevando `brand_type` y `kind`, así que no hay consulta nueva. La ficha ya devuelve `variants: []` para terceros.
- **Talle único (T14):** el ítem lleva `size_mode` (`numeric`/`unique`). El parámetro `size` acepta enteros positivos o el literal `unico`:
  - `unico` coincide solo con `size_mode == "unique"`; un número coincide solo con `numeric` y ese talle en la ficha; los conjuntos no coinciden con ninguno.
  - `unico` se suma por OR con los números (`?size=unico&size=90` trae ambas).
  - Las opciones de talle pasan de una lista de números a `[{value, label}]` (`{"value": 90, "label": "90"}`, `{"value": "unico", "label": "Único"}`) para no mezclar tipos; «Único» aparece solo si hay al menos una prenda no archivada de talle único. El test `test_filters_include_all_six_groups` se actualiza a la forma nueva.
  - Una prenda de terceros de talle único sí coincide con «Único» (003, caso límite).
- **Conjuntos:** no tienen `size_mode`; siguen fuera de los filtros de talle y variante. No se toca `stock.py` ni el umbral de estado.
- **Orden:** el ítem conserva `id`; T16 lo usa para las últimas 4. El orden de los resultados no cambia (nombre, ruta, `id` ascendente).

## Contrato de la API

```text
GET /api/search?q=<texto>&brand=<id>&brand=<id>&brand_type=propia&folder=<id>&folder=<id>
               &variant=<clave normalizada>&size=<número|unico>&state=<estado>&state=<estado>
```

- Los filtros de selección múltiple se mandan **repitiendo el parámetro** (`brand=3&brand=5`), que es lo que `URLSearchParams.append()` produce y lo que Flask lee con `request.args.getlist()`. Nada de listas separadas por comas: un valor con coma es un nombre válido.
- `size` acepta un entero positivo o el literal `unico`; cualquier otra cosa responde 400 (`SEARCH_INVALID_FILTER`).
- `q` se recorta y se normaliza; vacío o solo espacios es «sin texto» (RF-5).
- Se aceptan parámetros repetidos y en cualquier orden; el texto y los filtros se combinan con AND.
- `state` solo acepta `sin_stock`, `poco_stock` y `con_stock`; `brand_type`, solo `propia` y `terceros`.

Respuesta 200:

```json
{
  "results": [
    {
      "garment": { "id": 7, "name": "Vestido", "kind": "prenda", "folder_id": 12 },
      "path": ["Taller", "Vestidos", "Verano"],
      "photo": { "url": "/uploads/abc.jpg", "alt": "Foto de Vestido" },
      "stock": { "total": 4, "state": "poco_stock", "label": "Poco stock" }
    }
  ],
  "total": 1,
  "latest": [
    {
      "garment": { "id": 12, "name": "Conjunto verano", "kind": "conjunto", "folder_id": 4 },
      "path": ["Taller", "Conjuntos"],
      "photo": { "url": "/uploads/def.jpg", "alt": "Foto de Conjunto verano" },
      "stock": { "total": 3, "state": "poco_stock", "label": "Poco stock" }
    }
  ],
  "filters": {
    "brands": [{ "id": 1, "name": "Taller", "type": "propia" }],
    "brand_types": [
      { "value": "propia", "label": "Propias" },
      { "value": "terceros", "label": "De terceros" }
    ],
    "folders": [{ "id": 12, "label": "Taller > Vestidos", "brand_id": 1 }],
    "variants": [{ "key": "bebe", "label": "Bebé" }],
    "sizes": [
      { "value": 90, "label": "90" },
      { "value": "unico", "label": "Único" }
    ],
    "states": [
      { "value": "sin_stock", "label": "Sin stock" },
      { "value": "poco_stock", "label": "Poco stock" },
      { "value": "con_stock", "label": "Con stock" }
    ]
  }
}
```

Decisiones del contrato:

- **`latest` viene siempre, junto con `results`, `total` y `filters`.** Son hasta 4 resultados no archivados, con la misma forma que un resultado, ordenados por `id` descendente (alta: el más nuevo primero). Se calculan de los mismos ítems del snapshot (`search.home_latest(items, limit=4)`), así que **no agregan consultas** ni un endpoint nuevo. La pantalla solo los dibuja en Inicio sin texto ni filtros; con texto o filtros se usa `results`.
- **`latest` no depende de los filtros:** una búsqueda filtrada sigue trayendo las 4 últimas globales, porque el cliente puede volver al estado vacío sin otro pedido. El orden de alta no cambia al editar, mover, archivar o desarchivar: es el `id` de creación.
- **`filters.sizes` es una lista de opciones** (`{value, label}`), no de números, para incluir «Único» sin mezclar tipos. `value` es un entero positivo o el literal `"unico"`; el cliente lo repite en `size=`.
- **`total` sigue siendo exacto y `results` sigue trayendo todas las coincidencias**, aunque Inicio sin texto ni filtros no dibuje la lista completa: el contrato de T1 no cambia y la pantalla decide qué renderizar. El costo de 500 ítems en la respuesta ya está medido en RNF-3; lo que se evita es el DOM de 500 filas en el estado vacío.

- **`total` es exacto y es `len(results)`.** No se pagina: Inicio ya mostraba la lista completa y RF-18 pide «la lista normal con todas las prendas». Lo que se elimina es el N+1 del cliente actual (`loadHome` pide la ficha de cada prenda y el contenido de cada carpeta: con 500 prendas son ~550 pedidos); ahora es **una** petición. Si la medición real de RNF-3 no llegara, la medida siguiente es paginar de a 24 con `total` exacto y carga al desplazar, y eso se decide con la medición, no antes (ver riesgos). Decisión **provisional**: la medición local con 500 prendas (331–396 ms hasta lista, contador y miniaturas; API 60 ms) sostiene no paginar, pero queda en pie hasta medir RNF-3 en el Android real del taller con Wi-Fi.
- **`filters` viene siempre, en la misma respuesta.** Evita que la hoja de filtros pida marcas (`/api/brands`), carpetas (una por marca) y variantes (que no tienen endpoint): las opciones se calculan del mismo snapshot, son pocas filas (~5 marcas, ~30 carpetas, ~20 variantes, ~10 talles) y no dependen de los filtros elegidos (RF-6 pide las variantes de todas las prendas no archivadas).
- **`stock` puede ser `null`** en un conjunto sin estado calculado; la UI no dibuja etiqueta (RF-26). Una prenda de terceros trae `state: "ficha_tecnica"`, `total: 0` y la etiqueta «Ficha técnica» (RF-27, RNF-5).
- **No se agregan etiquetas de tipo de marca.** La fila se arma con `stock.label` (o nada) y «Conjunto» cuando `kind == "conjunto"` (RF-21, RF-22).
- **`path` es una lista** de la marca a la carpeta, igual que hoy en `data.js`; la UI la une con « > » (RF-21).

Errores (mismo formato `{"error": {"code", "message"}}`, mensaje en español, RNF-2):

| Situación | Código | HTTP |
| --- | --- | --- |
| `brand`, `folder` o `size` no son enteros | `SEARCH_INVALID_FILTER` | 400 |
| `brand_type` fuera de `propia`/`terceros` | `SEARCH_INVALID_BRAND_TYPE` | 400 |
| `state` fuera de los tres estados | `SEARCH_INVALID_STATE` | 400 |

Un `brand` o `folder` con id inexistente **no es error**: no coincide con ningún ítem y la lista queda vacía con su mensaje, sin descartar el filtro (RF-17).

## Frontend

Sigue `docs/design.md` (390 px, paleta, etiquetas ya definidas, áreas táctiles de 44 px, textos en español). Un solo cambio de referencia visual: el chip «Todas» desaparece y en su lugar va «Limpiar todo» (RF-15, RF-16).

- **Buscador (RF-1):** campo de texto al principio de Inicio, visible al abrir la pantalla, con `label` real y botón de limpiar del texto. Envía la consulta con un retardo corto (~250 ms) mientras se escribe y **conserva lo escrito** (RF-4). Cada respuesta lleva un token: si llega vieja, se descarta (mismo patrón que `isRouteActive`).
- **Botón de filtros (RF-6, RF-14):** junto al buscador, con la cantidad de filtros activos en el texto del botón (no solo un punto de color). Abre una **hoja que sube** con las secciones Marca, Tipo de marca, Carpeta, Variante, Talle y Estado; cada sección es una lista de casillas de 44 px, con scroll dentro de la hoja. La hoja edita un **borrador** copiado de los filtros aplicados: marcar o desmarcar casillas no toca la lista, el contador ni los chips y **no hace ningún pedido a la API**. Solo «Aplicar» confirma: cierra la hoja y actualiza lista, contador y chips con un único pedido, sin recargar la página. «Quitar todo» **limpia el borrador y no aplica** —igual que Cancelar—, así que la lista sigue como estaba hasta tocar «Aplicar»; al cerrar la hoja sin aplicar, el borrador se descarta y no se reutiliza en la próxima apertura.
- **Carpeta con subcarpetas (RF-10):** la lista de carpetas muestra la ruta (`Taller > Vestidos`) y una aclaración «Incluye sus subcarpetas»; se puede elegir una carpeta y una subcarpeta a la vez sin que la prenda se repita.
- **Chips de resumen (RF-15):** debajo del buscador, un chip por valor activo (texto, cada marca, cada carpeta, cada variante, cada talle, cada estado), con el texto en español; son resumen, no edición: se quitan desde la hoja de filtros (al tocar «Aplicar») o con «Limpiar todo».
- **«Limpiar todo» (RF-16):** visible solo con texto o algún filtro (RF-15); vacía el campo, borra los seis filtros y pide la lista completa.
- **Contador y resultados (RF-20, RF-21):** «N prendas» / «1 prenda» (con la misma forma que hoy), y cada fila con miniatura o placeholder (`ui.thumbnail`), nombre, ruta con «>», `stockTag(stock)` y la etiqueta «Conjunto» cuando corresponde. La fila entera es un enlace a `#/prendas/<id>` (RF-23). No se muestran «Propia» ni «Terceros» (RF-22).
- **Estados vacíos (RF-17, RF-18):** con texto o filtros y `total == 0` se ve «Ningún resultado», el contador en 0 y «Limpiar todo», **sin** borrar el texto ni los filtros. Sin texto ni filtros, el cliente dibuja las marcas y `latest`; si `filters.brands` está vacío, «Todavía no hay marcas» + «Crear la primera marca»; si hay marcas pero `latest` está vacío, «Todavía no hay prendas» + «Ir a Marcas» (también cuando todas están archivadas). La lista completa mezclada no se dibuja en este estado (RF-18).
- **Por qué `filters.brands` decide el vacío:** una marca sin carpetas no aporta resultados pero sigue en el filtro de marca; es la única lista que distingue «no hay marcas» de «no hay prendas» sin otra petición. `latest` vacío cubre a la vez «no hay prendas» y «todas archivadas», que muestran el mismo texto.
- **`data.js`:** `loadHome` deja de recorrer carpetas y fichas; pasa a `searchGarments({})`. Se elimina la caché de Inicio (una búsqueda cambia con cada interacción y quedaría vieja después de editar una ficha); `invalidateAll()` sigue limpiando marcas y fichas para las demás vistas.

### T15 · Vista de lista o miniaturas (solo frontend, sin backend)

- **Una sola preferencia por celular:** `localStorage["taller.viewMode"]` con valores `"list"` o `"grid"`; por defecto `"list"`, que es lo que ya se ve. Se lee una vez al arrancar (`view-mode.js`, un módulo chico con `getViewMode()`, `setViewMode()` y `onViewModeChange()`), con `try/catch` para el modo privado o un `localStorage` bloqueado: si falla, se usa `"list"` en memoria y la app sigue.
- **Dónde se aplica:** a los resultados de Inicio **cuando hay texto o algún filtro** y a la lista de prendas de cada carpeta. **No** a las últimas 4 de Inicio (siempre miniaturas), a Archivadas (sin botón), a la búsqueda de piezas de un conjunto ni a las subcarpetas. Elegir una opción en un lugar cambia la otra: no hay preferencia por marca, carpeta ni persona.
- **Control:** un botón de dos opciones («Lista» / «Miniaturas»), cada opción con área táctil de 44 px, `aria-pressed` y el estado visible; en Inicio sin búsqueda ni filtros **no se dibuja**. Cambiar de vista no toca texto, filtros, borrador de filtros, contador ni orden: solo vuelve a renderizar la misma lista.
- **Lista:** la fila actual (miniatura de 48 px, nombre, ruta con «>», estado/«Ficha técnica» y «Conjunto»). **Miniaturas:** tarjeta con la primera foto o placeholder (mismo `photo.url` ya comprimido, sin generar miniaturas nuevas), nombre y las mismas etiquetas, **sin ruta**; la tarjeta entera abre la ficha. Se usa `loading="lazy"`, `width`/`height` fijos y `decoding="async"` para no romper RNF-3.
- **Carpeta paginada:** «Ver más prendas» sigue agregando las siguientes 24 y las dibuja con la vista elegida; no se pierde la preferencia al recargar ni al cambiar de página.
- **Sin backend:** no hay endpoint, columna ni sincronización entre celulares; la preferencia es local (RNF-4 no se toca porque no escribe datos). Tests: no aplica pytest; se pasa `node --check` sobre `view-mode.js`, `home.js`, `folders.js` y se valida a mano el guion de T15.

### T16 · Nuevo Inicio (datos y pantalla)

- **Sin endpoint nuevo:** se extiende `GET /api/search` con `latest` (hasta 4, por `id` descendente) y se reutiliza `filters.brands` para las tarjetas de marcas. `filters.brands` ya incluye todas las marcas, incluso sin carpetas, y trae `{id, name, type}`; no hace falta otra petición ni un contador por marca (la tarjeta muestra el nombre, como pide RF-29).
- **Estado sin texto ni filtros:** el cliente dibuja, en este orden, el buscador y el botón de filtros, las tarjetas de marcas, el acceso a Archivadas y «Últimas agregadas» con `latest`; **no dibuja** `results`. Con texto o filtros dibuja el contador, el botón de vista y `results`, y oculta las tarjetas/las últimas 4. «Limpiar todo» vuelve al primer estado sin recargar.
- **Últimas 4:** siempre miniaturas (aunque la preferencia sea lista), con primera foto o placeholder, nombre, estado/«Ficha técnica» y «Conjunto»; sin ruta. Se toman de `latest`, que ya excluye archivadas; si una se archiva, entra la siguiente más nueva. Desarchivar no cambia el `id`, así que no la mueve de lugar.
- **Estados vacíos (RF-18):** si `filters.brands` está vacío → «Todavía no hay marcas» + «Crear la primera marca»; si hay marcas pero `latest` está vacío → tarjetas + «Todavía no hay prendas» + «Ir a Marcas». `latest` vacío no distingue «no hay prendas» de «todas archivadas», y no hace falta: los dos casos muestran el mismo texto. El acceso a Archivadas se mantiene en los dos.
- **Orden:** las últimas 4 por `id` descendente, sin desempate posible (el `id` es único); los resultados siguen con el orden de `sort_items` (nombre, ruta, `id` ascendente). El backend no cambia el orden por la vista.
- **Rendimiento:** `latest` se calcula de la lista de ítems que ya se armó; no hay consulta nueva y la cota de 8 consultas fijas se mantiene. La medición de RNF-3 se hace sobre la carga inicial (tarjetas + últimas 4) y sobre el peor caso de resultados, como pide la spec.
- **Tests:** en `test_search.py`, `home_latest` con 0/1/3/5 ítems, archivadas excluidas y orden por `id`; en `test_search_api.py`, la respuesta trae `latest` con la misma forma que un resultado, `latest` no depende de `q`/filtros y una prenda archivada no aparece; en `test_performance.py`, `latest` no agrega consultas (`big_queries == small_queries`, 8 fijas). Manual a 390 px: tarjetas, acceso a Archivadas, últimas 4, lista solo al buscar, estados vacíos y medición.

## Rendimiento

RNF-3: 500 prendas no archivadas con fotos repartidas entre todas las marcas y carpetas, en el peor caso (sin texto ni filtros), con la lista, el contador y las miniaturas visibles en 3 segundos o menos en el Android real con Wi-Fi.

- **Una petición y ocho consultas, sin importar cuántas prendas haya**: se elimina el N+1 del cliente actual (~550 pedidos) y no se agrega ninguna consulta por prenda. Las ocho se repiten en cada búsqueda porque no se guarda ningún snapshot entre pedidos.
- **Snapshot nuevo por pedido, sin caché ni TTL:** cada búsqueda ve lo último guardado en la base, así una prenda cargada desde el otro celular aparece de inmediato (RF-18). Con 500 prendas, ocho consultas planas y un recorrido O(n) en memoria siguen siendo milisegundos: no se gana nada cacheando y se evita el riesgo de mostrar datos viejos.
- **Miniaturas con `loading="lazy"`, `width`/`height` fijos y `decoding="async"`:** el navegador baja solo las visibles; el `src` es la foto ya comprimida de hasta 1600 px que guarda la spec 001 (no hay miniaturas aparte).
- **Filtrado en memoria O(n)**: milisegundos para 500 ítems; el orden es un solo `sort`.
- **Pruebas:** `test_performance.py` con un corpus de búsqueda de 500 prendas en varias marcas y carpetas: `big_queries == small_queries` y `<= 12` consultas; la respuesta de 500 resultados tarda menos de 2 s en local (presupuesto holgado; los 3 s son del Android real). Además, la búsqueda con texto y con los seis filtros no hace más consultas que sin filtros.
- **Fallback acordado:** si la medición real no llega, se pagina de a 24 con `has_more`/`next_page` (el `total` sigue exacto) o se dibujan de a 10 filas; se decide con la medición. **No paginar es una decisión provisional:** la medición local con 500 prendas dio 331–396 ms hasta lista, contador y miniaturas visibles (API 60 ms), así que no hace falta el fallback en local, pero se confirma o se revierte recién con el número del Android real del taller con Wi-Fi.

## Riesgos y decisiones de implementación

- **Normalización de ñ y diéresis.** `unicodedata.normalize("NFKD")` descompone «ñ» en «n» + tilde combinante y «ü» en «u» + diéresis, y se descartan las marcas; se prueba con «Bebé», «Niño», «Agüero», «ÑANDÚ» y «Bebés». No se usa `name_key` (que conserva tildes a propósito para la unicidad de nombres): son claves distintas y conviene no mezclarlas.
- **Palabras en campos distintos.** Se compara palabra por palabra contra cada campo por separado, no contra la concatenación; así una palabra no se arma con la cola de un campo y la cabeza de otro (test «sarojo»).
- **«Bebé» y «Bebe».** El filtro deduplica por forma normalizada y muestra una sola grafía, elegida por orden alfabético español (equivalente a `localeCompare("es")`) y **no por el id**: dos prendas con «Bebé» y «Bebe» muestran siempre la misma opción, aunque la de id menor sea la otra. `_variant_options` tiene que comparar con esa regla —con `sorted()` quedan las grafías acentuadas al final del alfabeto («Ámbar» después de «Zapato»)— y el test de RF-6 debe fijar la grafía esperada en lugar de aceptar cualquiera. Una prenda con las dos variantes coincide una vez y aparece una vez.
- **Carpetas solapadas.** Se comparan ids de carpeta expandidos con `subtree_ids`; elegir una carpeta y su subcarpeta da el mismo conjunto y el ítem se evalúa una vez (no hay bucle por carpeta).
- **Resultados duplicados.** No pueden darse por construcción: un ítem por fila de `prenda`. Se prueba igual con dos valores del mismo filtro, dos variantes equivalentes y dos carpetas solapadas.
- **Filtros incompatibles.** Variante o talle + conjunto → el conjunto no aparece; estado + prenda de terceros → no aparece; estado + conjunto sin estado → no aparece. No se descarta ningún filtro en silencio: la lista queda vacía y se ve «Ningún resultado» con «Limpiar todo» (RF-17).
- **Caché de `data.js`.** Se quita la caché de Inicio para que una búsqueda no muestre datos viejos después de editar o archivar; `invalidateAll()` se sigue llamando tras cada cambio. Del lado del servidor no se agrega ninguna caché: el snapshot se arma en cada `GET /api/search`.
- **Datos viejos entre pedidos.** No se reutiliza el snapshot: cada búsqueda lo arma de nuevo. Una prenda recién guardada desde el otro celular aparece en la búsqueda siguiente sin reiniciar la app; el costo son las mismas ocho consultas por pedido, ya contempladas en RNF-3.
- **Estado vacío confundido con «sin resultados».** Se distinguen por si hay texto o filtros; el vacío de Inicio usa `filters.brands` para «no hay marcas» y `latest` para «no hay prendas» (incluidas todas archivadas).
- **Costo de 500 filas en el DOM.** En el estado de búsqueda, 500 filas con texto y una miniatura diferida es aceptable en un celular; si la medición real falla, se pagina (fallback de rendimiento). En Inicio sin texto ni filtros solo se dibujan las tarjetas de marcas y 4 miniaturas, aunque la respuesta traiga los 500 resultados; el contador y el `total` no cambian con eso.
- **Textos y fechas.** El orden alfabético se calcula en el backend con nombre normalizado y desempate por ruta; el frontend no reordena, así una búsqueda y la siguiente dan el mismo orden (RF-19).
- **Rendimiento del filtro de variante.** Es una comparación de conjuntos de claves por prenda, no una consulta por variante.
- **Opción «Único» sin datos.** Se ofrece solo si hay al menos una prenda no archivada de talle único, igual que un talle numérico solo aparece si existe. Si el usuario prefiere verla siempre (aunque no dé resultados), es un cambio de una condición en `build_options` y su test; la spec no lo exige.

## Fuera de alcance

- Elegir el criterio de orden, búsquedas guardadas o recientes, sugerencias, búsqueda difusa, operadores, resaltado, búsqueda por voz/foto/código.
- Buscador o filtros en Archivadas, en una marca o en una carpeta: viven solo en Inicio.
- Filtros por tela, rango de talles, cantidad, fecha o autor; compartir o exportar resultados.
- Insumos y notas (spec 004); instalación (spec 006); dos celulares y edición simultánea quedan fuera de alcance (spec posterior).
- Cambios de modelo de datos, de las etiquetas de la spec 002 y de las pantallas de marca, carpeta y Archivadas.

## Dependencia nueva

- **Ninguna.** Todo se resuelve con la biblioteca estándar de Python (`unicodedata`), Flask, SQLAlchemy/SQLite y JS puro.
