# Plan 002 · Stock por variante y talle

> Estado: borrador. Tecnología y decisiones de implementación de la spec 002 (aprobada en `spec.md`).
> Sigue la arquitectura de la spec 001: Flask + SQLite + frontend sin frameworks; la lógica de negocio va en `backend/services/` como funciones puras y las rutas solo orquestan.
>
> **Cambios de campo (09/12/2026):** aprobados con `spec.md` y `docs/design.md`. La 002 **no agrega tareas propias**: RF-33, RF-34 y RF-35 se implementan en **T14 de la spec 001**, porque el modo de talles vive en la prenda y la tabla de stock es el mismo componente. Este plan fija las decisiones que T14 debe respetar (`«Único»`, cambio de modo y migración).
>
> **Cambio de conjuntos (10/12/2026):** aprobado; la 002 **no agrega tareas**. RF-31 se re-verifica en **T20 de la 001**: una prenda que es pieza de un conjunto no se puede mover a una marca de otro tipo hasta quitarla de todos (spec 001, RF-34), y esa comprobación va antes de las condiciones de stock; un conjunto con piezas tampoco se mueve entre tipos y uno vacío sí. El stock del conjunto no cambia: sigue sin filas propias y sin total cuando no tiene piezas propias (RF-3, RF-4; spec 001, RF-68), lo que también se comprueba en T20 y en la regresión de T22. La interfaz y la verificación final quedan en T21 y T22 de la 001.

## Arquitectura

No cambia nada de lo ya construido: se agrega **una tabla** (`stock`), **un servicio puro** (`backend/services/stock.py`) y **un módulo de pantalla** para la tabla de stock. Las rutas nuevas son dos (`PUT` de una celda y `GET` de vista previa de variante) y el resto son extensiones de rutas que ya existen (`GET` de prenda, `PATCH` de prenda, `GET` de carpeta, previews y borrados).

```text
navegador → ruta Flask (app.py) → stock.py (puro) → SQLAlchemy (models.py) → SQLite
```

Estructura que se toca:

```text
backend/
  models.py                 # tabla `stock` (+ import en app.py)
  services/stock.py         # NUEVO: cantidades, totales, estado, total de conjuntos, pérdidas
  services/errors.py        # errores de stock con mensaje en español
  app.py                    # celda de stock, stock en prenda y en resúmenes, previews y rechazo de movimiento
  tests/test_stock.py       # NUEVO: servicio puro
  tests/test_stock_model.py # NUEVO: unicidad y validaciones de la base
  tests/test_stock_api.py   # NUEVO: API de stock, pérdidas y movimiento
  tests/test_performance.py # cota de consultas de la lista (RNF-4)
frontend/
  js/views/garment.js       # tabla de stock en la ficha, etiqueta de estado, total del conjunto
  js/views/folders.js       # etiqueta de estado en cada prenda de la lista
  js/views/home.js          # etiqueta de estado en Inicio
  js/api.js                 # updateStock()
  js/ui.js                  # stockTag(): etiqueta de estado reutilizable
  css/styles.css            # tabla con scroll propio, celdas de 44 px, tonos de estado
```

## Modelo de datos

Una sola tabla nueva; la 002 original **no agregaba ni cambiaba columnas de las tablas de la 001**. El cambio de campo del 09/12/2026 sí agrega **una columna** (`prenda.size_mode`, en T14 de la 001) con una migración idempotente, porque el modo de talles debe persistir (ver «Cambios de campo aprobados»). El resto sigue igual: `create_all` crea `stock` al arrancar y todo lo guardado se conserva (RNF-3).

| Tabla | Campos | Reglas |
| --- | --- | --- |
| `stock` | `id`, `prenda_id` (FK, índice), `variante_id` (FK, nulo, índice), `variante_key` (entero, 0 = sin variante), `talle` (entero), `cantidad` (entero) | único por (`prenda_id`, `variante_key`, `talle`); `cantidad >= 0`; coherencia `variante_key`/`variante_id` |

### La fila «Sin variante»

Se representa con `variante_id = NULL` y **`variante_key = 0`**. La clave `variante_key` es la que entra en el índice único:

