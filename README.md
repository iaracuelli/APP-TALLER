# App del Taller — cómo usar este kit en OpenCode

## 1. Preparar
1. Abrí una terminal en esta carpeta e iniciá git: `git init`, `git add -A`, `git commit -m "kit inicial"`.
2. Creá el entorno de Python: `python -m venv venv`, activalo (`venv\Scripts\activate` en Windows) y `pip install flask flask-sqlalchemy pytest`.
3. Ejecutá `opencode`, conectá el modelo (`/connect`, `/models`) y corré `/init` **solo si querés comparar**: ya trae su `AGENTS.md`.
4. Reiniciá con `/restart` y comprobá con `/agents` que aparezca **coordinator**.

## 2. Qué trae
- `AGENTS.md` y `MEMORY.md` (Clase 1).
- `docs/constitution.md`, `specs/001-fichas-y-carpetas/spec.md`, comando `/feature`, skills `folder-tree` y `stock-rules` y `opencode.json` con Chrome DevTools (Clase 2).
- Cuatro agentes en `.opencode/agents/`: coordinator, planner, implementer y reviewer (Clase 3).

## 3. Flujo
Elegí **coordinator** con Shift+Tab y pedile, por ejemplo:

> Quiero implementar la spec 001 (fichas de prendas y carpetas). Ya existe un borrador en specs/001-fichas-y-carpetas/spec.md. Sigue el flujo SDD completo.

Respondé las preguntas de una en una, aprobá la spec, el plan y las tareas, y al final pedí tres revisores en paralelo.

## 4. Orden de las specs
001 fichas y carpetas → 002 stock → 003 búsqueda y filtros → 004 insumos y notas → 005 acceso con contraseña → 006 PWA y publicación.
