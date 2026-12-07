---
name: folder-tree
description: Reglas del árbol de marcas y carpetas de la App del Taller. Úsala al crear, mover, borrar o contar carpetas y prendas.
---
## Modelo
- Cada nodo (marca o carpeta) tiene un `parent_id`; las marcas no tienen padre. La profundidad es ilimitada.
- Una prenda pertenece a exactamente una carpeta.

## Reglas
- Mover una carpeta dentro de sí misma o de una de sus descendientes está prohibido (evita ciclos).
- Dos carpetas con el mismo nombre no pueden estar en el mismo lugar.
- Contar y listar descendientes se hace de forma recursiva, en una función pura que reciba la lista de nodos (sin Flask ni base de datos).
- Antes de eliminar una carpeta con contenido, calcular cuántas subcarpetas y prendas se borrarán y pedir confirmación.
- La ruta se muestra como Marca › Carpeta › Subcarpeta.

## Pruebas mínimas
- Árbol de 3 niveles, mover a un descendiente (debe fallar), nombres repetidos, carpeta vacía, borrado con contenido.
