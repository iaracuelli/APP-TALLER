# MEMORY.md — App del Taller
Memoria del proyecto entre sesiones. Máximo ~50 líneas: resume o elimina lo que ya no aporte.

## Estado actual
- T0–T10 implementadas y primera ronda de correcciones de la validación aplicada; quedan pendientes RF-63 (zoom con dos dedos), RNF-2 y RF-21 (cámara/galería) en el Android real.
- Spec 002 completa: T0–T4 (tabla `stock`, servicio puro, API de la celda, estado en ficha/listas/conjuntos, pérdidas/movimiento y pantalla de stock). Avisos de pérdida RF-27 a RF-30 corregidos en la interfaz.
- Backend: Flask + SQLite; marcas, carpetas, prendas, talles, fotos, variantes, conjuntos, archivo y stock por celda. `pytest` en verde: 259 tests.
- T9: carpeta paginada de a 24 con `pagination` y `?with_photos=1`; T10: visor en `<dialog>` con paso de fotos, zoom de dos dedos y la `url` guardada de hasta 1600 px.
- Frontend: PWA sin frameworks ni build; router por hash, vistas en `frontend/js/views/`, `ui.js` (shell, íconos, hojas, `stockTag`) y `data.js` (caché y conteos).
- Rutas: Inicio `#/`, Marcas `#/marcas`, marca `#/marcas/<id>`, carpeta `#/marcas/<id>/carpeta/<id>`, ficha `#/prendas/<id>` (sirve prendas y conjuntos), Archivadas `#/archivadas`.
- Interfaz a 390 px sin scroll horizontal, textos en español, fuentes locales, hojas que suben, diálogo de confirmación y barra inferior solo con Inicio y Marcas.

## Decisiones (y por qué)
- Un conjunto es una fila de `prenda` con `kind = conjunto`: reutiliza fotos, ficha, mover y eliminar sin tablas nuevas. Se crea solo por `POST /api/sets`, que exige ≥1 pieza.
- `pieza_conjunto` enlaza prendas sin copiarlas; `sets.py` es puro. Al borrar prendas/marcas/carpetas se borran sus enlaces y la respuesta agrega `emptied_sets` y `photo_file_errors` si hubo.
- Un conjunto no admite `fabric`, talles ni variantes; no tiene stock editable (solo el calculado). Una pieza no puede ser conjunto ni estar archivada. La ruta usa `>` y los inputs de foto no llevan `capture`.
- Stock (002): `stock` usa `variante_key` (0 = «Sin variante») dentro del único `(prenda_id, variante_key, talle)`; `talle` guarda el número; `stock.py` es puro y da total, estado (0 / 1–6 / 7+), etiquetas, mínimo de conjuntos y pérdidas.
- Ficha y listas: la ficha agrega `stock` en la raíz (`{rows, total, state, label, editable}`; terceros `rows: []`/`ficha_tecnica`/`editable: false`). Carpetas y archivadas agregan solo `{total, state, label}` en cada prenda; un conjunto da el mínimo de sus piezas propias (archivadas incluidas) o `null` sin piezas propias, vacío o en terceros.
- Cálculo en bloque (T2): `_stock_totals` y `_set_totals` hacen una consulta agregada por página; ficha, carpeta y archivadas comparten `stock.summary` y `STATE_LABELS`. Cota `<= 11` consultas en `test_performance.py`.
- `PUT /api/garments/<id>/stock` guarda `{variant_id|null, talle, cantidad}` y devuelve `{cell, stock: {total, state, label}}`; valida prenda → marca propia → talle de la ficha → variante → `normalize_quantity`.
- «Sin variante» solo se crea con el primer guardado > 0 sin variantes; guardar 0 no crea fila pero deja en 0 la existente; con variantes ya no se crea (`STOCK_NO_UNVARIANT_ROW`). Renombrar, archivar y agregar talles/variantes no mueven el stock.
- Pérdidas (T3): previews informan `counts.stock`; sin `?confirm=true` todo responde 409 y no borra. Mover a terceros con stock > 0 → `STOCK_TO_THIRD_PARTY`; las carpetas nunca cambian de marca (`FOLDER_OTHER_BRAND`).
- Avisos de pérdida en la interfaz: `ui.stockQuantityLabel` unifica «N unidades de stock»; variante usa su preview (sin «Sin variante»), prenda/marca/carpeta suman `counts.stock`, y quitar talles usa el 409 con `counts.stock` para un único diálogo y reintenta `PATCH ?confirm=true`. Cancelar no cambia nada.
- Pantalla (T4): la tabla arma filas = variantes + «Sin variante» (se muestra siempre si no hay variantes, para poder cargar) y columnas = talles ascendentes. La primera columna es `position: sticky`; el scroll queda dentro de `.stock-scroll`. Celda = `−`, input `inputmode="numeric"` y `+`, 44 px; guarda al `change`/Enter o al tocar los botones, sin confirmación, y actualiza total, etiqueta y tag del encabezado sin recargar.
- Pantalla (T4): `ui.stockTag(stock)` usa `state`/`label` del backend (no recalcula); tonos `stock-ok`/`stock-low`/`stock-none`/`tecnica` con los colores de `docs/design.md`. Conjunto: fila «Stock calculado» con «Se pueden armar N conjuntos completos»; terceros: «Ficha técnica» sin tarjeta.
- Diseño: fondo `#FBF7F2`, texto `#2A2421`, acento `#9A3B5A`, peligro `#9B2C2C`, Fraunces/Inter, radios 16/14/12/10, foco 2 px, botones 44/48 px.
- Archivar conserva stock; las rutas `/api/...` inexistentes dan 404; RNF-3 probado reiniciando sobre la misma base, ahora también con talles, variante y cantidades.
- Árbol por `parent_id`; raíz = carpeta sin padre; unicidad por `(parent_id, name_key)` y en raíz `(brand_id, name_key)`. `foto` tiene un solo dueño por `CHECK`; compresión con EXIF y `os.replace`.

## Aprendizajes y errores a evitar
- `chrome-devtools resize_page` queda en 500 px: usar `emulate({viewport: "390x844x3,mobile,touch"})`; el render async de la vista necesita esperar antes de leer el DOM.
- La ficha devuelve `stock` en la raíz de la respuesta (`data.stock`); en Inicio cada prenda llega con el detalle completo. Las listas de carpeta y archivadas sí traen `garment.stock`.
- No duplicar la lógica de estado en JS: usar `state`/`label`. Tras guardar una celda, invalidar `data.js` para que la próxima visita no muestre el total viejo.
- PowerShell 5 `Invoke-RestMethod` manda JSON en latin-1: sembrar texto con tilde con Python en UTF-8.
- Un `await` dentro de una función normal rompe el módulo entero: revisar con `node --check` antes de probar en el navegador.
- `ui.el` no aplica `id` si viene como prop suelta: va dentro de `attrs`.
- SQLite: el CHECK de coherencia de stock debe exigir `variante_key = variante_id`; comparar solo con `IS NULL` deja claves incoherentes.
- Las etiquetas de estado viven solo en `stock.STATE_LABELS`; los `counts` de prenda/marca/carpeta incluyen `stock` y todo test que compare el dict exacto debe traer la clave.
- Los avisos de stock deben leer `counts.stock`; no recalcular ni mostrar 0. El diálogo de quitar talles se abre encima de la hoja de edición y cancelar deja todo intacto.

## Próximos pasos
- Spec 002 cerrada; sigue la 003 (búsqueda y chips de stock).
- Pendiente en el Android real: RF-63 (zoom con dos dedos), RNF-2 (500 prendas con Wi-Fi) y RF-21 (cámara/galería).
