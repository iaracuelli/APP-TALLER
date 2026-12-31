# Spec 002 · Stock por variante y talle

> Estado: APROBADA. Describe el qué y el porqué; no nombra tecnología (eso va en `plan.md`).
>
> **Cambios de campo (09/12/2026):** pedidos por el usuario. (1) Las prendas de marcas de terceros ya no ofrecen variantes; no hay migración: las que ya existan se conservan guardadas pero la app las ignora (ver la revisión de QA). (2) Inicio y cada carpeta ofrecen vista de lista o de miniaturas, con una sola preferencia por celular recordada entre sesiones. (3) Inicio sin búsqueda ni filtros muestra las marcas como tarjetas y hasta 4 prendas y conjuntos no archivados; la lista completa aparece solo al buscar o filtrar. (4) Los talles se cargan de a uno con «Agregar», etiquetas quitables, atajos 85 a 115 y teclado numérico, y se agrega «Talle único», excluyente con los numéricos, cuya conversión pide confirmación e informa el stock que se pierde.
>
> **Cambios de campo (09/12/2026, revisión de QA):** pedidos por el usuario. (1) Al cambiar de modo de talles se borran los talles numéricos y todas las filas y cantidades del modo anterior con una sola confirmación; al volver a numérico la ficha queda sin talles y no reaparecen. (2) La prenda de tipo prenda recuerda su modo de talles al reabrir y al actualizar. (3) Las variantes guardadas en prendas de marcas de terceros se conservan pero la app las ignora: no se muestran en la ficha, no cuentan como variantes en los conteos de variantes ni en los avisos de borrado —sus fotos sí se cuentan en el aviso de fotos y se borran con la prenda— y no se ofrecen en filtros ni en stock; el paso a una marca propia se rechaza siempre mientras tenga variantes o filas de stock guardadas, porque no hay forma de borrar ni unas ni otras en la app: son datos viejos de ejemplo, que en la base de ejemplo de desarrollo se limpian con una base nueva y en una base real, a mano. (4) Una prenda con variantes o con stock guardado no se puede mover entre marcas de distinto tipo: de propia a terceros se rechaza hasta dejar el stock en 0 y quitar las variantes, y de terceros a propia se rechaza siempre mientras tenga variantes o filas de stock guardadas.
>
> **Aprobación (10/12/2026):** los cambios de campo del 09/12/2026 quedan aprobados junto con `docs/design.md`. Ya están implementados en T13–T14 de la spec 001, con la verificación de T17 y T18, así que los criterios de finalización de esta spec quedan marcados (esta spec no agrega tareas propias).
>
> **Corrección de QA (10/12/2026):** el estado sigue APROBADA. (1) Mover una prenda entre marcas de distinto tipo exige además que la prenda no sea pieza de ningún conjunto (spec 001, RF-34): mientras lo sea, el movimiento se rechaza tenga el stock que tenga, y las condiciones de RF-31 se aplican después de quitarla de todos sus conjuntos. (2) Un conjunto mixto heredado no acepta agregar piezas del otro tipo y, cuando todas sus piezas son del mismo tipo de marca —aunque no sea el de su marca—, no muestra total ni estado de stock (RF-3, RF-4; spec 001, RF-68).

## Contexto y objetivo

Las fichas de la spec 001 dicen cómo es cada prenda, pero no cuántas hay. Hoy las cantidades se cuentan a mano o quedan anotadas en papeles, y saber si un talle está agotado lleva tiempo. Esta spec agrega el **stock** a las prendas de las marcas propias: una cantidad por talle y, si la prenda tiene variantes, por variante, que se carga desde la ficha, y un **estado** —«Sin stock», «Poco stock» o «Con stock»— que se ve tanto en la ficha como en las listas. Las marcas de terceros no llevan stock: solo tienen ficha técnica. Un conjunto tampoco tiene stock propio: cuando está en una marca propia y tiene piezas de marca propia, muestra cuántos conjuntos completos se pueden armar con su stock.

El stock es un dato que cuesta cargar, así que toda baja por borrado avisa antes cuánto se va a perder. Cambiar una cantidad —incluido dejarla en 0— es una corrección y se guarda sin confirmación; el campo vacío no se interpreta como 0: se rechaza y se pide escribir el número.

## Usuarios / actores

- **Usuaria del taller:** quien carga y consulta el stock, desde un celular Android, dentro del taller.
- Son las dos personas del taller, con el mismo nivel de acceso.
- Esta spec asume un solo dispositivo a la vez: no contempla que dos personas editen el mismo stock al mismo tiempo. El uso compartido entre dos celulares queda fuera de alcance (spec posterior).

## Historias de usuario

- Como usuaria, quiero anotar cuántas unidades tengo de cada prenda por color o estampa y por talle, para saber qué hay sin contar a mano.
- Como usuaria, quiero ver de un vistazo si una prenda está agotada, por agotarse o disponible, para decidir sin abrir cada ficha.
- Como usuaria, quiero que el estado se vea también en las listas de Inicio y de las carpetas, para revisar el taller de corrido.
- Como usuaria, quiero que un conjunto me diga cuántos completos puedo armar con las piezas que tengo, sin cargarle stock aparte.
- Como usuaria, quiero que la app me avise cuánto stock se pierde antes de borrar algo, para no borrar por error.
- Como usuaria, quiero que archivar una prenda no me borre el stock, para recuperarlo tal cual cuando la vuelva a usar.
- Como usuaria, quiero cargar el stock de una prenda de talle único en una sola columna, para no inventar talles.

