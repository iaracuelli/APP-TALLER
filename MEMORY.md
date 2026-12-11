# MEMORY.md — App del Taller
Memoria entre sesiones. Máximo ~50 líneas: resume o elimina lo que ya no aporte.

## Estado actual
- Specs 001 a 004 implementadas; T13–T22 verificadas en local. `pytest` **578** en verde (559 + 19 de T20; el test de corpus de T18 se ajustó a la prioridad nueva). Frontend PWA sin frameworks ni build; interfaz a 390 px y textos en español.
- Backend: Flask + SQLite; marcas, carpetas, prendas, talles con modo, fotos, variantes, conjuntos, archivo, stock, insumos y notas.
- Falta la prueba física en el Android real de T11/T12 y medir RNF-2/RNF-3 en Android (ver «Próximos pasos»).

## Decisiones (y por qué)
- Un conjunto es una `prenda` con `kind = conjunto`; `pieza_conjunto` enlaza prendas sin copiarlas, `sets.py` es puro y su stock es el mínimo de las piezas propias. Se crea por `POST /api/sets`: en marca propia exige ≥1 pieza propia (`SET_PIECE_REQUIRED`); en terceros admite vacío o solo piezas de terceros. Agregar exige el mismo tipo de marca (`SET_PIECE_OTHER_TYPE`); quitar siempre se permite y no borra la prenda (T20).
- Interfaz de conjuntos (T21): la hoja usa `snapshot.brand.type` para mostrar «Crear sin piezas» solo en terceros y para pedir candidatos con `GET /api/search?brand_type=…` (sin ruta nueva); el selector filtra `kind = prenda` (el snapshot ya excluye archivadas) y en el detalle descarta las enlazadas. En propia, guardar sin piezas muestra el texto exacto en la hoja; en terceros el vacío es válido. El mixto heredado se muestra con sus dos `brand_type`; «Agregar pieza» usa el tipo de la marca del conjunto, así no ofrece el otro tipo.
- Verificación de conjuntos (T22): `docs/design.md` quedó igual a lo implementado, sin desvíos. A 390 px se comprobaron alta propia/terceros, detalle, vacío, mixto heredado, residuo, «Conjunto» sin stock en Inicio/búsqueda/carpetas y la regresión de stock/búsqueda/Inicio. La interfaz no ofrece mover una prenda a otra marca; esos mensajes quedan cubiertos por los tests de T20.
- Carpetas: árbol de profundidad ilimitada (`tree.py`); cada prenda está en una sola. Archivar/desarchivar es separado de eliminar y las archivadas no se listan en carpetas.
- Stock (002): `stock` usa `(prenda_id, variante_key, talle)` con `variante_key = 0` para «Sin variante»; `stock.py` da total, estado (0 / 1–6 / 7+), etiquetas y pérdidas. `UNIQUE_TALLE = 0` reutiliza la misma tabla para «Único».
- Ficha y listas: la ficha trae `stock: {rows, total, state, label, editable}`; terceros `rows: []`/`ficha_tecnica`/`editable: false`; carpetas y archivadas solo `{total, state, label}`. Conjunto = mínimo de piezas propias o `null`.
- `prenda.size_mode` (`numeric`/`unique`, default `numeric`) se agrega con migración idempotente al arrancar; el cambio de modo pide confirmación con `counts.stock`, borra talles y filas del modo anterior y deja la ficha vacía.
- Stock guardado: `PUT /api/garments/<id>/stock` valida prenda propia, talle de la ficha, variante y `normalize_quantity`; «Sin variante» solo se crea con el primer guardado > 0 sin variantes. Sin `?confirm=true`, pérdidas y borrados responden 409 y no borran.
- Terceros sin variantes (T13): la fuente de verdad es el tipo de la marca de la carpeta. Ficha, conteos, filtros y stock ignoran variantes de terceros, pero sus fotos cuentan al borrar. Crear/editar/borrar variantes en terceros → `VARIANT_ON_THIRD_PARTY`.
- Movimiento entre tipos: primero conjuntos —con piezas → `SET_MOVE_PIECES`; prenda que es pieza → `GARMENT_MOVE_PIECE`; conjunto vacío se mueve— y después stock: propia→terceros exige stock total 0 y sin variantes (`STOCK_TO_THIRD_PARTY`; puede arrastrar una fila en 0); terceros→propia se rechaza con variantes (`THIRD_PARTY_VARIANTS`, prioridad) o con **al menos una fila** de stock guardada, aunque sea 0 (`THIRD_PARTY_STOCK`, cierre T18). No se borra nada.
- Búsqueda (003): `search.py` es puro; `normalize_text` descarta tildes/ñ/diéresis y exige todas las palabras; filtros OR dentro y AND entre; carpetas con `tree.subtree_ids`; `GET /api/search` arma un snapshot con **8 consultas fijas** y `photo`/`stock` ya calculados. Sin caché.
- Inicio (T16): `search()` devuelve `latest` (máx. 4 no archivadas, por `id` descendente) desde los ítems ya armados, sin consultas extra. `home.js` dibuja tarjetas + Archivadas + últimas 4 sin búsqueda, y contador + vista + resultados con texto/filtros. `view-mode.js` guarda `localStorage["taller.viewMode"]`.
- Insumos y notas (004): `supplies.py` y `notes.py` puros; `note_photo` en tabla propia, cupo de 5 independiente del de prendas, sin autor ni historial. Las notas se crean antes de procesar fotos y devuelven `photo_errors`; borrar pide confirmación.
- Dos botones de foto (T11): cada contexto tiene un input con `capture="environment"` y otro sin `capture`; `ui.js` centraliza `photoChoiceButtons`/`bindPhotoPicker`. Visor (T12): `.viewer` con `isolation: isolate` y controles en `z-index` superior.
- Foto de variante (T19): `createVariant`/`updateVariant` son `async` y usan `readResponse(await fetch(...))` en la rama `FormData`; `resetPhotoPicker` de `ui.js` limpia inputs y «Foto elegida» desde el `finally` de alta y edición, así un fallo no deja la foto para la variante siguiente (RF-67). Prenda, conjunto y nota no cambiaron.
- RNF-3 local: medición única en T18 con corpus de 500 activos y 512 JPEG reales en `uploads/` (método y cifras en `specs/001-fichas-y-carpetas/tasks.md`). Es indicativa; Android pendiente.

