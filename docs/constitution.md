# Constitución del Proyecto: App de Taller de Costura
Principios innegociables. Se escribe una vez; cualquier cambio se decide acá primero.

1. **Simplicidad:** backend en Python (Flask + SQLite) y frontend en HTML, CSS y JS puros, sin frameworks de frontend ni paso de build.
2. **La spec manda:** no se escribe código sin un requisito aprobado en `specs/`.
3. **Lógica separada:** las reglas del negocio (carpetas, stock, filtros) viven en funciones sin Flask ni HTML, para poder probarlas solas.
4. **Tests como puerta:** `pytest`; está prohibido avanzar a la siguiente tarea con tests en rojo.
5. **Datos sagrados:** nunca se pierde una prenda, una foto ni un stock sin confirmación; los cambios en la base mantienen lo ya guardado.
6. **Móvil e idioma:** todo se usa cómodo desde un celular Android; código en inglés, interfaz y documentación en español.