```python
class Stock(db.Model):
    __tablename__ = "stock"

    id = db.Column(db.Integer, primary_key=True)
    prenda_id = db.Column(db.Integer, db.ForeignKey("prenda.id"), nullable=False, index=True)
    variante_id = db.Column(db.Integer, db.ForeignKey("variante.id"), nullable=True, index=True)
    # 0 = fila «Sin variante»; si no, el id de la variante. SQLite deja varios NULL
    # en un índice único, así que la unicidad se controla con esta clave y no con variante_id.
    variante_key = db.Column(db.Integer, nullable=False, default=0)
    talle = db.Column(db.Integer, nullable=False)  # el número de talle, no un id de `talle`
    cantidad = db.Column(db.Integer, nullable=False, default=0)

    __table_args__ = (
        db.UniqueConstraint(
            "prenda_id", "variante_key", "talle", name="uq_stock_prenda_variante_talle"
        ),
        db.CheckConstraint("cantidad >= 0", name="ck_stock_cantidad"),
        db.CheckConstraint(
            "(variante_key = 0) = (variante_id IS NULL)", name="ck_stock_variante"
        ),
    )
```

Por qué así:

- **Un índice único solo, para los dos casos.** `UNIQUE (prenda_id, variante_key, talle)` cubre la fila con variante (clave = id) y la fila sin variante (clave = 0). Los ids de `variante` empiezan en 1, así que 0 nunca choca. La alternativa de índice único sobre (`prenda_id`, `variante_id`, `talle`) + índice parcial `WHERE variante_id IS NULL` necesita **dos** índices y **dos** validaciones; esta necesita una y se explica en una frase en la exposición.
- **`variante_id` igual se guarda**, porque la tabla y la API necesitan nombrar la variante; el `CHECK` impide que quede incoherente con la clave (una fila con `variante_id` y clave 0, o al revés, no se puede guardar ni insertando a mano).
- **`talle` guarda el número de talle, no el id de `talle`.** El talle es un valor de la ficha (85, 90, 95) y la fila de stock le pertenece por número; cuando el usuario quita el talle se borran sus filas (RF-28), y si lo vuelve a agregar empieza en 0 (caso límite de la spec). Una FK a `talle` obligaría a cascadas en cada `PATCH` de talles sin aportar nada.
- **`cantidad` en la tabla, siempre entero ≥ 0**, con `CHECK` como respaldo de la validación del servicio (RF-19).

### Cuándo existe la fila «Sin variante»

`stock.should_create_unvariant_row(has_variants, quantity)` → solo `True` si la prenda **no** tiene variantes y la cantidad es **mayor que 0** (RF-2, RF-10: si el stock previo era 0 no se crea). Después de creada:

- se muestra, se edita y suma como una fila más;
- puede quedar en 0 y la fila **no se borra** (RF-2);
- borrar todas las variantes no la toca (RF-2 y el caso límite «se elimina la última variante de una prenda que tenía Sin variante»);
- nunca entra en `len(variants)` ni en los conteos de variantes de la 001;
- una vez que la prenda tiene variantes, la fila solo se puede editar si ya existe; si no existe no se puede crear (`STOCK_NO_UNVARIANT_ROW`), porque la spec la crea únicamente al guardar sin variantes.

**Fila guardada y fila mostrada no son lo mismo:** si la prenda no tiene variantes, la tabla muestra siempre una fila «Sin variante» editable aunque la fila guardada todavía no exista; esa fila se lee como 0 y el `PUT` la persiste recién con el primer guardado mayor que 0 (guardar 0 no la crea). Con variantes, la fila solo se muestra si ya está en `rows` (RF-2).

Las celdas sin fila se leen como 0: el backend no materializa todas las combinaciones (variantes × talles), que serían decenas de filas vacías. El frontend arma la grilla con las filas que hay —más la fila «Sin variante» en 0 cuando la prenda no tiene variantes— y pone 0 en el resto.

### Borrado de stock

El stock se borra **siempre con la prenda**: `_delete_garments` (usado por prenda, marca y carpeta) suma un `DELETE FROM stock WHERE prenda_id IN (...)`, antes de las variantes y los talles. Al borrar una variante se borran sus filas (y el preview las cuenta, RF-27). No hay cascada de base: la bajada es explícita y ordenada, como en la 001.

