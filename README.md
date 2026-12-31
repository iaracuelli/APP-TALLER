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
001 fichas y carpetas → 002 stock → 003 búsqueda y filtros → 004 insumos y notas → 005 acceso con contraseña → 006 PWA instalable.

## 5. PWA instalable (spec 006): verificación local y pasos manuales pendientes en Android
La spec 006 está implementada y verificada en local (Chrome DevTools en `localhost`, con y sin contraseña). La prueba en el Android real contra `https://iaracuelli.pythonanywhere.com` **queda pendiente** y no está marcada como hecha.

1. Subir o copiar a PythonAnywhere los archivos nuevos o actualizados: `frontend/manifest.webmanifest`, `frontend/icons/icon-192.png`, `frontend/icons/icon-512.png`, `frontend/sw.js`, `frontend/index.html`, `frontend/js/pwa.js`, `frontend/js/router.js` y `backend/app.py` (MIME del manifest y `Cache-Control: no-cache` de `/sw.js`), y recargar la app en PythonAnywhere.
2. En un Android con Chrome, abrir `https://iaracuelli.pythonanywhere.com` y usar el menú de Chrome → «Instalar app» (o «Agregar a pantalla de inicio»). Comprobar que queda con el nombre «Taller» y su ícono.
3. Abrir la app instalada: debe abrir en modo `standalone` en `/`, sin barra del navegador. Con contraseña configurada aparece primero el ingreso de la spec 005 y no se ven datos hasta ingresar; sin contraseña abre directo en Inicio; «Cerrar sesión» sigue funcionando.
4. Comprobar que Cache Storage está vacío y que no hay respuestas de la API ni fotos en caché; la API y las fotos siguen respondiendo 401 «No autorizado» sin sesión.
5. Probar también por una dirección HTTP común: Chrome no ofrece instalar, la app carga igual y el ingreso y la sesión dependen de la spec 005 (en producción la cookie `Secure` exige HTTPS); no es un fallo de la app.

Notas: los íconos se pueden reemplazar conservando nombre y tamaño (`icon-192.png` 192×192, `icon-512.png` 512×512, hasta 20 KB) sin tocar el manifest; borrar los datos del sitio en el navegador pierde la sesión y el registro del service worker del lado del navegador (se vuelve a registrar al abrir la app y, con contraseña, pide ingresar de nuevo; los datos del servidor no se tocan).