## Requisitos funcionales (EARS)

Cada requisito indica su tipo: **ubicuo** (vale siempre), **evento** (se dispara cuando pasa algo), **estado** (vale mientras dura una condición), **error** (situación no deseada) u **opcional** (función que puede no estar).

### Alcance del stock

- RF-1 (ubicuo): EL SISTEMA llevará stock solo en las prendas de tipo prenda que estén en una marca de tipo propia; una prenda de una marca de terceros no tendrá stock editable, no mostrará cantidades y su ficha mostrará la etiqueta «Ficha técnica»; las variantes que ya tenga guardadas esa prenda se ignoran: no se muestran en la ficha, no cuentan como variantes en los conteos de variantes ni en los avisos de borrado; sus fotos sí se cuentan en el aviso de fotos y se borran con la prenda; y no se ofrecen en filtros ni en stock, y no hay vía para exponerlas aunque la prenda se mueva, porque el movimiento con variantes o filas de stock guardadas entre tipos de marca se rechaza (RF-31, spec 001, RF-26 y RF-35).
- RF-2 (ubicuo): EL SISTEMA registrará el stock como una cantidad entera mayor o igual a 0 por prenda, por talle de la ficha o por la columna «Único» en una prenda de talle único, y, si la prenda tiene variantes, por variante; en una prenda de talle único habrá una sola cantidad por variante, en la columna «Único» (RF-33). La fila «Sin variante» **guardada** se crea la primera vez que se guarda una cantidad mayor que 0 sin variantes; desde ahí se ve, se edita y cuenta como una fila más, puede quedar en 0, sobrevive al borrado de todas las variantes y no es una variante ni entra en los conteos de variantes de la spec 001. La fila guardada no es lo mismo que la fila mostrada: cuando la prenda no tiene variantes, la tabla de stock de la ficha muestra una fila editable «Sin variante» aunque todavía no exista la fila guardada, y esa fila se lee como 0 hasta el primer guardado de una cantidad mayor que 0, que la persiste; guardar 0 no la crea. Cuando la prenda ya tiene variantes, la fila «Sin variante» solo se muestra si ya fue guardada.
- RF-3 (ubicuo): EL SISTEMA no dará stock propio ni editable a un conjunto. Un conjunto en una marca propia con al menos una pieza de marca propia mostrará el total calculado como el mínimo de los totales de sus piezas propias; las piezas de marcas de terceros no entrarán en la cuenta y, en cualquier otro caso (sin piezas propias, en una marca de terceros o vacío), no mostrará total.
- RF-4 (ubicuo): EL SISTEMA no mostrará estado de stock en un conjunto sin piezas de marca propia, ni en un conjunto vacío, ni en un conjunto que esté en una marca de terceros.
- RF-5 (evento): CUANDO el usuario abra un conjunto de una marca propia con al menos una pieza de marca propia, EL SISTEMA mostrará su total calculado y la etiqueta de estado que le corresponde según RF-22; las piezas archivadas seguirán contando y se verán marcadas como archivadas.

### Talles y variantes en la tabla de stock

- RF-6 (ubicuo): EL SISTEMA mostrará en la tabla de stock solo los talles numéricos ya cargados en la ficha de la prenda, de menor a mayor, o la columna «Único» en una prenda de talle único (RF-33), y no permitirá cargar cantidades en un talle o en una columna que la ficha no tenga.
- RF-7 (evento): CUANDO el usuario abra la tabla de stock de una prenda numérica sin talles, EL SISTEMA le avisará que primero debe agregar talles a la ficha y no mostrará filas para cargar cantidades.
- RF-8 (evento): CUANDO el usuario agregue un talle nuevo a la ficha, EL SISTEMA lo mostrará en la tabla de stock con cantidad 0 en cada variante que ya exista y en la fila «Sin variante» si existe; en una prenda de talle único no se pueden agregar talles numéricos (spec 001, RF-65).
- RF-9 (evento): CUANDO el usuario cargue stock en una prenda sin variantes, EL SISTEMA lo guardará por talle directamente, sin variante; en una prenda de talle único, lo guardará en la columna «Único», sin variante.
- RF-10 (evento): CUANDO el usuario agregue la primera variante a una prenda que ya tenía stock por talle, EL SISTEMA conservará ese stock en una fila «Sin variante» y creará las filas de la variante nueva en 0, sin perder ni reinterpretar ninguna cantidad; en una prenda de talle único, la fila nueva se muestra en la columna «Único».
- RF-11 (evento): CUANDO el usuario agregue una variante a una prenda que ya tiene otras, EL SISTEMA la mostrará en la tabla de stock con cantidad 0 en cada talle o en la columna «Único».

### Edición y validación