## Cambios de campo aprobados (09/12/2026): «Único» y modo de talles

Estas decisiones no crean tareas nuevas en la 002: **T14 de la 001** las implementa y esta sección es el contrato que debe cumplir. El modo de talles es de la prenda; el stock solo cambia la forma de nombrar la columna.

### Cómo se representa «Único» en `stock`, sin ambigüedad

**Decisión: `stock.UNIQUE_TALLE = 0`.** La columna «Único» vive en la misma tabla `stock`, con `variante_key` como siempre (0 para «Sin variante», el id de la variante si la hay) y **`talle = 0`**. No se agrega ninguna columna ni tabla.

Por qué no hay ambigüedad:

- Los talles numéricos son enteros **positivos**: `sizes.normalize` rechaza 0 y negativos. Por lo tanto, 0 no puede ser un talle real y solo se interpreta como «Único» cuando `prenda.size_mode = 'unique'`.
- El índice único `(prenda_id, variante_key, talle)` sigue cubriendo los dos casos; una prenda no puede tener a la vez una fila `talle = 0` y un talle numérico 0.
- La fila «Sin variante» sigue siendo `variante_key = 0`, `variante_id = NULL`; «Único» es otra dimensión (el talle), así que una prenda única sin variantes tiene una sola fila `(0, 0)` y una con dos variantes tiene `(id_variante, 0)` por variante.
- La API sigue hablando de `talle` en la celda: `{variant_id: 3 | null, talle: 0, cantidad: 4}`. La ficha agrega `size_mode`, y el cliente sabe que 0 se muestra como «Único».
- `stock.total(rows)` y `stock.state(total)` no cambian: suman todas las filas y usan el mismo umbral 0 / 1–6 / 7+.

Reglas de la celda en modo único (extienden las de T1):

1. Si `size_mode = 'unique'`, solo se acepta `talle = 0`; un número responde `STOCK_UNKNOWN_SIZE`.
2. Si `size_mode = 'numeric'`, solo se acepta un talle de la ficha y `talle = 0` responde `STOCK_UNKNOWN_SIZE`.
3. En una prenda única sin variantes se muestra siempre la fila «Sin variante» en la columna «Único», igual que hoy en numérico; el primer guardado > 0 la persiste y guardar 0 no la crea.
4. En una prenda única con variantes, cada variante tiene su celda en «Único» y «Sin variante» solo se muestra si ya existe, igual que en numérico.
5. La tabla de la ficha muestra **una sola columna** «Único» (`talle = 0`) cuando el modo es único; nunca talles numéricos.

### Cambio de modo y borrado del stock

- **Siempre pide una sola confirmación, incluso con 0 unidades.** `PATCH /api/garments/<id>` con un `size_mode` distinto del actual, sin `?confirm=true`, responde 409 `CONFIRMATION_REQUIRED` con `counts.stock = stock.total(rows)`; incluye la fila «Sin variante» y, en único, la columna 0. Con 0, el aviso informa 0 (RF-34).
- **Al confirmar:** se borran **todas** las filas de `stock` de la prenda (`DELETE ... WHERE prenda_id = :id`), no solo las del talle que se muestra; si el destino es `unique`, se borran también todas las filas de `talle` de la prenda. Después se guarda `size_mode`.
- **No se reinterpreta nada.** Un 90 no equivale a «Único» ni al revés; no se conservan filas ocultas del modo anterior. Volver al modo anterior no recupera talles ni cantidades.
- **Transacción única:** el borrado y el cambio de modo se confirman juntos; si algo falla, no queda una prenda con modo nuevo y stock viejo.
- **Al cambiar de modo la ficha queda sin talles en los dos sentidos** (RF-66): si el `PATCH` trae `talles` junto con el modo nuevo, se ignoran; se cargan después con el editor nuevo.

### Persistencia y migración

