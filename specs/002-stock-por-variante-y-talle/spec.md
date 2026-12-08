# Spec 002 · Stock por variante y talle

> Estado: APROBADA. Describe el qué y el porqué; no nombra tecnología (eso va en `plan.md`).

## Contexto y objetivo

Las fichas de la spec 001 dicen cómo es cada prenda, pero no cuántas hay. Hoy las cantidades se cuentan a mano o quedan anotadas en papeles, y saber si un talle está agotado lleva tiempo. Esta spec agrega el **stock** a las prendas de las marcas propias: una cantidad por talle y, si la prenda tiene variantes, por variante, que se carga desde la ficha, y un **estado** —«Sin stock», «Poco stock» o «Con stock»— que se ve tanto en la ficha como en las listas. Las marcas de terceros no llevan stock: solo tienen ficha técnica. Un conjunto tampoco tiene stock propio: cuando está en una marca propia y tiene piezas de marca propia, muestra cuántos conjuntos completos se pueden armar con su stock.

El stock es un dato que cuesta cargar, así que toda baja por borrado avisa antes cuánto se va a perder. Cambiar una cantidad —incluido dejarla en 0— es una corrección y se guarda sin confirmación; el campo vacío no se interpreta como 0: se rechaza y se pide escribir el número.

## Usuarios / actores

- **Usuaria del taller:** quien carga y consulta el stock, desde un celular Android, dentro del taller.
- Son las dos personas del taller, con el mismo nivel de acceso.
- Esta spec asume un solo dispositivo a la vez: no contempla que dos personas editen el mismo stock al mismo tiempo. El uso compartido entre dos celulares se trata en la spec 005.

## Historias de usuario

- Como usuaria, quiero anotar cuántas unidades tengo de cada prenda por color o estampa y por talle, para saber qué hay sin contar a mano.
- Como usuaria, quiero ver de un vistazo si una prenda está agotada, por agotarse o disponible, para decidir sin abrir cada ficha.
- Como usuaria, quiero que el estado se vea también en las listas de Inicio y de las carpetas, para revisar el taller de corrido.
- Como usuaria, quiero que un conjunto me diga cuántos completos puedo armar con las piezas que tengo, sin cargarle stock aparte.
- Como usuaria, quiero que la app me avise cuánto stock se pierde antes de borrar algo, para no borrar por error.
- Como usuaria, quiero que archivar una prenda no me borre el stock, para recuperarlo tal cual cuando la vuelva a usar.

## Requisitos funcionales (EARS)

Cada requisito indica su tipo: **ubicuo** (vale siempre), **evento** (se dispara cuando pasa algo), **estado** (vale mientras dura una condición), **error** (situación no deseada) u **opcional** (función que puede no estar).

### Alcance del stock

- RF-1 (ubicuo): EL SISTEMA llevará stock solo en las prendas de tipo prenda que estén en una marca de tipo propia; una prenda de una marca de terceros no tendrá stock editable, no mostrará cantidades y su ficha mostrará la etiqueta «Ficha técnica».
- RF-2 (ubicuo): EL SISTEMA registrará el stock como una cantidad entera mayor o igual a 0 por prenda, por talle (siempre uno de los talles de la ficha) y, si la prenda tiene variantes, por variante. La fila «Sin variante» **guardada** se crea la primera vez que se guarda una cantidad mayor que 0 sin variantes; desde ahí se ve, se edita y cuenta como una fila más, puede quedar en 0, sobrevive al borrado de todas las variantes y no es una variante ni entra en los conteos de variantes de la spec 001. La fila guardada no es lo mismo que la fila mostrada: cuando la prenda no tiene variantes, la tabla de stock de la ficha muestra una fila editable «Sin variante» aunque todavía no exista la fila guardada, y esa fila se lee como 0 hasta el primer guardado de una cantidad mayor que 0, que la persiste; guardar 0 no la crea. Cuando la prenda ya tiene variantes, la fila «Sin variante» solo se muestra si ya fue guardada.
- RF-3 (ubicuo): EL SISTEMA no dará stock propio ni editable a un conjunto. Un conjunto en una marca propia con al menos una pieza de marca propia mostrará el total calculado como el mínimo de los totales de sus piezas propias; las piezas de marcas de terceros no entrarán en la cuenta y, en cualquier otro caso (sin piezas propias, en una marca de terceros o vacío), no mostrará total.
- RF-4 (ubicuo): EL SISTEMA no mostrará estado de stock en un conjunto sin piezas de marca propia, ni en un conjunto vacío, ni en un conjunto que esté en una marca de terceros.
- RF-5 (evento): CUANDO el usuario abra un conjunto de una marca propia con al menos una pieza de marca propia, EL SISTEMA mostrará su total calculado y la etiqueta de estado que le corresponde según RF-22; las piezas archivadas seguirán contando y se verán marcadas como archivadas.