## Aprendizajes y errores a evitar
- `filter_items` necesita el mapa `parent_id → hijos` para subcarpetas; no dupliques umbrales ni etiquetas de estado: salen de `stock.summary`/`set_total`. Contar consultas con conjuntos (8 fijas; sin conjuntos no se mide `_set_totals`).
- Chrome DevTools: `resize_page` queda en 500 px; usar `emulate({viewport:"390x844x3,mobile,touch"})` y esperar el render async antes de leer el DOM. Para clics, `evaluate` con `element.click()` si el uid falla.
- Al agregar bloques a `home.js`, guardarlos en `nodes` antes de `updateChrome()`. El navegador cachea `home.js`: usar `navigate_page` con `ignoreCache`.
- No ordenar variantes por nombre visible con `sorted()` (elige «Bebe»); usar `_spanish_order_key`. `ui.el` pone `id` solo dentro de `attrs`.
- PowerShell 5 manda JSON en latin-1: sembrar tildes con Python UTF-8. Un `await` en función normal rompe el módulo: `node --check`.
- `readResponse(fetch(...))` sin `await` pasa una promesa y truena con «response.json is not a function»; el test de contrato de T19 lo impide en todo `api.js`. Al limpiar formularios de foto, hacerlo en `finally` y también la etiqueta «Foto elegida».
- 004: SQLite no controla FKs sin `PRAGMA foreign_keys=ON`; los CHECK/UNIQUE sí. No dupliques el 5 de fotos ni los máximos 80/40/2000; el frontend solo espeja el cupo. No muestres fecha ni autor en Notas.
- Stock en terceros: las filas viejas no se ven ni se editan; por eso no se puede volver a propia con al menos una fila de stock (aunque sea 0) o variantes. El rechazo usa `has_stock_rows` (bool), no el total. Los tests siembran `Stock`/`Variant`/`SetPiece` directo en la base.
- Conjuntos: un mixto o un residuo (propio con solo piezas de terceros, o al revés) no se puede crear por API; se siembra directo en `pieza_conjunto`. `is_mixed` mira solo los tipos de las piezas, no el de la marca. En el movimiento, la pieza de un conjunto tiene prioridad sobre el rechazo de stock; el corpus de T18 se ajustó así.

## Próximos pasos
- Android real: RF-21/RF-30 (cámara/galería, T11), RF-61/RF-63 (zoom, T12), RNF-2 (500 prendas), RNF-3 (500 prendas con Wi-Fi) y RF-26/RF-67 (foto de variante, T19). No marcar esos criterios antes.
- Si aparece una regla permanente, proponerla en `AGENTS.md`.