- El modo se guarda en **`prenda.size_mode`** (`VARCHAR(10)`, `NOT NULL`, por defecto `numeric`, valores `numeric`/`unique`). No se infiere de las filas de `talle`: una prenda única sin stock y una numérica sin talles se verían iguales.
- `db.create_all()` **no agrega columnas** a una tabla existente. T14 incluye una migración idempotente al arrancar: `PRAGMA table_info(prenda)` y, si falta, `ALTER TABLE prenda ADD COLUMN size_mode VARCHAR(10) NOT NULL DEFAULT 'numeric'`. Las prendas existentes quedan en `numeric`, que es el comportamiento actual, sin perder talles, stock, fotos ni vínculos (RNF-3).
- El `CHECK` de valores válidos se declara en el modelo para bases nuevas y se valida también en el servicio, porque SQLite no permite agregar un `CHECK` con `ALTER TABLE` sin reconstruir la tabla.
- **Riesgo:** si el `ALTER` no puede correr, la app debe fallar al arrancar y no a mitad de una consulta; se prueba con una base del esquema anterior y con dos arranques seguidos.
- **Alternativa descartada:** una tabla `prenda_size_mode` de una fila por prenda evita el `ALTER`, pero agrega una tabla y un join a cada lectura por un solo escalar. Queda como plan B si el usuario prefiere no tocar la tabla `prenda`.

### Impacto en búsqueda, filtros y movimiento

- **Búsqueda (003):** el ítem lleva `size_mode`; `?size=unico` coincide con prendas únicas (propias o de terceros) y un número solo con numéricas que tengan ese talle; los conjuntos no coinciden con ninguno. Las opciones de talle pasan a `[{value, label}]` para incluir «Único» sin mezclar tipos.
- **Movimiento (002 RF-31):** T13 amplía `stock.move_to_third_party_error(kind, total, has_variants)`: a terceros se rechaza si hay stock > 0 **o** variantes; de terceros a propia se rechaza siempre con variantes guardadas (`THIRD_PARTY_VARIANTS`). El modo de talles no agrega una condición nueva: mover dentro de marcas propias conserva talles, modo y stock.
- **Conteos:** el stock de una prenda única se cuenta con `stock.total`, sin distinguir la columna 0; no hay conteos nuevos.

## Servicio puro `backend/services/stock.py` y sus tests

Sin Flask ni SQLAlchemy: recibe números, listas y diccionarios en memoria. Los tests van primero y se escriben en `backend/tests/test_stock.py` (servicio) y `backend/tests/test_stock_model.py` (base).

| Función | Qué hace | Tests |
| --- | --- | --- |
| `normalize_quantity(raw)` | valida y devuelve el entero, o un `Error` en español. Acepta `0` y enteros sin tope; rechaza negativos, decimales (`2,5`, `2.5`), texto, vacío y solo espacios | `test_stock.py`: `0`, `7`, `9999` y `" 12 "` se aceptan; `-1` → `STOCK_NEGATIVE`; `2,5`/`2.5`/`2.0` → `STOCK_DECIMAL`; `"dos"`/`None`/`[]` → `STOCK_NOT_A_NUMBER`; `""`/`"   "` → `STOCK_EMPTY`; `True` se rechaza (RF-14 a RF-19) |
| `total(rows)` | suma las cantidades de una prenda, incluida la fila «Sin variante» si existe (RF-21) | 2 variantes × 3 talles + «Sin variante» = suma esperada; lista vacía = 0 |
| `state(total)` | `"sin_stock"` (0), `"poco_stock"` (1–6) o `"con_stock"` (7+) (RF-22) | 0, 1, 6, 7 y 100 |
| `STATE_LABELS` | etiquetas en español «Sin stock», «Poco stock», «Con stock», «Ficha técnica» (RF-23) | el test comprueba las cuatro etiquetas exactas |
| `summary(total)` | `{"total", "state", "label"}` a partir del total, para que ficha y listas usen una sola cuenta (RF-21, RF-25) | 0 → «Sin stock»; 7 → «Con stock» |
| `UNIQUE_TALLE = 0` | clave de la columna «Único» en `stock.talle`; no es un talle numérico (RF-33) | los talles numéricos son positivos; 0 se acepta solo en modo `unique` |
| `loss_for_mode(rows)` | unidades del modo anterior para el aviso de cambio (RF-34) | suma todas las filas, incluidas «Sin variante» y `talle = 0`; 0 → 0 |
| `set_total(piece_totals)` | mínimo de los totales de las piezas propias, o `None` si no hay ninguna (RF-3) | 8 y 3 → 3; una sola pieza → su total; lista vacía → `None` |
| `variant_rows(rows, variant_id)` / `sizes_rows(rows, sizes)` | filtra filas de una variante o de unos talles, para los conteos de pérdida | filtra sin mezclar «Sin variante» |
| `loss_for_variant(rows, variant_id)` | unidades de una variante, **sin** contar «Sin variante» (RF-27) | 4 en la variante y 9 en «Sin variante» → 4 |
| `loss_for_sizes(rows, sizes)` | unidades de esos talles en todas las variantes + «Sin variante» (RF-28) | dos talles con 3 y 5 → 8 |
| `loss_for_garments(rows, garments)` | unidades que se pierden al borrar prendas; ignora los conjuntos (RF-30) | prenda con 6, archivada con 4 y conjunto → 10 |
| `removed_sizes(current, new)` | talles de la ficha que el `PATCH` quita, para pedir una sola confirmación (RF-28) | quitar 90 y 95 → `[90, 95]`; agregar no pide nada |
| `move_to_third_party_error(kind, total, has_variants=False)` | `Error` si se quiere mover a terceros una prenda con stock > 0 **o** con variantes (RF-31; T13); las carpetas no pasan por acá, porque se rechazan siempre más arriba (ver riesgos) | prenda con 2 → error; con 0 y sin variantes → `None`; con 0 y una variante → error; conjunto → `None` |
| `move_from_third_party_error(kind, stored_variants, target_type)` | `Error` si se quiere mover de terceros a propia una prenda con variantes guardadas (RF-31; T13) | terceros→propia con 1 variante → `THIRD_PARTY_VARIANTS`; con 0 → `None`; destino terceros → `None` |