### Talles y variantes en la tabla de stock

- RF-6 (ubicuo): EL SISTEMA mostrará en la tabla de stock solo los talles ya cargados en la ficha de la prenda, de menor a mayor, y no permitirá cargar cantidades en un talle que la ficha no tenga.
- RF-7 (evento): CUANDO el usuario abra la tabla de stock de una prenda sin talles, EL SISTEMA le avisará que primero debe agregar talles a la ficha y no mostrará filas para cargar cantidades.
- RF-8 (evento): CUANDO el usuario agregue un talle nuevo a la ficha, EL SISTEMA lo mostrará en la tabla de stock con cantidad 0 en cada variante que ya exista y en la fila «Sin variante» si existe.
- RF-9 (evento): CUANDO el usuario cargue stock en una prenda sin variantes, EL SISTEMA lo guardará por talle directamente, sin variante.
- RF-10 (evento): CUANDO el usuario agregue la primera variante a una prenda que ya tenía stock por talle, EL SISTEMA conservará ese stock en una fila «Sin variante» y creará las filas de la variante nueva en 0, sin perder ni reinterpretar ninguna cantidad.
- RF-11 (evento): CUANDO el usuario agregue una variante a una prenda que ya tiene otras, EL SISTEMA la mostrará en la tabla de stock con cantidad 0 en cada talle.

### Edición y validación

- RF-12 (evento): CUANDO el usuario edite una cantidad de stock desde la ficha, EL SISTEMA guardará el valor —también 0— sin pedir confirmación y conservará las demás cantidades, la ficha, las fotos, las variantes y los vínculos con conjuntos.
- RF-13 (evento): CUANDO el usuario vuelva a abrir la ficha, EL SISTEMA mostrará las cantidades de stock tal como quedaron guardadas.
- RF-14 (ubicuo): EL SISTEMA aceptará 0 como cantidad válida de stock.
- RF-15 (error): SI el usuario intenta guardar una cantidad negativa, ENTONCES EL SISTEMA rechazará la operación e informará que el stock no puede ser negativo.
- RF-16 (error): SI el usuario intenta guardar una cantidad con decimales, ENTONCES EL SISTEMA rechazará la operación e informará que el stock debe ser un número entero.
- RF-17 (error): SI el usuario intenta guardar un valor que no es un número, ENTONCES EL SISTEMA rechazará la operación e informará que debe escribir un número entero.
- RF-18 (error): SI el usuario intenta guardar una fila de stock con el campo vacío o con solo espacios, ENTONCES EL SISTEMA rechazará la operación e informará que debe escribir un número entero.
- RF-19 (ubicuo): EL SISTEMA no guardará cantidades negativas, decimales ni valores no numéricos: la cantidad de stock es siempre un número entero de 0 en adelante, sin un máximo.
- RF-20 (ubicuo): EL SISTEMA no ofrecerá campos editables de stock en un conjunto ni en una prenda de marca de terceros: en una marca de terceros no se mostrará tabla de stock, y en un conjunto se mostrará solo el total calculado cuando corresponda (RF-3), sin filas ni campos editables.

### Total y estado

- RF-21 (ubicuo): EL SISTEMA calculará el total de stock de una prenda como la suma de todas sus cantidades (todas las combinaciones de variante y talle, incluida la fila «Sin variante» si existe), con la misma cuenta en la ficha y en las listas.
- RF-22 (ubicuo): EL SISTEMA asignará el estado de stock a partir del total: 0 es «Sin stock», de 1 a 6 es «Poco stock» y 7 o más es «Con stock».
- RF-23 (ubicuo): EL SISTEMA usará las etiquetas en español «Sin stock», «Poco stock», «Con stock» y «Ficha técnica», y el estado siempre llevará texto además del color.
- RF-24 (evento): CUANDO el usuario abra la ficha de una prenda de tipo prenda de marca propia, EL SISTEMA mostrará su etiqueta de estado junto al nombre; un conjunto se rige por RF-5.
- RF-25 (evento): CUANDO el usuario abra una lista de prendas (Inicio o una carpeta), EL SISTEMA mostrará la misma etiqueta de estado que en la ficha: «Con stock», «Poco stock» o «Sin stock» en las prendas de marcas propias, «Ficha técnica» en las de terceros y, en un conjunto de marca propia con al menos una pieza de marca propia, la etiqueta que corresponde a su total calculado; un conjunto sin piezas propias, vacío o en una marca de terceros no mostrará etiqueta de stock.
- RF-26 (ubicuo): EL SISTEMA no mostrará un historial de cambios de stock ni quién modificó una cantidad.

