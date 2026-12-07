---
name: stock-rules
description: Reglas de stock de la App del Taller. Úsala al tocar cantidades, estados de stock o filtros por stock.
---
## Modelo
- El stock es una cantidad entera ≥ 0 por combinación de prenda, variante y talle.
- Solo las marcas de tipo `propia` llevan stock; las de `terceros` solo tienen ficha técnica.
- Los talles son números (85, 90, 95, 100, 105, 110, 115) y se ordenan de menor a mayor.

## Reglas
- Nunca permitir cantidades negativas ni decimales.
- Estado de una prenda según su total: 0 = «Sin stock»; de 1 a 6 = «Poco stock»; más de 6 = «Con stock». El umbral de 6 es un valor propuesto, a confirmar en la spec.
- Un conjunto no suma stock propio: se calcula con sus piezas.
- Calcular totales y estados en funciones puras con tests.