- RF-12 (evento): CUANDO el usuario edite una cantidad de stock desde la ficha, EL SISTEMA guardará el valor —también 0— sin pedir confirmación y conservará las demás cantidades, la ficha, las fotos, las variantes y los vínculos con conjuntos, sea una prenda numérica o de talle único.
- RF-13 (evento): CUANDO el usuario vuelva a abrir la ficha, EL SISTEMA mostrará las cantidades de stock tal como quedaron guardadas.
- RF-14 (ubicuo): EL SISTEMA aceptará 0 como cantidad válida de stock.
- RF-15 (error): SI el usuario intenta guardar una cantidad negativa, ENTONCES EL SISTEMA rechazará la operación e informará que el stock no puede ser negativo.
- RF-16 (error): SI el usuario intenta guardar una cantidad con decimales, ENTONCES EL SISTEMA rechazará la operación e informará que el stock debe ser un número entero.
- RF-17 (error): SI el usuario intenta guardar un valor que no es un número, ENTONCES EL SISTEMA rechazará la operación e informará que debe escribir un número entero.
- RF-18 (error): SI el usuario intenta guardar una fila de stock con el campo vacío o con solo espacios, ENTONCES EL SISTEMA rechazará la operación e informará que debe escribir un número entero.
- RF-19 (ubicuo): EL SISTEMA no guardará cantidades negativas, decimales ni valores no numéricos: la cantidad de stock es siempre un número entero de 0 en adelante, sin un máximo.
- RF-20 (ubicuo): EL SISTEMA no ofrecerá campos editables de stock en un conjunto ni en una prenda de marca de terceros: en una marca de terceros no se mostrará tabla de stock, y en un conjunto se mostrará solo el total calculado cuando corresponda (RF-3), sin filas ni campos editables.

### Total y estado

- RF-21 (ubicuo): EL SISTEMA calculará el total de stock de una prenda como la suma de todas sus cantidades (todas las combinaciones de variante y talle, incluida la fila «Sin variante» si existe, o la columna «Único» en una prenda de talle único), con la misma cuenta en la ficha y en las listas.
- RF-22 (ubicuo): EL SISTEMA asignará el estado de stock a partir del total: 0 es «Sin stock», de 1 a 6 es «Poco stock» y 7 o más es «Con stock».
- RF-23 (ubicuo): EL SISTEMA usará las etiquetas en español «Sin stock», «Poco stock», «Con stock» y «Ficha técnica», y el estado siempre llevará texto además del color.
- RF-24 (evento): CUANDO el usuario abra la ficha de una prenda de tipo prenda de marca propia, EL SISTEMA mostrará su etiqueta de estado junto al nombre; un conjunto se rige por RF-5.
- RF-25 (evento): CUANDO el usuario abra una lista de prendas (Inicio o una carpeta), EL SISTEMA mostrará la misma etiqueta de estado que en la ficha: «Con stock», «Poco stock» o «Sin stock» en las prendas de marcas propias, «Ficha técnica» en las de terceros y, en un conjunto de marca propia con al menos una pieza de marca propia, la etiqueta que corresponde a su total calculado; un conjunto sin piezas propias, vacío o en una marca de terceros no mostrará etiqueta de stock.
- RF-26 (ubicuo): EL SISTEMA no mostrará un historial de cambios de stock ni quién modificó una cantidad.

### Pérdida de stock y confirmaciones