### Pérdida de stock y confirmaciones

- RF-27 (evento): CUANDO el usuario pida eliminar una variante que tiene stock, EL SISTEMA pedirá confirmación e informará cuántas unidades de esa variante se eliminan (sin contar la fila «Sin variante»), además de lo que ya avisa la spec 001 para una variante (RF-30).
- RF-28 (evento): CUANDO el usuario quite de la ficha un talle que tiene stock, EL SISTEMA pedirá confirmación e informará cuántas unidades se eliminan: las de ese talle en todas las variantes más las de la fila «Sin variante» si existe; si en la misma edición se quitan varios talles con stock, pedirá una sola confirmación que informe la suma de las unidades de todos esos talles, y si el talle o los talles quitados no tienen stock, no pedirá confirmación.
- RF-29 (evento): CUANDO el usuario pida eliminar una prenda que tiene stock, EL SISTEMA pedirá confirmación e informará cuántas unidades se eliminan (el total de RF-21), además de las variantes y las fotos que ya informa la spec 001 (RF-35).
- RF-30 (evento): CUANDO el usuario pida eliminar una marca o una carpeta con prendas que tienen stock, EL SISTEMA pedirá confirmación e informará el total de unidades de stock que se eliminan, incluidas las de las prendas archivadas con stock y sin contar unidades propias de conjuntos, además de las carpetas, prendas, variantes y fotos que ya informa la spec 001 (RF-4, RF-14).
- RF-31 (error): SI el usuario intenta mover a una marca de terceros una prenda de tipo prenda cuyo stock total es mayor que 0, ENTONCES EL SISTEMA rechazará la operación e informará que primero debe dejar el stock en 0; una prenda cuyo stock está todo en 0 se puede mover. SI el usuario intenta mover una carpeta a otra marca, ENTONCES EL SISTEMA rechazará la operación siempre, tenga stock o no el subárbol de la carpeta, incluido el caso de todas las filas en 0, porque el árbol de carpetas vive dentro de una marca y una carpeta nunca cambia de marca (spec 001, RF-5 y RF-11); no hay un caso en que una carpeta con todo el stock en 0 se mueva a otra marca. Mover una prenda dentro de marcas propias conserva todo el stock.
- RF-32 (evento): CUANDO el usuario archive una prenda con stock, EL SISTEMA conservará todas sus cantidades y, al desarchivarla, las mostrará igual que antes.

## Requisitos no funcionales

- RNF-1: EL SISTEMA se podrá usar con comodidad en la pantalla de un celular Android de 390 píxeles de ancho, sin desplazamiento de costado en la página, con botones, celdas y campos de al menos 44 píxeles de área táctil; la tabla de stock se desplazará de costado solo dentro de su propia caja.
- RNF-2: Todos los textos de la interfaz estarán en español.
- RNF-3: EL SISTEMA no perderá el stock ya guardado cuando se actualice la aplicación; se prueba actualizando con prendas que tienen cantidades, variantes y talles, y verificando que todo sigue igual.
- RNF-4: Calcular el estado de cada prenda en las listas no degradará el rendimiento exigido por RNF-2 de la spec 001 (500 prendas con fotos y las primeras 10 miniaturas en 3 segundos o menos).

## Casos límite

