# MEMORY.md — App del Taller
Memoria del proyecto entre sesiones. Máximo ~50 líneas: resume o elimina lo que ya no aporte.

## Estado actual
- T0–T10 implementadas y primera ronda de correcciones de la validación aplicada; quedan pendientes RF-63 (zoom con dos dedos), RNF-2 y RF-21 (cámara/galería) en el Android real.
- Backend: Flask + SQLite; marcas, carpetas, prendas, talles, fotos (compresión 1600 px, cupo 5), variantes con foto, conjuntos con piezas y archivo. `pytest` en verde: 180 tests.
- T9: `GET /api/folders/<id>` pagina de a 24 (`?page=`, `pagination`, `?with_photos=1`); la lista usa lazy y «Ver más prendas». Medición local en `docs/performance-t9.md`.
- T10: visor en `<dialog>` (`photo-viewer.js`) que abre con `showModal()`, cierra, pasa de foto solo si hay más de una y amplía con dos dedos con Pointer Events + `transform` (1–4). Usa la `url` guardada de hasta 1600 px, sin backend nuevo ni miniatura.
- Frontend: PWA sin frameworks ni build; router por hash, vistas en `frontend/js/views/`, `ui.js` (shell, íconos, hojas, confirmación) y `data.js` (caché y conteos).
- Rutas: Inicio `#/`, Marcas `#/marcas`, marca `#/marcas/<id>`, carpeta `#/marcas/<id>/carpeta/<id>`, ficha `#/prendas/<id>` (sirve prendas y conjuntos), Archivadas `#/archivadas`.
- Interfaz a 390 px sin scroll horizontal, textos en español, fuentes locales en `frontend/fonts` (Fraunces 600 e Inter variable), sin CDN.
- Hojas que suben para marca/carpeta/prenda/conjunto/variante, hoja de acciones y diálogo centrado de confirmación. Barra inferior solo con Inicio y Marcas.
- «Archivar»/«Desarchivar» activo en la ficha; la vista Archivadas lista nombre, tipo y ruta, y desarchiva en el lugar. Inicio tiene acceso a Archivadas. La ficha de una archivada vuelve a `#/archivadas`.
- La base local tiene datos de demo (3 marcas, carpetas, 6 prendas, fotos y variantes); se puede borrar `backend/taller.db` y `uploads/` para empezar de cero.