- RF-27 (evento): CUANDO el usuario pida eliminar una variante que tiene stock, EL SISTEMA pedirá confirmación e informará cuántas unidades de esa variante se eliminan (sin contar la fila «Sin variante»), además de lo que ya avisa la spec 001 para una variante (RF-30).
- RF-28 (evento): CUANDO el usuario quite de la ficha un talle que tiene stock, EL SISTEMA pedirá confirmación e informará cuántas unidades se eliminan: las de ese talle en todas las variantes más las de la fila «Sin variante» si existe; si en la misma edición se quitan varios talles con stock, pedirá una sola confirmación que informe la suma de las unidades de todos esos talles, y si el talle o los talles quitados no tienen stock, no pedirá confirmación.
- RF-29 (evento): CUANDO el usuario pida eliminar una prenda que tiene stock, EL SISTEMA pedirá confirmación e informará cuántas unidades se eliminan (el total de RF-21), además de las variantes y las fotos que ya informa la spec 001 (RF-35).
- RF-30 (evento): CUANDO el usuario pida eliminar una marca o una carpeta con prendas que tienen stock, EL SISTEMA pedirá confirmación e informará el total de unidades de stock que se eliminan, incluidas las de las prendas archivadas con stock y sin contar unidades propias de conjuntos, además de las carpetas, prendas, variantes (sin contar las que la app ignora en marcas de terceros) y fotos que ya informa la spec 001 (RF-4, RF-14).
- RF-31 (error): SI el usuario intenta mover a una marca de terceros una prenda de tipo prenda que tiene stock total mayor que 0 o variantes, ENTONCES EL SISTEMA rechazará la operación e informará que primero debe dejar el stock en 0 y quitar las variantes; SI el usuario intenta mover a una marca propia una prenda de tipo prenda de marca de terceros que tiene variantes guardadas o filas de stock guardadas, ENTONCES EL SISTEMA rechazará la operación siempre, mientras tenga unas u otras, aunque el stock total esté en 0 y aunque la app las ignore mientras la prenda siga en terceros, e informará que no hay forma de quitarlas desde la app (son datos viejos de ejemplo: en la base de ejemplo de desarrollo se limpian con una base nueva y en una base real, a mano). No se borra nada: la prenda, sus variantes y sus filas de stock quedan como estaban. El rechazo del paso de terceros a propia evita exponer variantes y stock de ejemplo, y el de propia a terceros queda hasta quitar las variantes y dejar el stock en 0, porque en la marca propia sí se ven y se pueden editar. Una prenda propia con todo el stock en 0 y sin variantes se puede mover a una marca de terceros siempre que no sea pieza de ningún conjunto (spec 001, RF-34), y una prenda de terceros sin variantes ni filas de stock guardadas se puede mover a una marca propia, también siempre que no sea pieza de ningún conjunto (spec 001, RF-34); las variantes que la app ignora en marcas de terceros no cuentan como variantes en los conteos de variantes ni en los avisos de borrado, aunque sus fotos sí se cuentan en el aviso de fotos y se borran con la prenda. SI el usuario intenta mover una carpeta a otra marca, ENTONCES EL SISTEMA rechazará la operación siempre, tenga stock o no el subárbol de la carpeta, incluido el caso de todas las filas en 0, porque el árbol de carpetas vive dentro de una marca y una carpeta nunca cambia de marca (spec 001, RF-5 y RF-11); no hay un caso en que una carpeta con todo el stock en 0 se mueva a otra marca. Mover una prenda dentro de marcas propias conserva todo el stock. En todos los casos, el movimiento a una marca de otro tipo exige que la prenda no sea pieza de ningún conjunto (spec 001, RF-34): mientras lo sea, se rechaza tenga el stock que tenga y aunque no tenga variantes ni filas de stock, hasta quitarla de todos sus conjuntos.
- RF-32 (evento): CUANDO el usuario archive una prenda con stock, EL SISTEMA conservará todas sus cantidades y, al desarchivarla, las mostrará igual que antes.

### Talle único y cambios de modo

- RF-33 (ubicuo): EL SISTEMA mostrará en la tabla de stock de una prenda de tipo prenda de talle único una sola columna «Único», con una cantidad por variante y, si corresponde, la fila «Sin variante»; el total, el estado y el umbral son los mismos de RF-21 y RF-22, y la columna «Único» no es un talle numérico ni aparece en una prenda numérica.
- RF-34 (evento): CUANDO el usuario cambie el modo de talles de una prenda de tipo prenda, EL SISTEMA pedirá una sola confirmación e informará cuántas unidades se pierden: la suma de todas las cantidades del modo anterior, incluidas las de la fila «Sin variante»; el mismo aviso vale al pasar de numérico a único y de único a numérico, y si el stock del modo anterior es 0 informa 0 unidades.
- RF-35 (evento): CUANDO el usuario confirme el cambio de modo de talles, EL SISTEMA borrará los talles numéricos y sus etiquetas, todas las cantidades y filas del modo anterior y la columna «Único» si se vuelve a numérico, y la tabla mostrará el nuevo modo vacío —la columna «Único» o sin talles numéricos—; los talles y las cantidades borrados no reaparecen al volver al modo anterior, y si cancela, no cambiará ninguna cantidad, ningún talle ni el modo.

## Requisitos no funcionales

- RNF-1: EL SISTEMA se podrá usar con comodidad en la pantalla de un celular Android de 390 píxeles de ancho, sin desplazamiento de costado en la página, con botones, celdas y campos de al menos 44 píxeles de área táctil; la tabla de stock se desplazará de costado solo dentro de su propia caja.
- RNF-2: Todos los textos de la interfaz estarán en español.
- RNF-3: EL SISTEMA no perderá el stock ya guardado cuando se actualice la aplicación; se prueba actualizando con prendas que tienen cantidades, variantes y talles —entre ellas una prenda numérica con variantes y la fila «Sin variante», y una prenda de talle único con stock—, y verificando que todo sigue igual, incluido el modo de talles de cada prenda.
- RNF-4: Calcular el estado de cada prenda en las listas no degradará el rendimiento exigido por RNF-2 de la spec 001 (500 prendas con fotos y las primeras 10 miniaturas en 3 segundos o menos).

## Casos límite