- Prenda de marca propia sin talles: la tabla de stock avisa que primero hay que agregar talles y no muestra filas; el estado es «Sin stock».
- Prenda con talles pero sin stock cargado: todas las cantidades en 0 y estado «Sin stock».
- Prenda sin variantes y sin fila guardada «Sin variante»: la tabla de stock muestra la fila editable «Sin variante» en 0; guardar 0 no crea la fila guardada, y guardar una cantidad mayor que 0 la crea y la persiste. Con variantes ya cargadas y sin fila guardada «Sin variante», la fila no se muestra.
- Total exactamente 0 («Sin stock»), 1 y 6 («Poco stock») y 7 («Con stock»).
- Cantidad guardada como 0; intento de guardar −1, 2,5 o 2.5 (decimal) y «dos» (se rechazan con su mensaje).
- Campo de cantidad vacío o con solo espacios: se rechaza y se pide escribir un número entero; para dejar la fila en 0 hay que escribir 0.
- Cantidad grande (por ejemplo, 9999): se acepta y se muestra completa; 9999 es solo un ejemplo, no hay un máximo.
- Prenda sin variantes con stock por talle y luego primera variante agregada: el stock anterior queda en «Sin variante» y la variante nueva empieza en 0.
- Primera variante de una prenda que no tenía fila «Sin variante» o cuyo stock era 0: la variante nueva aparece en 0 en todos los talles y no se crea una fila «Sin variante» vacía.
- Prenda con varias variantes: el total suma todas las combinaciones y, si existe, la fila «Sin variante».
- Se agrega un talle a una prenda que ya tiene variantes: aparece en 0 en cada variante y en la fila «Sin variante» si existe.
- Se elimina la última variante de una prenda que tenía «Sin variante»: la fila y su stock siguen existiendo.
- Se elimina la última variante de una prenda que nunca tuvo «Sin variante»: la prenda queda sin variantes y sin filas de stock.
- Renombrar una variante con stock: las cantidades siguen igual.
- Se pide eliminar una variante con 4 unidades: el aviso informa 4 unidades de esa variante (sin contar «Sin variante») y la variante solo se borra al confirmar.
- Se quita de la ficha un talle con stock en varias variantes: el aviso informa las unidades de ese talle en todas las variantes y en «Sin variante» si existe.
- Se quita un talle cuyo stock está solo en «Sin variante»: el aviso informa esas unidades.
- Un talle quitado y vuelto a agregar a la ficha aparece en 0, sin recuperar las cantidades anteriores.
- Se elimina una prenda con stock: el aviso informa el total de unidades de la prenda.
- Se elimina una marca o una carpeta con prendas con stock, incluidas prendas archivadas: el aviso informa el total de unidades; los conjuntos no suman unidades propias.
- Se mueve a una marca de terceros una prenda de tipo prenda con stock mayor que 0 (se rechaza) y una con todo el stock en 0 (se permite).
- Se intenta mover una carpeta a otra marca: se rechaza con stock en su subárbol (sin importar el total) y se rechaza igual con todas las filas en 0, porque una carpeta nunca cambia de marca.
- Se mueve una prenda con stock dentro de marcas propias: conserva todas las cantidades.
- Se intenta mover a una marca de terceros una prenda que es pieza de un conjunto con stock mayor que 0: además de rechazarse, el conjunto no cambia. Si su stock está en 0 el movimiento se permite: la pieza deja de ser de marca propia y el conjunto puede cambiar su total calculado o quedarse sin estado de stock (RF-3, RF-4).
- Archivar una prenda con stock y desarchivarla: las cantidades son las mismas.
- Conjunto con piezas propias de distintos totales: el total es el mínimo (por ejemplo, piezas con 8 y 3 dan 3).
- Conjunto de una sola pieza propia: el total es el de esa pieza.
- Conjunto con una pieza propia en 0: el total es 0 y la etiqueta «Sin stock».
- Conjunto con un total calculado de 4 («Poco stock») y de 7 («Con stock»): usa el mismo umbral de RF-22.
- Conjunto con una única pieza propia sin talles ni stock: el total es 0 y la etiqueta «Sin stock».
- Conjunto cuyas piezas son todas de marcas de terceros: no muestra total ni estado de stock.
- Conjunto vacío o conjunto en una marca de terceros: no muestra total ni estado de stock.
- Conjunto con una pieza archivada que tiene stock: la pieza cuenta para el total y se ve marcada como archivada.
- Eliminar un conjunto: no toca el stock de sus piezas.
- Prenda con muchos talles y variantes: la tabla de stock se desplaza de costado dentro de su caja y la página no se mueve.
- Intento de cargar stock en un talle que no está en la ficha: no se ofrece y se rechaza.

## Relación con la spec 001