## Decisiones (y por qué)
- Un conjunto es una fila de `prenda` con `kind = conjunto`: reutiliza fotos, ficha, mover y eliminar sin tablas nuevas. Se crea solo por `POST /api/sets`, que exige ≥1 pieza.
- `pieza_conjunto` (`conjunto_id`, `pieza_id`, `position`, único por par) enlaza prendas sin copiarlas: la pieza sigue viviendo en su carpeta. `sets.py` es puro (`can_link`, `remove_piece_result`).
- Al borrar prendas/marcas/carpetas se borran sus enlaces y la respuesta agrega `emptied_sets` (solo si hay conjuntos vaciados, para no romper los tests que esperan `{"deleted": True}`). Los conjuntos no se borran solos. La UI muestra un toast con los nombres antes de navegar.
- Si un archivo de foto no se puede borrar en una baja masiva, la fila se borra igual y la respuesta agrega `photo_file_errors` (lista de archivos): preferible un huérfano avisado a una baja a medias.
- Un conjunto no admite `fabric` en `PATCH` (`SET_FABRIC`). La ruta de la interfaz usa `>` (ficha, migas, opciones y Archivadas) y los inputs de foto no llevan `capture`, para ofrecer cámara o galería.
- Un conjunto no lleva talles, stock ni variantes: la API responde `SET_TALLES`/`SET_VARIANTS` y la ficha no muestra esos bloques. Una pieza no puede ser conjunto ni estar archivada.
- T6 no tocó el backend: Inicio y los conteos se componen con los endpoints existentes y caché en `data.js`.
- Árbol por `parent_id`; raíz = carpeta sin padre; unicidad por `(parent_id, name_key)` y en raíz `(brand_id, name_key)`. `tree.py` es puro (rutas, subárboles, ciclos, conteos).
- Borrado manual de hijos a padres (enlaces → fotos → variantes → talles → prendas → carpetas); los conteos incluyen variantes y fotos de variantes.
- `foto` tiene un solo dueño por `CHECK` (prenda o variante); cupo 5 solo para fotos de prenda. Compresión con EXIF y temporal + `os.replace`; el original intacto.
- Diseño de `docs/design.md`: fondo `#FBF7F2`, texto `#2A2421`, acento `#9A3B5A`, peligro `#9B2C2C`, Fraunces/Georgia + Inter, radios 16/14/12/10, foco 2 px, botones 44/48 px.
- Tira de fotos: tarjeta de 210 px y miniatura de variante de 56 px; «Quitar» (no «Quitar foto») para que no se parta en dos líneas. La tira scrollea sola; la página no.
- Visor sin backend: la foto de prenda y la miniatura de variante van dentro de un botón que abre el visor con la misma `url` guardada; no hay endpoint de miniatura (contrato en `test_photos_api.py`). El zoom usa `touch-action: none` solo en la imagen y `transform`, no `pinch-zoom`, para no ampliar el layout de 390 px.
- No se ofrece archivar en marcas ni carpetas (RF-51).
- Archivo solo de prendas/conjuntos: `POST /api/garments/<id>/archive|unarchive` (idempotentes) y `GET /api/archived` con resumen y ruta. La carpeta ya filtra `archived=False`; archivar un conjunto o una pieza no cambia el estado del otro.
- Una pieza archivada sigue en sus conjuntos y se ve con la etiqueta «Archivada» de `sets.js`; no se puede enlazar a un conjunto nuevo hasta desarchivarla (RF-43, RF-52).
- Las rutas `/api/...` inexistentes responden 404 aunque el método no coincida: el catch-all estático de Flask devolvía 405 para POST a marcas/carpetas.
- Paginación de carpeta: 24 fijas, `page` 1-based y `pagination` `{page, per_page, total, has_more, next_page}`. `with_photos=1` agrega `photo` a cada resumen; sin ese parámetro el contrato viejo de 4 campos queda intacto.
- `data.js` guarda la página 1 y el `total` por carpeta (los conteos no dependen de tenerlas todas); Home recorre las páginas restantes y la carpeta usa «Ver más» incremental.
- RNF-3: crear la app dos veces sobre la misma base y `uploads/` no borra nada; `test_restarting_with_data_keeps_everything` lo prueba con marca, carpeta, prenda, foto y conjunto.

## Aprendizajes y errores a evitar
- `chrome-devtools resize_page` queda en 500 px: usar `emulate({viewport: "390x844x3,mobile,touch"})`.
- PowerShell 5 `Invoke-RestMethod` manda JSON en latin-1: sembrar texto con tilde con Python/`urllib` en UTF-8.
- Input file oculto accionado por un botón: `aria-hidden` y `tabindex="-1"` para no duplicarlo en accesibilidad.
- Pillow: `ImageOps.exif_transpose` antes de redimensionar; si no, la foto de cámara queda girada.
- Un 404 de `/favicon.ico` en consola no es un bug de la vista.
- Un `await` dentro de una función normal rompe el módulo entero: revisar con `node --check` antes de probar en el navegador.
- `ui.el` no aplica `id` si viene como prop suelta: va dentro de `attrs` (por eso fallaba `#garment-list`).

## Próximos pasos
- Pendiente en el Android real: RF-63 (zoom con dos dedos), RNF-2 (500 prendas con Wi-Fi) y RF-21 (cámara/galería). El resto de T9 y T10 está cubierto por tests y la vista a 390 px.