## API

Reglas transversales: los errores siguen `{"error": {"code", "message"}}` con mensaje en español; los errores nuevos son `STOCK_NEGATIVE`, `STOCK_DECIMAL`, `STOCK_NOT_A_NUMBER`, `STOCK_EMPTY`, `STOCK_ON_SET`, `STOCK_ON_THIRD_PARTY`, `STOCK_UNKNOWN_SIZE`, `STOCK_UNKNOWN_VARIANT`, `STOCK_NO_UNVARIANT_ROW`, `STOCK_TO_THIRD_PARTY` y `CONFIRMATION_REQUIRED` (que ya existe). Ninguna respuesta expone autor ni historial (RF-26).

### Forma del stock en el JSON

La ficha devuelve el detalle completo; las listas, solo el resumen:

```json
"stock": {
  "total": 12,
  "state": "con_stock",
  "label": "Con stock",
  "editable": true,
  "rows": [{ "variant_id": null, "talle": 90, "cantidad": 3 }]
}
```

- **Prenda de marca propia:** `rows` con las filas guardadas, `editable: true` (RF-1). En una prenda de talle único, cada fila trae `talle: 0` y la ficha agrega `size_mode: "unique"`; la UI muestra la columna «Único» (RF-33).
- **Prenda de marca de terceros:** `total: 0`, `state: "ficha_tecnica"`, `label: "Ficha técnica"`, `rows: []`, `editable: false` (RF-1, RF-20).
- **Conjunto con piezas propias en marca propia:** `total` = mínimo calculado, `rows: []`, `editable: false` (RF-3, RF-20).
- **Conjunto vacío, sin piezas propias o en marca de terceros:** `stock: null` (RF-4).
- **Listas (Inicio, carpeta, archivadas):** el mismo objeto **sin** `rows` ni `editable` (`{total, state, label}`), calculado en bloque (ver rendimiento).
- Un conjunto conserva su etiqueta «Conjunto» y, cuando corresponde, agrega la de estado (RF-25).

### Una operación por celda

Se elige **guardar por celda**, no la tabla completa:

- Cada celda es un dato independiente; un guardado de tabla reescribiría celdas que la usuaria no tocó y podría pisar un cambio hecho desde el otro celular, justo lo que RF-12 pide evitar («conservar las demás cantidades»).
- La tabla de la ficha es una grilla de inputs chicos con botones −/+; guardar por celda permite que el botón guarde al instante y que el pedido sea de una fila.
- El costo es que no hay endpoint de importación masiva: no está en la spec.