- **Extiende RF-58 (talles):** los talles siguen siendo de la prenda, opcionales, enteros positivos, sin repetir y de menor a mayor; esta spec define que son los únicos talles de la tabla de stock y que cada uno puede llevar una cantidad por variante y, si existe, en la fila «Sin variante».
- **Precisa RF-38 (conjunto):** el conjunto sigue sin talles, sin variantes y sin stock propio ni editable, pero muestra un total calculado de sus piezas propias cuando está en una marca propia y tiene al menos una (RF-3, RF-4, RF-5). La ficha del conjunto no gana campos nuevos: solo el total calculado y su etiqueta de estado.
- **Extiende RF-52 (pieza archivada):** una pieza archivada se sigue viendo marcada dentro del conjunto y, además, su stock cuenta para el total calculado (RF-5).
- **Extiende RF-35 (eliminar prenda):** el aviso de borrado suma la cantidad de unidades de stock (RF-29), sin cambiar lo que ya informa de variantes y fotos.
- **Extiende RF-4 y RF-14 (eliminar marca o carpeta):** el aviso suma el total de unidades de stock, incluidas las de las prendas archivadas y sin unidades propias de conjuntos (RF-30), sin cambiar los conteos ya definidos.
- **Extiende RF-30 (eliminar variante):** el aviso suma las unidades de esa variante, sin contar «Sin variante» (RF-27).
- **Extiende RF-33 (vaciar campos de la ficha):** quitar un talle con stock ya no es silencioso: pide confirmación e informa cuánto se pierde (RF-28); un talle sin stock se quita sin confirmación.
- **Respeta RF-1:** el tipo de marca se fija al crear y no se cambia; además, las marcas de terceros no llevan stock, así que mover una prenda con stock lo ocultaría sin aviso y se rechaza hasta dejarlo en 0 (RF-31).
- **Respeta RF-5 y RF-11:** el árbol de carpetas vive dentro de una marca, así que una carpeta nunca cambia de marca y moverla a otra se rechaza siempre, con o sin stock (RF-31).
- **Respeta RF-50 y RF-51:** archivar no borra ni cambia el stock (RF-32), y una prenda archivada conserva su estado.
- **Respeta RF-59:** no hay historial de movimientos de stock ni autor de los cambios (RF-26).
- No cambia el modelo de una prenda por carpeta, el archivo, las fotos ni los conjuntos.

## Fuera de alcance

- Los chips de filtro por stock (Todas, Con stock, Poco, Sin stock) y la búsqueda: spec 003.
- Insumos y notas con fotos: spec 004.
- Instalación como app, uso compartido entre dos celulares y edición simultánea del stock por dos personas: spec 005.
- Historial o bitácora de movimientos de stock, con fecha y autor.
- Reservas o stock comprometido para pedidos.
- Stock mínimo por prenda y alertas automáticas de reposición.
- Costos, precios y valorización del stock.
- Códigos de barras, lectores o conteos por escaneo.
- Stock en marcas de terceros o en conjuntos como cantidad propia.

## Criterios de finalización

