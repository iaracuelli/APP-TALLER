# AGENTS.md — App del Taller
App instalable (PWA) para un taller de costura: fichas de prendas con fotos, stock por variante y talle, insumos y notas. La usan dos personas desde el celular Android. Proyecto del final de AED III: el código debe poder explicarse en una exposición.

## Stack y estructura
- Backend: Python + Flask + SQLite (SQLAlchemy). Frontend: HTML, CSS y JavaScript puros, servido por Flask. Sin frameworks de frontend ni build.
- `backend/app.py` (rutas), `backend/models.py` (tablas), `backend/services/` (lógica pura, sin Flask), `backend/tests/` (pytest).
- `frontend/` (index.html, css, js, manifest y service worker). `uploads/` guarda las fotos.
- Las specs viven en `specs/NNN-nombre/` (spec.md, plan.md, tasks.md). La constitución, en `docs/constitution.md`.

## Convenciones
- Código e identificadores en inglés; textos de la interfaz y documentación en español.
- Código simple, nombres descriptivos y comentarios solo donde aporten.
- Pantallas pensadas para celular (390 px de ancho) y botones de al menos 44 px.

## Datos
- Marcas: nombre editable y tipo `propia` (lleva stock) o `terceros` (solo ficha técnica).
- Carpetas: árbol de profundidad ilimitada (cada carpeta apunta a su padre, que es una marca o una carpeta).
- Cada prenda está en UNA sola carpeta. Un conjunto es una prenda de tipo `conjunto` que enlaza a sus piezas.
- Talles numéricos (85, 90, 95…). Stock = cantidad por variante y talle, solo en marcas propias.
- Archivar (oculta, se puede recuperar) y eliminar (definitivo) son acciones separadas.

## Forma de trabajar
- Sigue el flujo SDD: constitución → spec (EARS) → plan → tareas → implementación → validación.
- Tests primero (rojo), después el código. Nunca des una tarea por hecha con `pytest` en rojo.
- Haz solo lo que pide la tarea: no añadas funcionalidades por tu cuenta.
- Cambios pequeños y enfocados; no reescribas lo que ya funciona.
- Al terminar, resume qué cambiaste y cualquier decisión que deba revisar.

## Límites
- ✅ Siempre: lógica de carpetas, stock y filtros en funciones puras con tests; actualizar `MEMORY.md` al terminar cada tarea; textos de la interfaz en español.
- ⚠ Pregunta antes: añadir una dependencia, crear tablas o cambiar el modelo de datos, tocar `docs/constitution.md`.
- 🚫 Nunca: borrar prendas, fotos o stock sin confirmación; guardar claves o datos personales en el repositorio; añadir frameworks de frontend o un paso de build.

## Memoria
- Al empezar, lee `MEMORY.md` para conocer el estado del proyecto y las decisiones tomadas.
- Al terminar una tarea, actualízalo: estado actual, decisiones importantes (con su porqué) y errores a evitar.
- Mantenlo breve (máximo ~50 líneas): resume o elimina lo que ya no aporte.
- Si algo se convierte en una regla permanente, propón moverlo a `AGENTS.md` en lugar de dejarlo en la memoria.
- No guardes nunca datos sensibles (claves, tokens, datos personales).

## Verificación
- Tests: `pytest` desde la raíz del proyecto (con el entorno virtual activado).
- Interfaz: Chrome DevTools MCP, incluida la vista móvil de 390 px.
- Para empezar de cero: borrar `backend/taller.db` y la carpeta `uploads/`.