| Método y ruta | Para |
| --- | --- |
| `GET /api/garments/<id>` *(extendido)* | agrega `stock` con filas, total, estado y si es editable (RF-1, RF-13, RF-20, RF-24) |
| `PUT /api/garments/<id>/stock` | **nuevo**: guarda una celda `{variant_id: 3 \| null, talle: 90, cantidad: 4}` y devuelve la celda y el resumen actualizado (RF-12, RF-14 a RF-19) |
| `GET /api/folders/<id>` *(extendido)* | `stock` en cada prenda de la página (RF-25) |
| `GET /api/archived` *(extendido)* | `stock` en cada prenda archivada |
| `GET /api/garments/<id>/deletion-preview` *(extendido)* | agrega `counts.stock` con el total de unidades (RF-29) |
| `GET /api/brands/<id>/deletion-preview` y `GET /api/folders/<id>/deletion-preview` *(extendidos)* | agregan `counts.stock`: incluye archivadas, excluye conjuntos (RF-30) |
| `GET /api/variants/<id>/deletion-preview` | **nuevo**: `{"counts": {"stock": 4, "photos": 1}}` (RF-27) |
| `DELETE /api/variants/<id>` *(extendido)* | sin `?confirm=true` responde 409 con `counts.stock`; al confirmar borra sus filas de stock (RF-27) |
| `PATCH /api/garments/<id>` *(extendido)* | si `talles` quita talles con stock y no viene `?confirm=true`, responde 409 con `counts.stock` (la suma de todos los talles quitados, una sola confirmación); al confirmar borra esas filas y luego los talles (RF-28). Con `folder_id` de una carpeta de marca de terceros, rechaza si la prenda tiene stock > 0 (RF-31) |
| `POST /api/garments/<id>/archive` / `unarchive` *(sin cambios)* | el stock no se toca (RF-32) |

Reglas de la celda (`PUT`):

1. La prenda tiene que existir y ser de tipo `prenda` → si no, `STOCK_ON_SET`.
2. La marca de la carpeta tiene que ser `propia` → si no, `STOCK_ON_THIRD_PARTY`.
3. El `talle` tiene que estar en la ficha → si no, `STOCK_UNKNOWN_SIZE` (RF-6).
4. La `variante_id`, si viene, tiene que ser de esa prenda → si no, `STOCK_UNKNOWN_VARIANT`.
5. La `cantidad` pasa por `normalize_quantity` → si no es válida, no se guarda nada (RF-19).
6. `variant_id: null` sin variantes: crea la fila «Sin variante» solo si la cantidad es > 0 o la fila ya existe (RF-2). `variant_id: null` con variantes: solo edita una fila existente (RF-10).
7. Guardar 0 se acepta y la fila se queda en 0; nunca se borra una fila por guardar 0 (RF-2, RF-14).
8. Responde `{"cell": {...}, "stock": {total, state, label}}` para que la ficha actualice la etiqueta sin recargar (RF-21).

### Rendimiento de las listas (RNF-4)

Toda la página se resuelve con **dos consultas fijas**, sin importar cuántas prendas haya:

1. `SELECT prenda_id, SUM(cantidad) FROM stock WHERE prenda_id IN (...) GROUP BY prenda_id`.
2. Para los conjuntos de la página, una sola consulta que une `pieza_conjunto` → `prenda` → `carpeta` → `marca` con `LEFT JOIN stock` agrupada por (`conjunto_id`, `pieza_id`): de ahí salen el total de cada pieza, si es de marca propia y el mínimo por conjunto.

El tipo de marca de las prendas normales se toma del `brand` que la ruta de carpeta ya carga (y del snapshot de cada marca en Inicio). `test_performance.py` se actualiza: la cota de consultas sube de 8 a un número fijo (`<= 11`), se sigue exigiendo `big_queries == small_queries` y se agrega el caso de 25 prendas con stock.

## Pantallas del frontend

Sigue `docs/design.md` (390 px, paleta, etiquetas de estado ya definidas, áreas táctiles de 44 px, textos en español).