- [ ] Una prenda de marca propia muestra la tabla de stock con sus talles de menor a mayor, y una de marca de terceros muestra «Ficha técnica» sin cantidades, sin tabla y sin campos de edición.
- [ ] Una prenda sin talles avisa que primero hay que agregarlos, no muestra filas para cargar cantidades y su estado es «Sin stock».
- [ ] Cada cantidad se guarda por talle de la ficha y, si la prenda tiene variantes, por variante; la fila «Sin variante» existe solo si se guardó una cantidad mayor que 0 sin variantes, se ve, se edita y cuenta, y sobrevive al borrado de todas las variantes.
- [ ] Guardar 0 se acepta; −1, 2,5, «dos» y el campo vacío o con solo espacios se rechazan con un mensaje que explica el motivo, y el campo vacío pide escribir un número entero.
- [ ] Agregar un talle a una prenda con variantes lo muestra en 0 en cada variante y en «Sin variante» si existe; un talle que no está en la ficha no se puede cargar.
- [ ] Agregar una variante a una prenda que ya tiene otras la muestra en 0 en todos los talles.
- [ ] Reabrir la ficha muestra las cantidades tal como quedaron, y después de un valor inválido sigue el último entero válido.
- [ ] El total de una prenda suma todas sus combinaciones y la etiqueta es «Sin stock» con 0, «Poco stock» de 1 a 6 y «Con stock» desde 7; la misma cuenta se usa en la ficha y en las listas.
- [ ] La misma etiqueta de estado se ve en la ficha y en las listas de Inicio y de carpeta.
- [ ] Una prenda sin variantes carga stock por talle, y al agregar la primera variante el stock anterior sigue en «Sin variante» y la variante nueva empieza en 0.
- [ ] El total de un conjunto es el mínimo de los totales de sus piezas propias y usa el mismo umbral de 0 / 1–6 / 7+; un conjunto de una sola pieza da el total de esa pieza; las piezas de terceros no suman y las archivadas cuentan y se ven marcadas.
- [ ] Un conjunto sin piezas propias, vacío o en una marca de terceros no muestra total ni estado de stock.
- [ ] Eliminar una variante con stock, quitar un talle con stock, eliminar una prenda con stock y eliminar una marca o carpeta con stock piden confirmación e informan cuántas unidades se pierden; editar una cantidad, incluso a 0, se guarda sin confirmación.
- [ ] Mover a una marca de terceros una prenda con stock se rechaza hasta que el stock esté en 0, mientras que mover una carpeta a otra marca se rechaza siempre, con o sin stock; mover dentro de marcas propias conserva el stock.
- [ ] Archivar y desarchivar una prenda conserva sus cantidades.
- [ ] Ninguna pantalla muestra historial de stock ni autor de un cambio.
- [ ] En la vista de 390 píxeles la página no se desplaza de costado, la tabla de stock se desplaza solo dentro de su caja y los botones, las celdas y los campos miden al menos 44 píxeles de área táctil.
- [ ] Todos los textos de la interfaz están en español.
- [ ] Actualizar la app con stock cargado conserva las cantidades, las variantes y los talles.
- [ ] La tabla de trazabilidad está completa: cada RF y RNF tiene su test o su prueba manual.
- [ ] No quedan dudas abiertas.

La tabla de trazabilidad es la cobertura completa de cada RF y RNF; esta lista es el resumen de aceptación. RF-23 y RF-26 se verifican a mano, no con un test.

### Trazabilidad RF → test o prueba manual