- Prenda de marca propia numérica sin talles: la tabla de stock avisa que primero hay que agregar talles y no muestra filas; el estado es «Sin stock».
- Prenda con talles pero sin stock cargado: todas las cantidades en 0 y estado «Sin stock».
- Prenda de talle único sin variantes: una sola columna «Único» y la fila «Sin variante» para cargar la cantidad.
- Prenda de talle único con dos variantes: cada variante tiene una celda en «Único» y el total suma ambas, más «Sin variante» si existe.
- Total 0, 1, 6 y 7 en una prenda de talle único: usa los mismos cortes de RF-22 y la misma etiqueta que una numérica.
- Cambio de numérico a único con 5 en el 90 y 3 en el 95: el aviso informa 8 unidades; al confirmar se borran los talles numéricos y sus etiquetas y todas las cantidades y filas del modo anterior, y la tabla muestra «Único» vacío.
- Cambio de único a numérico con 4 unidades: el aviso informa 4; al confirmar se borra la columna «Único» con su stock y la tabla queda sin talles numéricos.
- Cambio de modo con variantes y con la fila «Sin variante»: el aviso informa la suma de todas las cantidades del modo anterior, incluidas las de «Sin variante»; al confirmar se borran esas filas y cantidades, las variantes siguen y el nuevo modo se ve vacío.
- Volver al modo anterior después de un cambio: los talles borrados no reaparecen y las cantidades no se recuperan.
- Cambio de modo de talles con todo el stock en 0: el aviso informa 0 unidades y no hay cantidades que borrar.
- Cancelar el cambio de modo: los talles, las cantidades y el estado siguen igual.
- Variantes guardadas en una prenda de marca de terceros: no se muestran en la ficha, no cuentan como variantes en los conteos de variantes ni en los avisos de borrado —sus fotos sí se cuentan en el aviso de fotos y se borran con la prenda— y no se ofrecen en filtros ni en stock; el movimiento de esa prenda a una marca propia se rechaza siempre mientras tenga variantes o filas de stock guardadas, porque la app no ofrece forma de quitarlas, así que no hay vía para exponerlas.
- Filas de stock viejas en una prenda de marca de terceros (dato de ejemplo, no editable desde la app): la ficha sigue mostrando «Ficha técnica» sin cantidades y el movimiento de esa prenda a una marca propia se rechaza siempre mientras tenga esas filas, aunque estén en 0, y no se borra nada.
- Conjunto: no tiene talle único, columna «Único» ni tabla de stock.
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
- Se mueve a una marca de terceros una prenda de tipo prenda con stock mayor que 0 (se rechaza) y una con todo el stock en 0 (se permite solo si no es pieza de ningún conjunto; si lo es, se rechaza, spec 001, RF-34).
- Se intenta mover a una marca de terceros una prenda propia con variantes y todo el stock en 0: se rechaza y se pide quitarlas primero; una prenda sin variantes con el stock en 0 se mueve si no es pieza de ningún conjunto (spec 001, RF-34).
- Se intenta mover a una marca propia una prenda de terceros con variantes guardadas: se rechaza siempre y se informa que no hay forma de quitarlas desde la app (son datos viejos de ejemplo: en la base de ejemplo de desarrollo se limpian con una base nueva y en una base real, a mano), aunque el stock esté en 0.
- Se intenta mover a una marca propia una prenda de terceros con filas de stock guardadas y sin variantes: se rechaza siempre mientras tenga esas filas, aunque el total esté en 0, y no se borra ninguna fila ni cantidad.
- Se intenta mover una carpeta a otra marca: se rechaza con stock en su subárbol (sin importar el total) y se rechaza igual con todas las filas en 0, porque una carpeta nunca cambia de marca.
- Se mueve una prenda con stock dentro de marcas propias: conserva todas las cantidades.
- Se intenta mover a una marca de otro tipo una prenda que es pieza de uno o más conjuntos: se rechaza hasta quitarla de todos ellos, tenga el stock que tenga, y el conjunto no cambia (spec 001, RF-34); una vez quitada, el conjunto puede cambiar su total calculado o quedarse sin estado de stock (RF-3, RF-4).
- Archivar una prenda con stock y desarchivarla: las cantidades son las mismas.
- Conjunto con piezas propias de distintos totales: el total es el mínimo (por ejemplo, piezas con 8 y 3 dan 3).
- Conjunto de una sola pieza propia: el total es el de esa pieza.
- Conjunto con una pieza propia en 0: el total es 0 y la etiqueta «Sin stock».
- Conjunto con un total calculado de 4 («Poco stock») y de 7 («Con stock»): usa el mismo umbral de RF-22.
- Conjunto con una única pieza propia sin talles ni stock: el total es 0 y la etiqueta «Sin stock».
- Conjunto cuyas piezas son todas de marcas de terceros, aunque esté en una marca propia, y conjunto de terceros cuyas piezas son todas de marcas propias: no muestran total ni estado de stock y no se mueven a una marca de otro tipo (spec 001, RF-68).
- Conjunto vacío o conjunto en una marca de terceros: no muestra total ni estado de stock.
- Conjunto con una pieza archivada que tiene stock: la pieza cuenta para el total y se ve marcada como archivada.
- Eliminar un conjunto: no toca el stock de sus piezas.
- Prenda con muchos talles y variantes: la tabla de stock se desplaza de costado dentro de su caja y la página no se mueve.
- Prenda de talle único en una carpeta o en Inicio: el estado es el mismo de la ficha y no muestra talles numéricos.
- Intento de cargar stock en un talle que no está en la ficha: no se ofrece y se rechaza.
- Intento de cargar un talle numérico en una prenda de talle único: no se ofrece y se rechaza.

## Relación con la spec 001