- **Ficha de prenda de marca propia** (RF-1, RF-6 a RF-13, RF-20, RF-24):
  - Etiqueta de estado junto al nombre, después de «Prenda»/«Conjunto» y «Archivada» (RF-24).
  - Tarjeta **Stock** después de Variantes (orden de `docs/design.md`): cabecera con el total y la etiqueta, y la tabla.
  - Tabla: **filas** = variantes en su orden + la fila «Sin variante» solo si existe (sin variantes se muestra siempre, en 0, aunque todavía no esté guardada, para poder cargar); **columnas** = talles de la ficha de menor a mayor (RF-6). Primera columna fija (nombre de la fila) y el resto con scroll horizontal **dentro de la caja** (`.stock-scroll { overflow-x: auto }`), la página no se mueve.
  - Cada celda: `−`, un `input` de texto con `inputmode="numeric"` (44 px) y `+`. El botón guarda al instante; el input guarda en `change`/`blur`. Sin botón de guardar y sin confirmación (RF-12). La celda vacía o inválida se rechaza y vuelve el último valor guardado, con el mensaje debajo de la tabla (RF-18). Si el guardado falla, se revierte y se avisa (RF-19).
  - Prenda sin talles: aviso «Primero agregá talles en la ficha» y ninguna fila (RF-7).
  - No se muestran campos de stock en conjuntos ni en prendas de terceros (RF-20).
- **Ficha de prenda de terceros:** etiqueta «Ficha técnica», sin tarjeta de stock (RF-1).
- **Ficha de conjunto:** etiqueta de estado calculada y una fila de detalle «Stock calculado» con «Se pueden armar N conjuntos completos»; sin tabla (RF-3, RF-5, RF-20). Sin total cuando `stock` es `null` (RF-4).
- **Inicio y carpeta** (RF-25): la etiqueta de estado va dentro del texto de la fila, debajo de la ruta, para no apretar el nombre; el resumen de la carpeta ya trae el `stock` en bloque.
- **Variantes** (RF-27): el aviso de borrar una variante suma las unidades de esa variante.
- **Talles** (RF-28): el aviso de la hoja de edición informa la suma de todos los talles con stock que se quitan, una sola vez.
- **Borrar prenda, marca y carpeta** (RF-29, RF-30): los avisos existentes suman «N unidades de stock».

`ui.stockTag(stock)` devuelve la etiqueta reutilizable (tono `stock-ok` / `stock-low` / `stock-none` / `tecnica` según `state`) o `null` cuando `stock` es `null`; así la ficha y las listas no pueden decir cosas distintas.

## Estrategia de tests

- **Primero el test en rojo**, de servicio o de API, y se comprueba que falla por la razón correcta. Ninguna tarea se cierra con `pytest` en rojo.
- `test_stock.py` (puro, sin base): validación, totales, estados, mínimo de conjuntos y conteos de pérdida, con los casos límite de la spec (0, 1, 6, 7, 9999, decimales con coma y con punto, vacío, talles quitados, prenda archivada).
- `test_stock_model.py` (base temporal): el único por (`prenda_id`, `variante_key`, `talle`) rechaza un duplicado en «Sin variante» sin rechazar la combinación equivalente con variante; los `CHECK` rechazan cantidad negativa e incoherencia de `variante_id`/`variante_key`; arrancar la app sobre una base con datos no pierde nada y deja la tabla `stock` vacía (RNF-3).
- `test_stock_api.py`: la celda y sus rechazos, la fila «Sin variante» (creación, 0, supervivencia al borrado de variantes), talles agregados en 0, variantes nuevas en 0, renombrar variante y archivar conservan, etiquetas y `stock: null` de conjuntos, totales de conjuntos y pérdidas. El rechazo de una carpeta entre marcas no lleva test nuevo acá: se cubre en `test_folders_api.py` con `FOLDER_OTHER_BRAND` para una carpeta con stock en su subárbol y con todo en 0 (regla de la 001, sin código nuevo).
- `test_performance.py`: cota de consultas de la lista con y sin stock.
- **Prueba manual a 390 px** (Chrome DevTools MCP, `emulate({viewport: "390x844x3,mobile,touch"})`): tabla con scroll propio, celdas de 44 px, etiquetas en ficha e Inicio.
- **Etiquetas y ausencia de historial** (RF-23, RF-26) son prueba manual.