| RF | Verificación |
| --- | --- |
| RF-1 | Test: prenda de marca propia acepta stock; prenda de marca de terceros no muestra tabla de stock y su ficha muestra «Ficha técnica» sin cantidades ni edición. |
| RF-2 | Test: guardar stock en una prenda con dos variantes y dos talles deja una cantidad por cada combinación; guardar sin variantes crea la fila «Sin variante», que se edita, cuenta y sigue después de borrar todas las variantes. Además: una prenda sin variantes y sin fila guardada muestra la fila editable «Sin variante» en 0; guardar 0 no crea la fila guardada; guardar una cantidad mayor que 0 la crea y la persiste; una prenda con variantes no muestra la fila «Sin variante» si no existe. |
| RF-3 | Test: conjunto de marca propia con piezas propias de totales 8 y 3 muestra 3; una pieza de terceros no cambia el total; un conjunto sin piezas propias, vacío o en marca de terceros no muestra total. |
| RF-4 | Test: conjunto sin piezas propias, conjunto vacío y conjunto en una marca de terceros no muestran estado de stock. |
| RF-5 | Test: conjunto con una pieza propia archivada de 5 unidades y otra de 8 muestra 5 y la pieza archivada marcada. |
| RF-6 | Test: la tabla muestra 85, 90 y 95 de menor a mayor; un talle que no está en la ficha no se puede cargar. |
| RF-7 | Test: prenda sin talles muestra el aviso de agregar talles, ninguna fila de stock y el estado «Sin stock». |
| RF-8 | Test: agregar un talle a una prenda con dos variantes lo muestra con 0 en ambas y en «Sin variante» si existe. |
| RF-9 | Test: prenda sin variantes guarda stock por talle y lo recupera al reabrir. |
| RF-10 | Test: prenda sin variantes con 3 en el talle 90; al agregar «Rojo» el 3 sigue en «Sin variante» y «Rojo» aparece en 0; si el stock previo era 0, no se crea «Sin variante». |
| RF-11 | Test: agregar una segunda variante a una prenda con stock la muestra en 0 en todos los talles. |
| RF-12 | Test: editar una cantidad, incluso a 0, conserva las demás, las fotos, las variantes y los conjuntos de la prenda, y no pide confirmación. |
| RF-13 | Test: editar y reabrir la ficha muestra las cantidades guardadas. |
| RF-14 | Test: guardar 0 se acepta y deja la cantidad en 0. |
| RF-15 | Test: guardar −1 → error con el mensaje de que no puede ser negativo. |
| RF-16 | Test: guardar 2,5 y 2.5 → error con el mensaje de que debe ser entero. |
| RF-17 | Test: guardar «dos» → error con el mensaje de que debe escribir un número entero. |
| RF-18 | Test: guardar el campo vacío o con solo espacios → error que pide un número entero y la cantidad anterior no cambia; escribir 0 se guarda. |
| RF-19 | Test: después de cada intento inválido (negativo, decimal, texto, campo vacío), la cantidad guardada sigue siendo el último entero válido; no queda ningún negativo ni decimal y no hay tope de cantidad. |
| RF-20 | Test: la ficha de un conjunto no tiene filas ni campos editables y solo muestra el total calculado; la de una prenda de terceros no muestra tabla de stock. |
| RF-21 | Test: dos variantes por tres talles más la fila «Sin variante», con cantidades conocidas, dan la suma esperada; la ficha y la lista muestran el mismo total. |
| RF-22 | Test: totales 0, 1, 6, 7 y 100 dan «Sin stock», «Poco stock», «Poco stock», «Con stock» y «Con stock». |
| RF-23 | Manual: las cuatro etiquetas se muestran con su texto en español y el estado nunca depende solo del color. |
| RF-24 | Test: la ficha de una prenda de tipo prenda de marca propia muestra la etiqueta junto al nombre; un conjunto se rige por RF-5. |
| RF-25 | Test: Inicio y una carpeta muestran la misma etiqueta que la ficha en una prenda propia, una de terceros y un conjunto con piezas propias; un conjunto sin piezas propias, vacío o de terceros no muestra etiqueta de stock. Manual: revisar a 390 px. |
| RF-26 | Manual: ninguna pantalla muestra historial de stock ni autor de un cambio. |
| RF-27 | Test: eliminar una variante con 4 unidades informa 4 y no borra hasta confirmar; la fila «Sin variante» no suma a ese conteo. |
| RF-28 | Test: quitar un talle con stock en dos variantes y en «Sin variante» informa la suma de todas esas unidades y no lo quita hasta confirmar. |
| RF-29 | Test: el aviso de borrar una prenda con stock informa el total de unidades (RF-21), además de los conteos de variantes y fotos. |
| RF-30 | Test: el aviso de borrar una marca y una carpeta informa el total de unidades, incluidas las de prendas archivadas y sin unidades propias de conjuntos, además de los conteos de la spec 001. |
| RF-31 | Test: mover a una marca de terceros una prenda de tipo prenda con 2 unidades → error; con 0 se mueve; mover una carpeta a otra marca se rechaza con `FOLDER_OTHER_BRAND` con stock en su subárbol y también con todas las filas en 0 (test de regresión de la regla que ya existe en la spec 001); mover dentro de marcas propias conserva el stock. |
| RF-32 | Test: archivar una prenda con stock y desarchivarla conserva las cantidades y la etiqueta. |
| RNF-1 | Manual: revisar la ficha con varios talles y variantes a 390 px; la página no se desplaza de costado, la tabla sí dentro de su caja y los botones, celdas y campos miden al menos 44 px. |
| RNF-2 | Manual: recorrer las pantallas con stock y comprobar que todos los textos están en español. |
| RNF-3 | Manual: actualizar la app con stock, variantes y talles cargados y verificar que todo sigue igual. |
| RNF-4 | Manual: con las 500 prendas de RNF-2 de la 001, abrir una carpeta y comprobar que calcular el estado no agrega demora. |

## Decisiones tomadas

