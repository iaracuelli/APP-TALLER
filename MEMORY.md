# MEMORY.md — App del Taller
Memoria del proyecto entre sesiones. Máximo ~50 líneas: resume o elimina lo que ya no aporte.

## Estado actual
- Sin código todavía. Hay constitución, spec 001 (borrador) y el sistema de agentes.
- Mockup navegable aprobado en lo general (pantallas: Inicio, Marcas, Carpetas, Ficha, Insumos, Notas).

## Decisiones (y por qué)
- Backend Flask + SQLite y frontend puro: es lo visto en la materia y se puede explicar en 20–30 min.
- PWA instalable en Android; HTTPS es obligatorio para cámara e instalación.
- Una prenda vive en una sola carpeta; los conjuntos son fichas que enlazan a piezas (evita duplicar stock).
- Archivar y eliminar son acciones distintas: archivar se puede deshacer.
- Talles numéricos (85–115); la marca propia lleva el nombre real de la marca, "propia/terceros" es solo un tipo.
- Notas con fotos opcionales, sin convertirse en prenda.

## Aprendizajes y errores a evitar
- (vacío por ahora)

## Próximos pasos
- Cerrar las dudas abiertas de la spec 001 y aprobarla.
- Specs siguientes: 002 stock, 003 búsqueda y filtros, 004 insumos y notas, 005 PWA y despliegue.
