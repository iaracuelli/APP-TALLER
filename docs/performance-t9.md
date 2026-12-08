# Medición de rendimiento · T9

Fecha: 2026-12-07. Medición local, no la del Android real del taller.

## Escenario

- 500 prendas con 3 fotos cada una en 20 carpetas (25 prendas por carpeta).
- `GET /api/folders/<id>?page=1&with_photos=1`, página de 24 prendas.
- Runner local (Windows, Python del venv), sin red: el tiempo mide backend y SQLite.

## Resultado local

| Medición | Valor |
| --- | --- |
| Sembrar 500 prendas y 1500 fotos | 0,132 s |
| Primer pedido (frío) | 20,4 ms |
| Siguientes pedidos | 4,7–6,7 ms |
| Promedio de 5 pedidos | 8,8 ms |

La respuesta trae 24 prendas con su primera foto, `pagination.total = 25` y
`has_more = true`. La cantidad de consultas SQL no cambia entre una carpeta de 25
prendas y una de 3: son 6 consultas fijas con `with_photos=1` (sin N+1).

## Pendiente manual

RNF-2 se cumple recién cuando, en el Android real del taller con el Wi-Fi del
local y los datos ya cargados, las primeras 10 miniaturas de una carpeta de 500
prendas se ven en 3 segundos o menos. Esa medición no se puede hacer desde el
entorno de desarrollo.