- **Umbral 0 / 1–6 / 7 o más:** 0 es «Sin stock», de 1 a 6 es «Poco stock» y desde 7 es «Con stock». Es un corte simple de explicar y de probar, y con 7 unidades ya se considera que hay mercadería (RF-22).
- **Solo las marcas propias llevan stock:** las de terceros son solo ficha técnica, sin cantidades ni edición, y muestran «Ficha técnica». Así el estado nunca se confunde con una prenda que no se fabrica en el taller (RF-1, RF-20).
- **Cantidad entera y nunca negativa:** se acepta 0 y se rechazan negativos, decimales (2,5 o 2.5), texto y campos vacíos con un mensaje claro. Un stock negativo no tiene sentido, un decimal no se puede vender por unidades y el campo vacío no es una cantidad (RF-14 a RF-19).
- **Variante opcional:** si la prenda no tiene variantes, el stock se carga por talle directamente; si después se agrega la primera variante, el stock anterior se conserva en una fila «Sin variante» y las variantes nuevas empiezan en 0. Se elige no perder ni reinterpretar nada: la prenda ya tenía esas unidades (RF-9, RF-10, RF-11).
- **La fila «Sin variante» es una fila de stock, no una variante:** se crea solo si se guardó sin variantes una cantidad mayor que 0, no se renombra ni se elimina como una variante, y sigue existiendo aunque se borren todas las variantes; no entra en los conteos de variantes de la spec 001 (RF-2, RF-10, RF-27).
- **Talles solo de la ficha, de menor a mayor:** la tabla de stock no inventa talles; si la ficha no tiene, se avisa que primero hay que agregarlos. Evita una segunda lista de talles que se desincronice (RF-6, RF-7).
- **El total y el estado usan la misma cuenta en la ficha y en las listas:** así nunca dicen cosas distintas y el estado se puede comparar entre pantallas (RF-21, RF-22, RF-25).
- **Conjunto sin stock propio:** en una marca propia, con al menos una pieza de marca propia, muestra el mínimo de los totales de esas piezas, que es cuántos conjuntos completos se pueden armar; las piezas de terceros no entran y las archivadas sí cuentan porque su stock existe y siguen en el conjunto. Sin piezas propias, vacío o en una marca de terceros, no muestra ni total ni etiqueta. Es un dato calculado, no un stock que se edite (RF-3, RF-4, RF-5).
- **La etiqueta del conjunto usa el mismo umbral:** el total calculado se lee con RF-22: 0 es «Sin stock», de 1 a 6 es «Poco stock» y 7 o más es «Con stock», también para un conjunto de una sola pieza (RF-3, RF-22).
- **Listas: misma etiqueta que la ficha:** el estado se ve en Inicio y en la carpeta sin abrir la prenda. Un conjunto sin piezas propias, vacío o de terceros no muestra etiqueta de stock; el conjunto conserva su etiqueta «Conjunto» y, cuando corresponde, muestra además el estado calculado (RF-25). Los chips de filtro son de la spec 003.
- **Mover una prenda a terceros con stock se rechaza:** las marcas de terceros no llevan stock y el tipo de marca no se cambia, así que mover una prenda con stock lo ocultaría sin aviso; primero se deja en 0. Una prenda con todo el stock en 0 se puede mover y mover dentro de marcas propias conserva el stock (RF-31).
- **Una carpeta nunca cambia de marca:** el árbol de carpetas vive dentro de una marca (spec 001, RF-5 y RF-11), así que mover una carpeta a otra marca se rechaza siempre, con o sin stock, incluido el caso de todo el subárbol en 0. Permitir el caso en 0 dejaría una carpeta de una marca colgada de otra, así que la 002 sigue la regla de la 001 en vez de abrir una excepción (RF-31).
- **Toda pérdida de stock avisa cuánto se pierde:** al borrar una variante con stock, al quitar un talle con stock, al borrar una prenda y al borrar una marca o carpeta. Extiende los avisos de la spec 001 sin contradecirla, porque una pérdida silenciosa es lo más caro de recuperar a mano (RF-27 a RF-30).
- **Corregir una cantidad, incluso a 0, no pide confirmación:** es una corrección directa del dato y el valor se escribe a propósito, así que no hay pérdida silenciosa; las confirmaciones quedan para las bajas por borrado: variante, talle, prenda, marca o carpeta (RF-12, RF-18, RF-27 a RF-30).
- **El campo vacío se rechaza:** no se interpreta como 0 porque 0 es una cantidad que se escribe a propósito; se pide un número entero. Así una fila en blanco no se guarda como «no hay unidades» por error (RF-18).
- **No hay un máximo de cantidad:** el caso de 9999 es solo un ejemplo; el stock se carga sin tope más allá de ser un entero de 0 en adelante (RF-19).
- **Archivar no toca el stock:** se conserva y se vuelve a ver al desarchivar, igual que el resto de la ficha (RF-32).
- **Sin historial ni autor:** en línea con RF-59 de la spec 001, no se registra quién cambió una cantidad ni cuándo; son dos personas con el mismo nivel de acceso y anotarlo sumaría pasos (RF-26).