- **Extiende RF-58 y RF-64 a RF-66 (talles):** los talles siguen siendo de la prenda, opcionales, enteros positivos, sin repetir y de menor a mayor, o de talle único; esta spec define que son los únicos talles de la tabla de stock, que cada uno puede llevar una cantidad por variante y, si existe, en la fila «Sin variante», que una prenda de talle único usa una sola columna «Único» y que cambiar de modo borra los talles numéricos y sus etiquetas y todas las filas y cantidades del modo anterior (RF-33 a RF-35).
- **Respeta RF-26 (variantes):** las prendas de marcas de terceros no ofrecen variantes y las que ya tuvieran guardadas se ignoran (no se muestran en la ficha, no cuentan como variantes en los conteos de variantes ni en los avisos de borrado, aunque sus fotos sí se cuentan en el aviso de fotos y se borran con la prenda, y no se ofrecen en filtros ni en stock), así que su tabla de stock no cambia: siguen sin stock editable y sin cantidades; además, el movimiento con variantes o filas de stock guardadas entre tipos de marca se rechaza (RF-31), así que no hay vía para exponer esas variantes (RF-1, RF-20).
- **Precisa RF-38 (conjunto):** el conjunto sigue sin talles, sin variantes y sin stock propio ni editable, pero muestra un total calculado de sus piezas propias cuando está en una marca propia y tiene al menos una (RF-3, RF-4, RF-5). La ficha del conjunto no gana campos nuevos: solo el total calculado y su etiqueta de estado.
- **Respeta RF-40 y RF-68 de la spec 001 (piezas del mismo tipo de marca):** un conjunto de marca propia solo tiene piezas propias —salvo las piezas ya existentes en un conjunto mixto heredado (spec 001, RF-68)—, así que, mientras tenga al menos una pieza propia, su total calculado sigue siendo el mínimo de esas piezas; un conjunto de marca de terceros no tiene total ni estado de stock, esté vacío o con piezas de terceros; y los conjuntos mixtos ya guardados no aceptan agregar piezas del otro tipo (spec 001, RF-40, RF-68). Un conjunto que ya no es mixto porque todas sus piezas son del mismo tipo de marca, aunque no sea el de su marca —uno propio con solo piezas de terceros o uno de terceros con solo piezas propias—, no muestra total ni estado de stock (RF-3, RF-4).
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
- Instalación como app (spec 006); uso compartido entre dos celulares y edición simultánea del stock por dos personas quedan fuera de alcance (spec posterior).
- Historial o bitácora de movimientos de stock, con fecha y autor.
- Reservas o stock comprometido para pedidos.
- Stock mínimo por prenda y alertas automáticas de reposición.
- Costos, precios y valorización del stock.
- Códigos de barras, lectores o conteos por escaneo.
- Stock en marcas de terceros o en conjuntos como cantidad propia.

## Criterios de finalización

- [x] Una prenda de marca propia muestra la tabla de stock con sus talles de menor a mayor, y una de marca de terceros muestra «Ficha técnica» sin cantidades, sin tabla y sin campos de edición.
- [x] Una prenda numérica sin talles avisa que primero hay que agregarlos, no muestra filas para cargar cantidades y su estado es «Sin stock».
- [x] Cada cantidad se guarda por talle de la ficha y, si la prenda tiene variantes, por variante; la fila «Sin variante» existe solo si se guardó una cantidad mayor que 0 sin variantes, se ve, se edita y cuenta, y sobrevive al borrado de todas las variantes.
- [x] Guardar 0 se acepta; −1, 2,5, «dos» y el campo vacío o con solo espacios se rechazan con un mensaje que explica el motivo, y el campo vacío pide escribir un número entero.
- [x] Agregar un talle a una prenda con variantes lo muestra en 0 en cada variante y en «Sin variante» si existe; un talle que no está en la ficha no se puede cargar.
- [x] Agregar una variante a una prenda que ya tiene otras la muestra en 0 en todos los talles.
- [x] Una prenda de talle único muestra una sola columna «Único», con una cantidad por variante y la fila «Sin variante» si corresponde; el total, el estado y el umbral son los mismos de una prenda numérica.
- [x] Cambiar de numérico a único y de único a numérico pide una sola confirmación e informa la suma de unidades que se pierde —incluida «Sin variante»—; al confirmar se borran los talles numéricos y sus etiquetas y todas las filas y cantidades del modo anterior (o la columna «Único» con su stock), la tabla muestra el nuevo modo vacío y volver al modo anterior no recupera nada; al cancelar no cambia nada.
- [x] Reabrir la ficha muestra las cantidades tal como quedaron, y después de un valor inválido sigue el último entero válido.
- [x] El total de una prenda suma todas sus combinaciones y la etiqueta es «Sin stock» con 0, «Poco stock» de 1 a 6 y «Con stock» desde 7; la misma cuenta se usa en la ficha y en las listas.
- [x] La misma etiqueta de estado se ve en la ficha y en las listas de Inicio y de carpeta.
- [x] Una prenda sin variantes carga stock por talle, y al agregar la primera variante el stock anterior sigue en «Sin variante» y la variante nueva empieza en 0.
- [x] El total de un conjunto es el mínimo de los totales de sus piezas propias y usa el mismo umbral de 0 / 1–6 / 7+; un conjunto de una sola pieza da el total de esa pieza; las piezas de terceros no suman y las archivadas cuentan y se ven marcadas.
- [x] Un conjunto sin piezas propias, vacío o en una marca de terceros no muestra total ni estado de stock.
- [x] Eliminar una variante con stock, quitar un talle con stock, eliminar una prenda con stock y eliminar una marca o carpeta con stock piden confirmación e informan cuántas unidades se pierden; editar una cantidad, incluso a 0, se guarda sin confirmación.
- [x] Mover a una marca de terceros una prenda con stock se rechaza hasta que el stock esté en 0, y mover una prenda propia con variantes a una marca de terceros se rechaza hasta quitarlas; mover una prenda de terceros con variantes o filas de stock guardadas a una marca propia se rechaza siempre, porque no hay forma de quitarlas en la app; además, una prenda que es pieza de uno o más conjuntos no se mueve a una marca de otro tipo hasta quitarla de todos, tenga el stock que tenga (spec 001, RF-34); mover una carpeta a otra marca se rechaza siempre, con o sin stock; mover dentro de marcas propias conserva el stock.
- [x] Archivar y desarchivar una prenda conserva sus cantidades.
- [x] Ninguna pantalla muestra historial de stock ni autor de un cambio.
- [x] En la vista de 390 píxeles la página no se desplaza de costado, la tabla de stock se desplaza solo dentro de su caja y los botones, las celdas y los campos miden al menos 44 píxeles de área táctil.
- [x] Todos los textos de la interfaz están en español.
- [x] Actualizar la app con stock cargado conserva las cantidades, las variantes, los talles y el modo de talles de cada prenda.
- [x] La tabla de trazabilidad está completa: cada RF y RNF tiene su test o su prueba manual.
- [ ] No quedan dudas abiertas (por el borde de las filas de stock en 0 y la dependencia Android de RNF-4).