## Riesgos y decisiones de implementación

- **Datos existentes sin stock.** La tabla `stock` no requiere migración: al arrancar, `create_all` la crea y las prendas existentes quedan con total 0 y «Sin stock». El único cambio de esquema de este lote es `prenda.size_mode` (T14 de la 001), con `ALTER TABLE` idempotente y prueba sobre una base del esquema anterior. Riesgo residual: si en algún momento hubo una tabla `stock` de prueba con otro esquema, la base local de desarrollo se borra (`backend/taller.db`, RNF-3 cubre las bases reales). El test de reinicio de `test_performance.py` se extiende con stock y modo de talles para probarlo.
- **Unicidad con `NULL`.** Resuelta con `variante_key` (0 = sin variante) más un `CHECK` de coherencia; queda un solo índice único y se prueba en la base, no solo en el servicio.
- **Rendimiento de listas con 500 prendas.** Dos consultas fijas por página y ninguna por prenda; la cota del test sube de 8 a 11 y sigue siendo independiente del total. Inicio usa la búsqueda global de la 003 (8 consultas fijas, sin N+1) y el estado sale de ese mismo snapshot.
- **Borrado de talles con stock.** El `PATCH` de talles reemplaza todas las filas de `talle`; si no se borrara el stock de los talles quitados quedarían filas invisibles que igual suman al total. Se diffean los talles viejos y nuevos en el servicio (`removed_sizes`), se pide una sola confirmación con la suma y se borran las filas en la misma transacción. Los otros caminos que borran talles (prenda, marca, carpeta) borran stock junto con la prenda.
- **Cambio de marca por movimiento de prenda.** Se mira la marca de la carpeta destino y la actual: a `terceros` se rechaza si la prenda tiene stock total > 0 **o** variantes; de `terceros` a `propia` se rechaza siempre mientras tenga variantes guardadas, aunque la app las ignore (T13). Con stock 0 y sin variantes se permite, y dentro de propias se conserva todo. Un conjunto se puede mover siempre (no tiene stock propio). Solo se aplica a prendas y conjuntos: las carpetas no se mueven entre marcas (siguiente punto).
- **Mover carpetas a otra marca: no hay nada nuevo que hacer.** `PATCH /api/folders/<id>` ya devuelve `FOLDER_OTHER_BRAND` cuando el destino es de otra marca, porque el árbol vive dentro de una marca (spec 001, RF-5 y RF-11): una carpeta **nunca** cambia de marca, con o sin stock, no existe el caso «carpeta con todo en 0 se mueve». La 002 lo documenta y lo cubre con un test de regresión en `test_folders_api.py` (carpeta con stock en su subárbol y con todo en 0: las dos veces `FOLDER_OTHER_BRAND`), sin código ni error nuevo. Habilitar el movimiento entre marcas sería un cambio de la 001, fuera de esta spec.
- **Sin historial ni autor** (RF-26): ninguna tabla nueva guarda quién ni cuándo; el stock es el último valor guardado.
- **Dos celulares a la vez:** gana el último guardado, celda por celda; la concurrencia real queda fuera de alcance (spec posterior).
- **Ficha con muchas variantes y talles.** Una prenda con 20 variantes × 8 talles son 160 celdas de 3 controles; el peso es del DOM, no de la red. La tabla scrollea sola y no lleva fotos; si a 390 px se siente lenta, la medida siguiente es dibujar solo la primera columna fija con celdas más compactas (no está en la spec; se decide con la prueba manual).

## Fuera de alcance

- Chips de filtro por stock y búsqueda (spec 003), insumos y notas (spec 004), instalación PWA (spec 006); dos celulares a la vez queda fuera de alcance (spec posterior).
- Historial de stock, stock mínimo, reservas, costos y códigos de barras: la spec los deja fuera.
- Guardado de la tabla completa, importación o exportación de cantidades.

## Dependencia nueva

- **Ninguna.** Todo se resuelve con Flask, SQLAlchemy/SQLite y JS puro; no hay framework, build ni paquete nuevo.