La tabla de trazabilidad es la cobertura completa de cada RF y RNF; esta lista es el resumen de aceptación. RF-23 y RF-26 se verifican a mano, no con un test.

### Trazabilidad RF → test o prueba manual

| RF | Verificación |
| --- | --- |
| RF-1 | Test: prenda de marca propia acepta stock; prenda de marca de terceros no muestra tabla de stock y su ficha muestra «Ficha técnica» sin cantidades ni edición; una prenda de terceros con variantes ignoradas y sus fotos se comporta como en RF-26 y el movimiento entre tipos de marca se rechaza (RF-31). |
| RF-2 | Test: guardar stock en una prenda con dos variantes y dos talles deja una cantidad por cada combinación; guardar sin variantes crea la fila «Sin variante», que se edita, cuenta y sigue después de borrar todas las variantes; en una prenda de talle único la misma cantidad se guarda en una sola columna «Único». Además: una prenda sin variantes y sin fila guardada muestra la fila editable «Sin variante» en 0; guardar 0 no crea la fila guardada; guardar una cantidad mayor que 0 la crea y la persiste; una prenda con variantes no muestra la fila «Sin variante» si no existe. |
| RF-3 | Test: conjunto de marca propia con piezas propias de totales 8 y 3 muestra 3; una pieza de terceros no cambia el total; un conjunto sin piezas propias, vacío o en marca de terceros no muestra total. |
| RF-4 | Test: conjunto sin piezas propias, conjunto vacío y conjunto en una marca de terceros no muestran estado de stock. |
| RF-5 | Test: conjunto con una pieza propia archivada de 5 unidades y otra de 8 muestra 5 y la pieza archivada marcada. |
| RF-6 | Test: la tabla muestra 85, 90 y 95 de menor a mayor; un talle que no está en la ficha no se puede cargar; en una prenda de talle único muestra solo la columna «Único» y no un talle numérico. |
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
| RF-30 | Test: el aviso de borrar una marca y una carpeta informa el total de unidades, incluidas las de prendas archivadas y sin unidades propias de conjuntos, además de los conteos de la spec 001, sin contar las variantes ignoradas en marcas de terceros. |
| RF-31 | Test: mover a una marca de terceros una prenda de tipo prenda con 2 unidades → error; con 0 se mueve solo si no es pieza de ningún conjunto (spec 001, RF-34), porque si es pieza se rechaza aunque el stock esté en 0 y no tenga variantes; una prenda propia con variantes y stock en 0 → error hasta quitar las variantes; una prenda de terceros con variantes de ejemplo y stock en 0 que se intenta mover a una marca propia → error siempre, porque no hay forma de quitarlas en la app; una prenda de terceros con filas de stock guardadas y sin variantes que se intenta mover a una marca propia → error siempre, aunque el total esté en 0, sin borrar ninguna fila; las variantes ignoradas en una marca de terceros no cuentan como variantes en los conteos de variantes ni en los avisos de borrado, pero sus fotos sí se cuentan en el aviso de fotos y bloquean el paso a una marca propia; mover una carpeta a otra marca se rechaza con `FOLDER_OTHER_BRAND` con stock en su subárbol y también con todas las filas en 0 (test de regresión de la regla que ya existe en la spec 001); mover dentro de marcas propias conserva el stock. |
| RF-32 | Test: archivar una prenda con stock y desarchivarla conserva las cantidades y la etiqueta. |
| RF-33 | Test: una prenda de tipo prenda de talle único sin variantes muestra «Único» y «Sin variante»; con dos variantes, una celda por variante; el total suma todo y los cortes 0 / 1–6 / 7+ dan las mismas etiquetas; una prenda numérica no muestra la columna «Único» y un conjunto no tiene ninguna de las dos. |
| RF-34 | Test: cambiar de numérico a único con 5 en el 90 y 3 en el 95 informa 8 unidades con una sola confirmación y no cambia nada hasta confirmar; de único a numérico informa las unidades de «Único»; con todo en 0 informa 0. |
| RF-35 | Test: al confirmar el cambio se borran los talles numéricos y sus etiquetas y todas las filas y cantidades del modo anterior (o la columna «Único» y su stock), la tabla muestra el nuevo modo vacío y al volver no reaparecen ni recuperan cantidades; al cancelar, talles, cantidades y estado siguen igual. |
| RNF-1 | Manual: revisar la ficha con varios talles y variantes a 390 px; la página no se desplaza de costado, la tabla sí dentro de su caja y los botones, celdas y campos miden al menos 44 px. |
| RNF-2 | Manual: recorrer las pantallas con stock y comprobar que todos los textos están en español. |
| RNF-3 | Manual: actualizar la app con stock, variantes y talles cargados, incluida una prenda de talle único con stock y una numérica con «Sin variante», y verificar que todo sigue igual y que el modo de talles se conserva. |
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
- **Mover una prenda entre tipos de marca con stock o variantes se rechaza:** las marcas de terceros no llevan stock ni variantes y el tipo de marca no se cambia, así que mover una prenda con stock o con variantes las ocultaría sin aviso. Al pasar a terceros primero se deja el stock en 0 y se quitan las variantes, porque en la prenda propia se ven y se pueden quitar; al pasar de terceros a propia el movimiento se rechaza siempre mientras tenga variantes o filas de stock guardadas, porque la app no las muestra ni las edita y no ofrece forma de borrarlas: son datos viejos de ejemplo, que en la base de ejemplo de desarrollo se limpian con una base nueva y en una base real, a mano. Una prenda propia sin variantes y con todo el stock en 0 se puede mover si no es pieza de ningún conjunto, porque mientras lo sea el movimiento cambiaría el tipo de una pieza de su conjunto y crearía una mezcla nueva (spec 001, RF-34); mover dentro de marcas propias conserva el stock (RF-31, spec 001, RF-26).
- **Una carpeta nunca cambia de marca:** el árbol de carpetas vive dentro de una marca (spec 001, RF-5 y RF-11), así que mover una carpeta a otra marca se rechaza siempre, con o sin stock, incluido el caso de todo el subárbol en 0. Permitir el caso en 0 dejaría una carpeta de una marca colgada de otra, así que la 002 sigue la regla de la 001 en vez de abrir una excepción (RF-31).
- **Toda pérdida de stock avisa cuánto se pierde:** al borrar una variante con stock, al quitar un talle con stock, al borrar una prenda y al borrar una marca o carpeta. Extiende los avisos de la spec 001 sin contradecirla, porque una pérdida silenciosa es lo más caro de recuperar a mano (RF-27 a RF-30).
- **Corregir una cantidad, incluso a 0, no pide confirmación:** es una corrección directa del dato y el valor se escribe a propósito, así que no hay pérdida silenciosa; las confirmaciones quedan para las bajas por borrado: variante, talle, prenda, marca o carpeta (RF-12, RF-18, RF-27 a RF-30).
- **El campo vacío se rechaza:** no se interpreta como 0 porque 0 es una cantidad que se escribe a propósito; se pide un número entero. Así una fila en blanco no se guarda como «no hay unidades» por error (RF-18).
- **No hay un máximo de cantidad:** el caso de 9999 es solo un ejemplo; el stock se carga sin tope más allá de ser un entero de 0 en adelante (RF-19).
- **Archivar no toca el stock:** se conserva y se vuelve a ver al desarchivar, igual que el resto de la ficha (RF-32).
- **Sin historial ni autor:** en línea con RF-59 de la spec 001, no se registra quién cambió una cantidad ni cuándo; son dos personas con el mismo nivel de acceso y anotarlo sumaría pasos (RF-26).
- **La columna «Único» es una columna de la misma tabla:** una prenda de talle único no inventa un talle numérico; muestra una sola columna «Único» con una cantidad por variante, y el total, el estado y el umbral son los mismos de siempre. Así no hay dos formas de contar el stock ni etiquetas nuevas (RF-33, RF-21, RF-22).
- **Cambiar de modo de talles informa y borra, no reinterpreta:** un talle 90 no equivale a «Único», ni «Único» a un número; pasar cantidades de un modo al otro sería inventar unidades, y conservar talles numéricos ocultos haría dudar de qué tiene la prenda. Por eso el cambio pide una sola confirmación, informa la suma del modo anterior —incluida la fila «Sin variante»— y, al confirmar, borra los talles numéricos y sus etiquetas y todas las cantidades y filas del modo anterior (o la columna «Único» y su stock); la tabla muestra el nuevo modo vacío, al volver a numérico la ficha queda sin talles y cancelar no toca nada (RF-34, RF-35, spec 001, RF-66).
