# Spec 001 · Fichas de prendas y carpetas

> Estado: APROBADA. Describe el qué y el porqué; no nombra tecnología (eso va en `plan.md`).
>
> **Correcciones de campo (09/12/2026):** la prueba en el Android real mostró dos fallos y el usuario pidió corregirlos sin cambiar el estado de la spec. (1) Al agregar una foto solo se abría la galería: ahora son dos botones separados, «Sacar foto» y «Elegir de la galería» (RF-21). (2) En el visor, con zoom aplicado el botón «Cerrar» no recibía el toque: ahora «Cerrar» y los controles anterior y siguiente quedan siempre por encima de la foto (RF-61). Se resuelven en las tareas T11 y T12 de `tasks.md`.
>
> **Cambios de campo (09/12/2026):** pedidos por el usuario. (1) Las prendas de marcas de terceros ya no ofrecen variantes; no hay migración: las que ya existan se conservan guardadas pero la app las ignora (ver la revisión de QA). (2) Inicio y cada carpeta ofrecen vista de lista o de miniaturas, con una sola preferencia por celular recordada entre sesiones. (3) Inicio sin búsqueda ni filtros muestra las marcas como tarjetas y hasta 4 prendas y conjuntos no archivados; la lista completa aparece solo al buscar o filtrar. (4) Los talles se cargan de a uno con «Agregar», etiquetas quitables, atajos 85 a 115 y teclado numérico, y se agrega «Talle único», excluyente con los numéricos, cuya conversión pide confirmación e informa el stock que se pierde.
>
> **Cambios de campo (09/12/2026, revisión de QA):** pedidos por el usuario. (1) Al pasar de talles numéricos a «Talle único» se borran también las etiquetas de los talles numéricos y, al volver a numérico, la ficha queda sin talles para cargarlos de nuevo; el cambio pide una sola confirmación que informa cuántas unidades de stock se pierden y, al confirmar, se borran los talles numéricos y todas las filas y cantidades del modo anterior; cancelar no cambia nada. (2) La prenda de tipo prenda recuerda si es numérica o de talle único al reabrir la ficha y al actualizar la app (RNF-3). (3) Las variantes que ya existan en prendas de marcas de terceros se conservan guardadas pero la app las ignora: no se muestran en la ficha, no cuentan como variantes en los conteos de variantes ni en los avisos de borrado; sus fotos sí se cuentan en el aviso de fotos y se borran con la prenda; y no se ofrecen en filtros ni en stock. El paso de una prenda de terceros con variantes o filas de stock guardadas a una marca propia se rechaza siempre, porque no hay forma de borrar ni unas ni otras en la app: son datos viejos de ejemplo, que en la base de ejemplo de desarrollo se limpian con una base nueva y en una base real, a mano. (4) Una prenda con variantes no se puede mover entre marcas de distinto tipo: de propia a terceros se rechaza hasta quitarlas, y de terceros a propia se rechaza siempre mientras tenga variantes o filas de stock guardadas.
>
> **Aprobación (10/12/2026):** los cambios de campo del 09/12/2026 quedan aprobados junto con `docs/design.md`. Ya están implementados en T13–T18, así que sus criterios de finalización quedan marcados; solo siguen abiertos los que exigen el Android real —cámara y galería (RF-21), zoom del visor (RF-61, RF-63) y RNF-2— y las dudas de la revisión de QA.
>
> **Corrección de campo (10/12/2026):** la prueba en el Android real mostró otro fallo y el usuario pidió corregirlo sin cambiar el estado de la spec. Al crear una variante con foto —de cámara o de galería— aparecía el error «response.json is not a function» y la variante no se guardaba; tampoco se podía agregar una foto a una variante existente. Además, la foto del intento fallido quedaba elegida en la hoja y se subía con la variante siguiente (una variante «Rosa» fallida y después «Verde» sin foto: la foto apareció en «Rosa» al crear «Verde»). Ahora el alta y la edición de una variante esperan la respuesta del servidor y, si fallan, muestran el error, no guardan nada y limpian el formulario y la foto elegida (RF-67; aclaración en RF-26). Se resuelve en la tarea T19 de `tasks.md`.
>
> **Cambio de campo (10/12/2026):** pedido por el usuario y aprobado; el estado de la spec sigue APROBADA. (1) En una marca de terceros un conjunto se puede crear sin piezas y enlazar después solo piezas de terceros; en una marca propia se mantiene el mínimo de una pieza propia al crear. (2) Un conjunto solo ofrece y acepta piezas del mismo tipo de marca que su marca, y una prenda se puede reusar en varios conjuntos de ese tipo. (3) Un conjunto propio puede quedar vacío al quitarle su última pieza: se conserva con el aviso de conjunto vacío y no se bloquea. (4) Se rechazan los movimientos a marcas de otro tipo de un conjunto con piezas y de una prenda que es pieza de conjuntos hasta quitarla de todos; un conjunto vacío sí se mueve. (5) Los conjuntos ya mezclados son datos heredados: se conservan visibles, no aceptan piezas del otro tipo, sí permiten quitarlas y se limpian a mano, sin migración ni borrado automático (RF-34, RF-37, RF-39 a RF-41, RF-48, RF-68).
>
> **Corrección de QA (10/12/2026):** se precisan los conjuntos sin cambiar el estado APROBADA. (1) Agregar y quitar piezas en un conjunto ya creado (RF-69), y que editar nombre, descripción o fotos no toca las piezas (RF-46). (2) La ficha vacía de un conjunto es válida en terceros y cuando quedó vacío (RF-37, RF-48). (3) Se fijan los mensajes de rechazo de crear un conjunto propio sin piezas y de mover un conjunto con piezas o una prenda que es pieza a una marca de otro tipo (RF-34, RF-39). (4) Una sola definición de conjunto mixto —deja de serlo cuando todas sus piezas son del mismo tipo de marca— con sus dos residuos (RF-68). (5) Mover una carpeta es dentro de la misma marca (RF-11, spec 002, RF-31).
>
> **Aprobación del cambio de conjuntos (10/12/2026):** el cambio de conjuntos de esta spec y la sección «Conjuntos: alta y detalle» de `docs/design.md` quedaron aprobados por QA. El estado sigue APROBADA. El cambio quedó implementado en las tareas T20 a T22 de `tasks.md`, verificadas en local, y sus criterios —creación condicional, piezas del mismo tipo, conjuntos mixtos heredados, conjunto vacío, movimientos entre tipos y etiqueta «Conjunto» sin stock en Inicio y búsqueda (RF-34, RF-37, RF-39 a RF-41, RF-45, RF-46, RF-48, RF-68 y RF-69)— están cerrados y marcados en «Criterios de finalización». Solo siguen abiertos los criterios que dependen de la prueba en el Android real: cámara y galería (RF-21), zoom del visor (RF-61, RF-63), RNF-2 y la corrección de T19 (RF-26, RF-67).

## Contexto y objetivo
En el taller se trabaja con una marca propia y con marcas de terceros. Hoy los modelos, sus detalles y sus fotos están anotados en papeles, y encontrar cómo va una prenda lleva tiempo. Esta spec cubre la base de la app: organizar las prendas en marcas y carpetas, guardar de cada una una **ficha técnica** con fotos, y armar **conjuntos** que enlazan prendas ya cargadas, para consultar todo cuando haga falta. Toda prenda tiene un tipo: `prenda` (la ficha técnica normal) o `conjunto` (una prenda que enlaza otras prendas como piezas).

## Usuarios / actores
- **Usuaria del taller:** quien carga y consulta fichas, desde un celular Android, dentro del taller.
- Son las dos personas del taller, con el mismo nivel de acceso.
- Esta spec asume un solo dispositivo a la vez: no contempla que dos personas editen la misma ficha al mismo tiempo. El uso compartido entre dos celulares se trata en la spec 005.

## Historias de usuario
- Como usuaria, quiero ordenar las prendas en carpetas por marca y por tipo, para encontrarlas sin buscar a mano.
- Como usuaria, quiero sacar una foto de una prenda y guardarla con su nombre y detalles, para consultarla después.
- Como usuaria, quiero que las fotos ocupen poco, para que la app siga rápida y no llene la memoria del celular.
- Como usuaria, quiero anotar los colores o estampas de un mismo modelo, para no repetir la ficha completa.
- Como usuaria, quiero que las prendas de marcas de terceros no me ofrezcan variantes, para cargar solo su ficha técnica.
- Como usuaria, quiero cargar los talles de a uno, con atajos y teclado numérico, para no pelear con el teclado del celular.
- Como usuaria, quiero marcar una prenda de talle único, para no cargar talles que no tiene.
- Como usuaria, quiero corregir o borrar una foto o una variante sin rehacer la ficha entera, para arreglar un error rápido.
- Como usuaria, quiero armar conjuntos con prendas del mismo tipo de marca, sin copiarlas, para ver la combinación completa sin cargar todo de nuevo.
- Como usuaria, quiero archivar un conjunto que ya no uso sin perder sus piezas, para despejar la vista sin borrar nada.
- Como usuaria, quiero que la app me avise antes de borrar algo y me diga cuánto se va a borrar, para no perder trabajo por error.
- Como usuaria, quiero ver una foto a pantalla completa y poder ampliarla con dos dedos, para revisar el detalle de una prenda sin acercar el celular a la cara.
- Como usuaria, quiero pasar de una foto a otra sin cerrar la vista, para comparar las fotos de una misma prenda.

## Requisitos funcionales (EARS)
Cada requisito indica su tipo: **ubicuo** (vale siempre), **evento** (se dispara cuando pasa algo), **estado** (vale mientras dura una condición), **error** (situación no deseada) u **opcional** (función que puede no estar).

**Marcas**
- RF-1 (ubicuo): EL SISTEMA permitirá registrar una marca con nombre y tipo (propia o de terceros); el tipo se elige al crear la marca y no se cambia después.
- RF-2 (error): SI el usuario intenta crear o renombrar una marca con un nombre vacío o con solo espacios, ENTONCES EL SISTEMA rechazará la operación e informará que el nombre es obligatorio.
- RF-3 (error): SI el usuario intenta crear o renombrar una marca con un nombre que ya existe, ENTONCES EL SISTEMA rechazará la operación e informará que ya existe una marca con ese nombre.
- RF-4 (evento): CUANDO el usuario pida eliminar una marca, EL SISTEMA pedirá confirmación; si la marca tiene contenido, informará cuántas carpetas (contando todas las subcarpetas en todos los niveles), cuántas prendas (incluidos los conjuntos), cuántas variantes (sin contar las que la app ignora en marcas de terceros) y cuántas fotos se eliminarán, y solo la eliminará junto con todo su contenido cuando el usuario confirme; las prendas que sean piezas se quitan de sus conjuntos según RF-49.

**Carpetas**
- RF-5 (evento): CUANDO el usuario cree una carpeta, EL SISTEMA la ubicará dentro de la marca o de la carpeta que elija.
- RF-6 (ubicuo): EL SISTEMA permitirá anidar carpetas sin límite de profundidad.
- RF-7 (evento): CUANDO el usuario abra una carpeta, EL SISTEMA mostrará sus subcarpetas, sus prendas y la ruta completa separada por ">" (marca > carpeta > subcarpeta).
- RF-8 (error): SI el usuario intenta crear o renombrar una carpeta con un nombre vacío o con solo espacios, ENTONCES EL SISTEMA rechazará la operación e informará que el nombre es obligatorio.
- RF-9 (error): SI el usuario intenta crear o renombrar una carpeta con el mismo nombre que otra dentro del mismo lugar, ENTONCES EL SISTEMA rechazará la operación e informará que ya existe una carpeta con ese nombre.
- RF-10 (evento): CUANDO el usuario renombre una carpeta, EL SISTEMA conservará todo su contenido.
- RF-11 (evento): CUANDO el usuario mueva una carpeta a otro lugar, EL SISTEMA moverá también sus subcarpetas y prendas; las prendas movidas conservan su ficha, sus fotos, sus variantes y sus vínculos con conjuntos. El movimiento es dentro de la misma marca; moverla a otra marca se rechaza (spec 002, RF-31).
- RF-12 (error): SI el usuario intenta mover una carpeta dentro de sí misma o de una de sus subcarpetas, ENTONCES EL SISTEMA rechazará la operación e informará que no es posible.
- RF-13 (error): SI el usuario intenta mover una carpeta a un lugar donde ya existe otra carpeta con ese nombre, ENTONCES EL SISTEMA rechazará la operación e informará que el destino ya tiene una carpeta con ese nombre.
- RF-14 (evento): CUANDO el usuario pida eliminar una carpeta, EL SISTEMA pedirá confirmación aunque la carpeta esté vacía; si tiene contenido, informará cuántas subcarpetas (en todos los niveles), cuántas prendas (incluidos los conjuntos), cuántas variantes (sin contar las que la app ignora en marcas de terceros) y cuántas fotos se eliminarán, y solo la eliminará cuando el usuario confirme; las prendas que sean piezas se quitan de sus conjuntos según RF-49.

**Prendas y fichas**
- RF-15 (evento): CUANDO el usuario cree una prenda de tipo prenda, EL SISTEMA exigirá nombre y carpeta, y permitirá completar descripción y tela, y elegir entre talles numéricos o talle único (RF-58, RF-65).
- RF-16 (error): SI el usuario intenta crear o renombrar una prenda con un nombre vacío o con solo espacios, ENTONCES EL SISTEMA rechazará la operación e informará que el nombre es obligatorio.
- RF-17 (ubicuo): EL SISTEMA permitirá escribir la descripción como texto libre, sin campos obligatorios para medidas, breteles, elásticos u otros detalles.
- RF-18 (ubicuo): EL SISTEMA permitirá asociar hasta cinco fotos a una prenda; las fotos de las variantes no cuentan para ese máximo.
- RF-19 (error): SI el usuario intenta agregar una sexta foto a una prenda, ENTONCES EL SISTEMA rechazará la operación e informará que el máximo es cinco.
- RF-20 (evento): CUANDO el usuario agregue una foto a una prenda o a una variante, EL SISTEMA la comprimirá para que su lado mayor quede de hasta 1600 píxeles, sin agrandar las imágenes menores, y guardará solo la versión comprimida; el archivo original del celular no se modifica ni se borra. La compresión cubre el tamaño del archivo: no hay un máximo de peso aparte.
- RF-21 (evento): CUANDO el usuario agregue o reemplace una foto de una prenda (incluido un conjunto) o de una variante desde un celular, EL SISTEMA le ofrecerá dos acciones separadas, cada una con su propio botón: «Sacar foto», que abre la cámara, y «Elegir de la galería», que abre la galería. Las dos acciones estarán disponibles al cargar la ficha y también en una ficha abierta, tanto para agregar como para reemplazar una foto, y la foto elegida se subirá con las mismas reglas de compresión y de cupo (RF-20, RF-25).
- RF-22 (error): SI el archivo elegido no es una imagen, ENTONCES EL SISTEMA lo rechazará e informará el motivo.
- RF-23 (error): SI la subida de una foto falla o se corta antes de terminar, ENTONCES EL SISTEMA no guardará una foto parcial, informará el motivo del fallo y permitirá reintentar la subida.
- RF-24 (evento): CUANDO el usuario pida eliminar una foto individual de una prenda o de una variante, EL SISTEMA pedirá confirmación y, al confirmar, la eliminará; si la foto era de la prenda, liberará un lugar del cupo de cinco, y si era de una variante, la variante quedará sin foto y el cupo de la prenda no cambiará.
- RF-25 (evento): CUANDO el usuario reemplace una foto individual de una prenda o de una variante, EL SISTEMA guardará la nueva en su lugar, con la misma compresión; en la prenda el total de fotos no cambia y no suma al máximo de cinco, y en una variante tampoco cambia el cupo de la prenda.
- RF-26 (ubicuo): EL SISTEMA permitirá registrar variantes de una prenda de tipo prenda que esté en una marca propia (color o estampa), cada una con nombre y foto opcional. En una prenda de una marca de terceros no ofrecerá variantes al crear ni al editar, y no mostrará la sección de variantes. Las variantes que ya existan en prendas de marcas de terceros se conservan guardadas pero la app las ignora: no se muestran en la ficha, no cuentan como variantes en los conteos de variantes ni en los avisos de borrado; sus fotos sí se cuentan en el aviso de fotos (RF-35) y se borran con la prenda; y no se ofrecen en filtros ni en stock. No habrá vía para exponerlas, aunque la prenda se mueva: no permitirá mover una prenda con variantes de una marca propia a una marca de terceros hasta que las quite, y rechazará siempre el paso de una prenda de terceros a una marca propia mientras tenga variantes guardadas o filas de stock guardadas, porque la app no ofrece forma de borrar ni unas ni otras (no se muestran en la ficha ni se editan): son datos viejos de ejemplo, que en la base de ejemplo de desarrollo se limpian con una base nueva y en una base real, a mano (spec 002, RF-31). La foto de una variante se sube al crear y al editar la variante con la misma compresión y las mismas reglas que la foto de la prenda (RF-20, RF-21, RF-22, RF-23) y no consume el cupo de cinco (RF-18, RF-24, RF-25); si la subida falla, la variante no se guarda y la foto no queda seleccionada en el formulario (RF-67).
- RF-27 (error): SI el usuario intenta crear o renombrar una variante con un nombre vacío o con solo espacios, ENTONCES EL SISTEMA rechazará la operación e informará que el nombre es obligatorio.
- RF-28 (error): SI el usuario intenta crear o renombrar una variante con un nombre que ya usa otra variante de la misma prenda, ENTONCES EL SISTEMA rechazará la operación e informará que esa prenda ya tiene una variante con ese nombre.
- RF-29 (evento): CUANDO el usuario edite una variante, EL SISTEMA permitirá cambiarle el nombre y la foto, y conservará lo que no modificó.
- RF-30 (evento): CUANDO el usuario pida eliminar una variante, EL SISTEMA pedirá confirmación y, al confirmar, eliminará la variante y su foto si tenía.
- RF-67 (error): SI el alta o la edición de una variante falla (por ejemplo, porque la foto elegida no se puede subir), ENTONCES EL SISTEMA mostrará el error en español, no guardará la variante nueva ni los cambios de la variante editada y limpiará el formulario, incluida la foto elegida, de modo que esa foto no se envíe en el siguiente alta o edición; lo que ya estaba guardado no cambia.
- RF-31 (evento): CUANDO el usuario abra una prenda de tipo prenda, EL SISTEMA mostrará su ficha completa: fotos, descripción, tela, talles numéricos o talle único según el modo recordado (RF-65) y, en las marcas propias, variantes.
- RF-32 (evento): CUANDO el usuario edite la ficha de una prenda de tipo prenda, EL SISTEMA guardará los cambios y conservará los datos que no modificó; los campos editables son nombre, descripción, tela, talles y su modo, fotos y, en las marcas propias, variantes.
- RF-33 (evento): CUANDO el usuario vacíe un campo opcional de la ficha de una prenda de tipo prenda (descripción, tela, talles o la foto de una variante), EL SISTEMA lo guardará vacío y no borrará la prenda ni cambiará el resto; si al quitar talles alguno tiene stock, pedirá confirmación e informará cuántas unidades se eliminan; si en la misma edición se quitan varios talles con stock, mostrará un solo aviso con la suma de las unidades de todos esos talles, y si el talle o los talles quitados no tienen stock, no pedirá confirmación (spec 002, RF-28).
- RF-34 (evento): CUANDO el usuario mueva una prenda a otra carpeta, EL SISTEMA la mostrará en la nueva carpeta, dejará de mostrarla en la anterior y conservará su ficha, sus fotos, sus variantes (si las tiene) y sus vínculos con conjuntos; esta regla vale también para un conjunto, que conserva sus piezas, y el movimiento dentro del mismo tipo de marca conserva todo (RF-40). SI el destino es una marca del otro tipo, ENTONCES EL SISTEMA rechazará el movimiento de un conjunto con piezas —de propia a terceros o de terceros a propia— y el de una prenda que es pieza de uno o más conjuntos hasta que se la quite de todos, e informará el motivo en español sin borrar nada, con el mensaje «No se puede mover un conjunto con piezas a una marca de otro tipo.» o «No se puede mover una prenda que es pieza de un conjunto a una marca de otro tipo.»; un conjunto vacío sí se puede mover entre tipos de marca, porque no crea mezcla, y los conjuntos ya mezclados se rigen por RF-68. Las reglas del movimiento de una prenda de tipo prenda con variantes o con filas de stock guardadas entre marcas de distinto tipo quedan en RF-26 y en la spec 002 (RF-31).
- RF-35 (evento): CUANDO el usuario pida eliminar una prenda de tipo prenda, EL SISTEMA pedirá confirmación e informará cuántas variantes (sin contar las que la app ignora en marcas de terceros) y cuántas fotos (incluidas las de esas variantes) se eliminarán; al confirmar, eliminará su ficha, sus variantes y sus fotos, y si la prenda es pieza de conjuntos la quitará de todos ellos, que seguirán existiendo; si algún conjunto se queda sin piezas, se avisará (RF-48).

**Estados vacíos**
- RF-36 (evento): CUANDO el usuario abra una marca sin carpetas, una carpeta sin subcarpetas ni prendas o una prenda sin fotos, EL SISTEMA mostrará un texto en español que lo indique; la prenda sin fotos se mostrará sin imagen o con un placeholder.

**Conjuntos**
- RF-37 (ubicuo): EL SISTEMA tratará un conjunto como una prenda de tipo `conjunto`: vivirá en una carpeta y tendrá nombre, fotos y descripción, y enlazará prendas ya existentes como piezas, sin copiarlas. Su ficha es válida aunque no tenga piezas cuando está en una marca de terceros o cuando quedó vacío (RF-39, RF-48). Se le aplican las reglas de nombre de una prenda (RF-16, RF-53 a RF-57) y las de sus fotos (RF-18 a RF-25); su ficha se edita según RF-46, sus piezas se agregan y se quitan según RF-69, se mueve según RF-34, se archiva según RF-50 y se elimina según RF-47.
- RF-38 (ubicuo): EL SISTEMA no permitirá talles, talle único, stock propio ni variantes en un conjunto: su ficha solo tendrá nombre, descripción y fotos, con el mismo tope de cinco (RF-18) y la misma compresión (RF-20); cuando esté en una marca propia y tenga al menos una pieza de marca propia, mostrará el total calculado de sus piezas propias (spec 002, RF-3).
- RF-39 (evento): CUANDO el usuario cree un conjunto, EL SISTEMA exigirá nombre y carpeta y, si está en una marca propia, al menos una pieza de marca propia; si está en una marca de terceros, permitirá crearlo sin piezas o con piezas de marcas de terceros ya cargadas. SI intenta crearlo en una marca propia sin piezas, ENTONCES lo rechazará con el mensaje «Un conjunto de una marca propia necesita al menos una pieza propia.». Después el conjunto podrá quedar sin piezas si estas se eliminan o se quitan de la ficha (RF-48).
- RF-40 (ubicuo): EL SISTEMA solo permitirá que un conjunto enlace piezas de marcas del mismo tipo que la marca donde vive el conjunto: en una marca propia, solo prendas de marcas propias; en una marca de terceros, solo prendas de marcas de terceros. Las piezas de otro tipo no se ofrecerán al armar el conjunto ni se aceptarán si se intenta agregarlas, salvo las piezas ya existentes en un conjunto mixto heredado (RF-68), que se conservan y se pueden quitar.
- RF-41 (ubicuo): EL SISTEMA permitirá que una misma prenda pertenezca a varios conjuntos a la vez, siempre del mismo tipo de marca que la prenda (RF-40), salvo las piezas ya existentes en un conjunto mixto heredado (RF-68).
- RF-42 (error): SI el usuario intenta agregar un conjunto como pieza de otro conjunto, ENTONCES EL SISTEMA rechazará la operación e informará que un conjunto no puede contener otro conjunto.
- RF-43 (error): SI el usuario intenta agregar a un conjunto una prenda archivada, ENTONCES EL SISTEMA rechazará la operación e informará que primero debe desarchivarla.
- RF-44 (evento): CUANDO el usuario abra una prenda que forma parte de conjuntos, EL SISTEMA mostrará a qué conjuntos pertenece.
- RF-45 (evento): CUANDO el usuario abra un conjunto, EL SISTEMA mostrará su ficha (nombre, fotos y descripción) y sus piezas con su foto.
- RF-46 (evento): CUANDO el usuario edite la ficha de un conjunto, EL SISTEMA permitirá cambiar su nombre, su descripción y sus fotos, conservará las piezas y lo que no modificó, y no ofrecerá talles, talle único, stock propio ni variantes (RF-38). Editar el nombre, la descripción o las fotos no toca las piezas: agregarlas o quitarlas se hace aparte, desde el detalle del conjunto (RF-69).
- RF-47 (evento): CUANDO el usuario pida eliminar un conjunto, EL SISTEMA pedirá confirmación y, al confirmar, eliminará solo su ficha y sus enlaces, sin eliminar las prendas que lo componían.
- RF-48 (evento): CUANDO un conjunto quede sin piezas, EL SISTEMA avisará que está vacío y lo conservará hasta que el usuario decida eliminarlo, tanto en una marca propia como en una de terceros; un conjunto propio que se queda vacío al quitarle su última pieza desde la ficha no se bloquea —no se impide quitar la última pieza ni se obliga a eliminar el conjunto—, y un conjunto de terceros creado sin piezas muestra ese mismo aviso desde el alta.
- RF-49 (evento): CUANDO el usuario confirme eliminar una marca o una carpeta con prendas que son piezas de conjuntos, EL SISTEMA las quitará de todos sus conjuntos, que seguirán existiendo; si algún conjunto queda sin piezas, avisará que quedó vacío (RF-48).
- RF-68 (ubicuo): EL SISTEMA conservará visibles y permitirá abrir tal como están los conjuntos mixtos ya guardados —los que tienen piezas de marcas de distinto tipo—, sin migrarlos ni borrarlos: no les ofrecerá ni aceptará agregar piezas del tipo de marca distinto al de la marca del conjunto (RF-40), sí les permitirá quitar cualquiera de las piezas que ya tienen, y quitar una pieza no borra la prenda, que sigue en su carpeta (RF-47). Un conjunto deja de ser mixto cuando todas sus piezas son del mismo tipo de marca, aunque ese tipo no sea el de la marca del conjunto: si a un conjunto propio solo le quedan piezas de marcas de terceros, o a uno de terceros solo le quedan piezas de marcas propias, se conserva visible y editable, no muestra total ni estado de stock (spec 002, RF-3, RF-4) y no se mueve a una marca de otro tipo, porque tiene piezas (RF-34); si queda sin piezas, se aplica el aviso de RF-48.
- RF-69 (evento): CUANDO el usuario agregue o quite piezas en un conjunto ya creado, EL SISTEMA solo ofrecerá y aceptará agregar prendas del mismo tipo de marca que la marca del conjunto (RF-40), mostrará las piezas heredadas de un conjunto mixto aunque sean de otro tipo y permitirá quitarlas (RF-68); agregar una pieza no borra ni copia la prenda, que sigue en su carpeta, y quitar la última pieza deja el conjunto vacío con el aviso de RF-48. Un conjunto no se puede agregar como pieza de otro conjunto (RF-42).

**Archivo**
- RF-50 (evento): CUANDO el usuario archive una prenda, EL SISTEMA la ocultará de las listas de prendas de las carpetas y la conservará; la prenda se verá en una vista de archivadas, a la que se accede desde Inicio (spec 003, RF-18), desde donde se puede abrir y desarchivar. Esta regla vale también para un conjunto: se archiva y se desarchiva igual, sin archivar sus piezas ni verse afectado si una pieza se archiva. La búsqueda y los filtros sobre las archivadas son de la spec 003.
- RF-51 (ubicuo): EL SISTEMA permitirá archivar solo prendas (incluidos los conjuntos); las marcas y las carpetas no se archivan.
- RF-52 (evento): CUANDO el usuario abra un conjunto con una pieza archivada, EL SISTEMA mostrará esa pieza marcada como archivada, en su lugar.

**Nombres y talles**
- RF-53 (ubicuo): EL SISTEMA permitirá cambiar el nombre de una marca, una carpeta, una prenda (incluido un conjunto) o una variante en cualquier momento, respetando las reglas de nombre y de unicidad de cada caso.
- RF-54 (ubicuo): EL SISTEMA recortará los espacios al inicio y al final de todo nombre (marca, carpeta, prenda y variante) antes de guardarlo y de compararlo.
- RF-55 (ubicuo): EL SISTEMA comparará los nombres sin distinguir mayúsculas de minúsculas y considerará significativas las tildes: "vestidos" y "Vestidos" son el mismo nombre, y "Bebé" y "Bebe" son distintos. Esta comparación se usa en los controles de nombre repetido de marca, de carpeta del mismo lugar y de variante de la misma prenda; en las prendas no se controlan nombres repetidos.
- RF-56 (ubicuo): EL SISTEMA aceptará nombres de hasta 80 caracteres, con tildes, ñ y símbolos, y los guardará y mostrará tal cual se escribieron.
- RF-57 (error): SI un nombre supera los 80 caracteres, ENTONCES EL SISTEMA rechazará la operación e informará que el máximo es 80 caracteres.
- RF-58 (ubicuo): EL SISTEMA registrará los talles de una prenda de tipo prenda como números enteros positivos, opcionales y sin repetir, o como talle único (RF-65), y los mostrará de menor a mayor; una prenda es numérica o de talle único, nunca las dos; los talles son de la prenda y no de la variante, un conjunto no tiene talles ni talle único y las cantidades por variante y talle son de la spec 002.

**Autoría y cambios**
- RF-59 (ubicuo): EL SISTEMA no registrará ni mostrará quién creó o editó una marca, una carpeta, una prenda o una variante, y no mantendrá un historial de cambios.

**Visor de fotos**
- RF-60 (evento): CUANDO el usuario toque una foto de una prenda (incluido un conjunto) o la foto de una variante, EL SISTEMA abrirá un visor a pantalla completa con esa foto, mostrando la versión guardada de hasta 1600 píxeles (RF-20) y no su miniatura.
- RF-61 (evento): CUANDO el visor esté abierto, EL SISTEMA mostrará un botón «Cerrar» que, al tocarlo, cerrará el visor y devolverá al usuario a la ficha desde la que lo abrió. El botón «Cerrar» y los controles anterior y siguiente quedarán siempre visibles y por encima de la foto, y recibirán el toque con cualquier nivel de ampliación (RF-63): la foto ampliada no los tapa ni se queda con el toque.
- RF-62 (estado): MIENTRAS el visor muestra una foto de una prenda o de un conjunto que tiene más de una foto, EL SISTEMA ofrecerá pasar a la foto anterior y a la siguiente en el mismo orden en que se muestran en la ficha, y al usarlos mostrará esa foto sin cerrar el visor.
- RF-63 (evento): CUANDO el usuario amplíe o reduzca la foto con dos dedos en el celular, EL SISTEMA respetará esa ampliación dentro del visor, sin cerrarlo y sin cambiar de foto.

**Carga de talles y talle único**
- RF-64 (evento): CUANDO el usuario cargue los talles de una prenda, EL SISTEMA le permitirá escribir un número y tocar «Agregar» para sumarlo, sin separadores ni comas, mostrará cada talle como una etiqueta que se puede quitar, ofrecerá atajos para 85, 90, 95, 100, 105, 110 y 115 y abrirá el teclado numérico en el campo. Los atajos solo agregan el talle si no está y no reemplazan el ingreso libre de cualquier entero positivo. SI el número escrito es 0, negativo, decimal o texto, ENTONCES EL SISTEMA no lo agregará e informará que debe ser un entero positivo.
- RF-65 (ubicuo): EL SISTEMA ofrecerá la opción «Talle único» en una prenda de tipo prenda; al elegirla y confirmar el cambio (RF-66), la prenda deja de tener talles numéricos y se borran sus etiquetas, y no se podrán agregar talles mientras esté activa; al volver a los talles numéricos y confirmar, se borra la columna «Único» y la ficha queda sin talles, para cargarlos de nuevo. La prenda recuerda si es numérica o de talle único al reabrir la ficha y al actualizar la app (RNF-3). Una prenda es numérica o de talle único, nunca las dos; un conjunto no tiene ninguna de las dos.
- RF-66 (evento): CUANDO el usuario cambie el modo de talles de una prenda de tipo prenda, EL SISTEMA pedirá una sola confirmación e informará cuántas unidades de stock se pierden (spec 002, RF-34); al confirmar, borrará los talles numéricos con sus etiquetas y todas las filas y cantidades del modo anterior, y la tabla de stock mostrará el nuevo modo vacío; al cancelar no cambiará nada. Al volver de «Talle único» a numérico se borra la columna «Único» y su stock, y la ficha queda sin talles. Los talles y las cantidades borrados no reaparecen al volver al modo anterior.

## Requisitos no funcionales
- RNF-1: EL SISTEMA se podrá usar con comodidad en la pantalla de un celular Android de 390 píxeles de ancho, sin necesidad de ampliar ni de desplazarse de costado, con botones de al menos 44 píxeles.
- RNF-2: EL SISTEMA mostrará una carpeta con 500 prendas con fotos, incluidas las primeras 10 miniaturas, en 3 segundos o menos, medido en el Android real del taller con la conexión Wi-Fi del local y con los datos ya cargados.
- RNF-3: EL SISTEMA no perderá datos ya guardados cuando se actualice la aplicación; se prueba actualizando con marcas, carpetas, prendas, fotos y conjuntos ya cargados —entre ellas una prenda numérica y una de talle único, con sus talles y su modo—, y verificando que todo sigue igual, incluido el modo de talles y que las variantes ignoradas de marcas de terceros siguen ignoradas.
- RNF-4: Todos los textos de la interfaz estarán en español.

## Casos límite
- Nombre vacío o con solo espacios en una marca, una carpeta, una prenda o una variante.
- Nombre con espacios al inicio o al final: se guarda recortado; si al recortarlo queda vacío, se rechaza.
- Nombre de exactamente 80 caracteres (se acepta) y de 81 (se rechaza).
- Nombres con tildes, ñ y símbolos (por ejemplo, "Ñandú Béis 100 %"): se guardan y se muestran tal cual.
- Nombres que difieren solo en mayúsculas ("Vestidos" y "vestidos"): se consideran repetidos en marca, carpeta del mismo lugar y variante de la misma prenda; "Bebé" y "Bebe" son distintos; dos prendas pueden llamarse igual, incluso en la misma carpeta.
- Marca sin carpetas; carpeta vacía; prenda sin fotos.
- Mover una carpeta a su propia subcarpeta (ciclo).
- Mover una carpeta a un lugar que ya tiene otra carpeta con el mismo nombre.
- Árbol de 10 a 20 niveles de profundidad.
- Eliminar una carpeta con muchas subcarpetas y prendas.
- Eliminar una marca con muchas carpetas y prendas: el conteo suma todas las subcarpetas de todos los niveles.
- Eliminar una marca vacía o una carpeta vacía: también pide confirmación.
- Eliminar una marca o una carpeta con prendas que son piezas de conjuntos, incluido el caso de dejar conjuntos vacíos.
- Intento de agregar una sexta foto a una prenda, incluido un conjunto.
- Foto con lado mayor menor a 1600 píxeles (no se agranda) y mayor a 1600 (se reduce).
- Foto que falla o se corta a mitad de la subida por mala conexión.
- Archivo elegido que no es una imagen.
- Agregar o reemplazar una foto en una prenda, un conjunto o una variante: «Sacar foto» abre la cámara y «Elegir de la galería» abre la galería; cada botón hace solo lo suyo y ninguno abre la opción del otro.
- Agregar una foto al crear una ficha: los dos botones están antes de guardar, y en un conjunto se comportan igual que en una prenda.
- Visor ampliado: con la foto en 1×, 2× y 4×, «Cerrar», «anterior» y «siguiente» siguen visibles y reciben el toque; al tocar «Cerrar» con cualquier ampliación, el visor se cierra y vuelve a la ficha.
- Eliminar o reemplazar la única foto de una variante: la variante queda sin foto y el cupo de la prenda no cambia.
- Reemplazar una foto de una prenda que ya tiene cinco.
- Variante sin foto; renombrar una variante con el nombre de otra de la misma prenda.
- Variante nueva con una foto sacada con la cámara: se guarda con su foto, que no consume el cupo de la prenda.
- Variante nueva con una foto elegida de la galería: se guarda igual que con la cámara.
- Variante existente a la que se le agrega o se le cambia la foto desde la ficha abierta: el cambio se guarda y el cupo de la prenda no cambia.
- Alta o edición de una variante que falla (archivo inválido o subida cortada): se muestra el error, no se guarda la variante ni el cambio, y el formulario y la foto elegida quedan limpios; la ficha sigue como estaba.
- Después de un alta fallida con foto, crear una variante sin foto: la variante nueva queda sin foto y no hereda la foto del intento fallido.
- Foto de una prenda, de un conjunto y de una nota: se suben y se guardan igual que antes; la falla es solo del alta y de la edición de variantes.
- Prenda sin talles; talles cargados desordenados o repetidos.
- Escribir 90 y tocar «Agregar»: se suma como etiqueta; escribirlo otra vez no lo duplica.
- Usar un atajo (por ejemplo, 95): agrega 95 si no está y el ingreso libre de otro número sigue disponible.
- Talle inválido (0, negativo, decimal o texto): se rechaza y se pide un entero positivo.
- Quitar la etiqueta de un talle sin stock: no pide confirmación; si tiene stock, pide confirmación e informa las unidades (spec 002, RF-28).
- Prenda de talle único: no se pueden agregar talles numéricos y la tabla de stock muestra una sola columna «Único» (spec 002, RF-33).
- Cambio de numérico a único con stock: pide una sola confirmación e informa la suma; al confirmar se borran los talles numéricos y sus etiquetas y todas las filas y cantidades del modo anterior, y la ficha queda sin talles con la columna «Único» vacía; al cancelar, todo sigue igual.
- Cambio de único a numérico con stock: pide una sola confirmación e informa la suma; al confirmar se borra la columna «Único» y su stock, y la ficha queda sin talles para cargarlos de nuevo; al cancelar, todo sigue igual.
- Cambio de modo con variantes y con la fila «Sin variante»: la confirmación informa la suma de todas las cantidades del modo anterior, incluidas las de «Sin variante», y al confirmar se borran esas filas y cantidades; las variantes siguen existiendo y el nuevo modo se ve vacío.
- Volver al modo anterior después de un cambio: los talles borrados no reaparecen y sus cantidades no se recuperan.
- Cambio de modo de talles sin stock: el aviso informa 0 unidades y no hay cantidades que borrar.
- Conjunto: no ofrece talles ni «Talle único».
- Prenda de marca de terceros: la sección de variantes no aparece ni al crear ni al editar; una variante de ejemplo cargada antes no se muestra en la ficha, no cuenta como variante en los conteos de variantes ni en los avisos de borrado —sus fotos sí se cuentan en el aviso de fotos y se borran con la prenda— y no se ofrece en filtros ni en stock.
- Intento de mover a una marca de terceros una prenda propia con variantes: se rechaza y se informa que primero debe quitarlas, aunque el stock esté en 0.
- Intento de mover a una marca propia una prenda de terceros con variantes o filas de stock de ejemplo: se rechaza siempre mientras tenga unas u otras guardadas y se informa que no hay forma de quitarlas desde la app (son datos viejos de ejemplo: en la base de ejemplo de desarrollo se limpian con una base nueva y en una base real, a mano), aunque el stock esté en 0 y la app ignore esas variantes mientras la prenda siga en terceros.
- Conjunto con una sola pieza.
- Crear un conjunto sin piezas: se rechaza en una marca propia; en una de terceros se crea igual, y su ficha vacía es válida con el aviso de conjunto vacío.
- Conjunto de terceros con una pieza de terceros agregada después del alta.
- Quitar la última pieza de un conjunto propio o de uno de terceros: se conserva con el aviso de conjunto vacío y no se bloquea.
- Conjunto con piezas del mismo tipo de marca: uno de marca propia con piezas propias y uno de marca de terceros con piezas de terceros.
- Intento de agregar una pieza propia a un conjunto de una marca de terceros y una pieza de terceros a un conjunto de una marca propia: no se ofrece ni se acepta.
- Prenda que pertenece a dos conjuntos del mismo tipo de marca.
- Conjunto ya creado al que se le agrega una pieza del mismo tipo y se le quita otra: la prenda agregada no se borra ni se copia —sigue en su carpeta—, la quitada tampoco se borra y el conjunto conserva su ficha; un conjunto no se acepta como pieza.
- Conjunto mixto heredado (piezas de marcas de distinto tipo): se abre y se ve como está; agregarle una pieza del otro tipo se rechaza, quitarle las que tiene se permite; deja de ser mixto cuando todas sus piezas son del mismo tipo de marca, aunque no sea el de su marca, y si queda vacío se avisa.
- Conjunto propio al que solo le quedan piezas de marcas de terceros y conjunto de terceros al que solo le quedan piezas de marcas propias: se conservan visibles, no muestran total ni estado de stock y no se mueven a una marca de otro tipo.
- Intento de crear en una marca propia un conjunto sin piezas: se rechaza con el mensaje «Un conjunto de una marca propia necesita al menos una pieza propia.».
- Intento de mover a una marca de otro tipo un conjunto con piezas: se rechaza con el mensaje «No se puede mover un conjunto con piezas a una marca de otro tipo.» y no se borra nada; un conjunto vacío sí se mueve entre tipos de marca.
- Intento de mover a una marca de otro tipo una prenda que es pieza de uno o más conjuntos: se rechaza con el mensaje «No se puede mover una prenda que es pieza de un conjunto a una marca de otro tipo.» hasta quitarla de todos ellos.
- Conjunto de terceros vacío en Inicio, en la búsqueda y con un filtro de estado: aparece como «Conjunto» sin etiqueta de stock, y con el filtro de estado no aparece.
- Intento de agregar un conjunto como pieza de otro conjunto.
- Intento de cargar un talle, un talle único, un stock o una variante en un conjunto.
- Eliminar una prenda que es pieza de uno o de varios conjuntos, incluido el caso de dejarlos vacíos.
- Archivar una prenda que es pieza de un conjunto, e intentar agregarla después a un conjunto nuevo.
- Archivar un conjunto: se oculta de la carpeta, se ve en archivadas y sus piezas no se archivan.
- Eliminar un conjunto que tiene piezas.
- Vaciar un campo opcional de la ficha (descripción, tela o talles).
- Prenda con una sola foto: el visor se abre a pantalla completa y no ofrece anterior ni siguiente.
- Prenda o conjunto con varias fotos: anterior y siguiente cambian la foto sin cerrar el visor.
- Foto de una variante: se abre en el visor y, como es una sola, no hay anterior ni siguiente.
- Foto vertical y foto horizontal en el visor: cada una se ve completa a pantalla completa, sin recortes.
- Ampliar con dos dedos y volver al tamaño normal, y cerrar el visor después del zoom: la ficha sigue mostrándose como estaba.
- Foto de un conjunto abierta desde su ficha: el visor muestra la versión guardada de hasta 1600 píxeles, igual que en una prenda.

## Fuera de alcance
- Cantidades de stock por variante y talle (spec 002).
- Búsqueda y filtros (spec 003).
- Lista de insumos y notas con fotos (spec 004).
- Instalación como app, uso compartido entre dos celulares y edición simultánea de la misma ficha por dos personas (spec 005); esta spec asume un solo dispositivo a la vez.
- Publicación en internet, uso sin conexión, inicio de sesión, historial de cambios y exportación a PDF.
- Papelera: eliminar es definitivo y archivar solo existe para prendas (incluidos los conjuntos); las marcas y las carpetas no se archivan.

## Relación con las specs 002 y 003
- Un conjunto de marca de terceros no tiene stock propio, variantes ni talles, así que no muestra total ni estado de stock, esté vacío o con piezas: las piezas de terceros no aportan stock (spec 002, RF-3, RF-4, RF-20). Un conjunto de marca propia solo tiene piezas propias —salvo las piezas ya existentes en un conjunto mixto heredado (RF-68)—, así que, mientras tenga al menos una pieza propia, su total calculado sigue siendo el mínimo de esas piezas; si un conjunto propio solo conserva piezas de marcas de terceros, no muestra total ni estado de stock (spec 002, RF-3, RF-4).
- Los conjuntos de terceros, incluidos los vacíos, siguen apareciendo en Inicio, en la búsqueda y en los filtros como un resultado más, no archivados, con la etiqueta «Conjunto» y sin etiqueta de estado; con un filtro de estado activo no aparecen (spec 003, RF-25, RF-26, RF-30). La búsqueda, los filtros y las etiquetas no cambian.

## Criterios de finalización
- [x] Se puede crear una marca, bajar tres niveles de carpetas y cargar una prenda con cinco fotos y dos variantes.
- [x] Se puede crear un conjunto como prenda de tipo conjunto en una carpeta, con nombre, fotos y descripción, y sin talles ni variantes ni stock propio.
- [x] En una marca propia, crear un conjunto sin piezas se rechaza con «Un conjunto de una marca propia necesita al menos una pieza propia.» y con una pieza propia se crea; en una marca de terceros se crea sin piezas o con piezas de terceros, y su ficha vacía es válida.
- [x] Al quitarle la última pieza, el conjunto —de marca propia o de terceros— se conserva con el aviso de conjunto vacío, y un conjunto propio vacío no se bloquea.
- [x] Un conjunto solo ofrece y acepta piezas del mismo tipo de marca que su marca —salvo las piezas ya existentes en un conjunto mixto heredado (RF-68)—, y una misma prenda aparece en dos conjuntos de ese tipo; el intento de mezclar tipos se rechaza.
- [x] Un conjunto mixto heredado se conserva visible, no acepta piezas del otro tipo y permite quitar las que tiene; deja de ser mixto cuando todas sus piezas son del mismo tipo de marca y, si solo le quedan del otro tipo, no muestra total ni estado de stock ni se mueve a una marca de otro tipo; si queda vacío, avisa.
- [x] Agregar y quitar piezas en un conjunto ya creado: se agregan solo del mismo tipo de marca, las heredadas se pueden quitar, agregar no borra la prenda y quitar la última deja el conjunto vacío con su aviso; un conjunto no se acepta como pieza.
- [x] Mover a una marca de otro tipo un conjunto con piezas o una prenda que es pieza de conjuntos se rechaza con el mensaje «No se puede mover un conjunto con piezas a una marca de otro tipo.» o «No se puede mover una prenda que es pieza de un conjunto a una marca de otro tipo.»; un conjunto vacío sí se mueve y el movimiento dentro del mismo tipo conserva todo.
- [x] Un conjunto de terceros vacío aparece en Inicio y en la búsqueda como «Conjunto» y sin etiqueta de stock, y con un filtro de estado no aparece.
- [x] Se puede editar, mover y archivar un conjunto como una prenda, y sus piezas no se modifican.
- [x] El intento de agregar una sexta foto se rechaza con un mensaje que indica que el máximo es cinco, también en un conjunto.
- [x] Una foto subida queda con un lado mayor de hasta 1600 píxeles, una foto menor no se agranda y el archivo original del celular sigue intacto.
- [x] Una subida cortada no deja ninguna foto parcial y se puede reintentar.
- [x] Eliminar y reemplazar una foto individual funcionan con confirmación; eliminar la foto de una variante la deja sin foto y no libera cupo de la prenda.
- [x] Los nombres vacíos se rechazan con el mensaje de que el nombre es obligatorio en marca, carpeta, prenda y variante.
- [x] Un nombre de 81 caracteres se rechaza con el máximo de 80, y "Ñandú Béis 100 %" se guarda y se muestra igual.
- [x] Un nombre con espacios al inicio o al final se guarda recortado, y "vestidos" se rechaza como repetido de "Vestidos" en marca, carpeta y variante; "Bebé" y "Bebe" se aceptan.
- [x] Crear o renombrar con un nombre repetido se rechaza en marca, en carpeta del mismo lugar y en variante de la misma prenda.
- [x] Mover una carpeta a un destino con una carpeta homónima se rechaza, igual que moverla dentro de sí misma.
- [x] Un árbol de 10 a 20 niveles se navega completa y el conteo al borrar incluye todas las subcarpetas.
- [x] Eliminar una marca o una carpeta vacía pide confirmación; con contenido informa carpetas, prendas, variantes y fotos antes de borrar.
- [x] Eliminar una marca o una carpeta que contiene piezas las quita de sus conjuntos y avisa si alguno queda vacío.
- [x] La confirmación de borrar una prenda informa cuántas variantes y cuántas fotos (incluidas las de las variantes) se eliminan.
- [x] Eliminar una prenda que es pieza la quita de todos sus conjuntos; el conjunto sigue existiendo y avisa si queda vacío.
- [x] Eliminar un conjunto no elimina ninguna de sus piezas.
- [x] Intentar anidar un conjunto dentro de otro se rechaza, y una pieza archivada se ve marcada y no se puede agregar a un conjunto nuevo.
- [x] Archivar una prenda la oculta de la lista de su carpeta, se ve en la vista de archivadas y se puede desarchivar; un conjunto con una pieza archivada la sigue mostrando marcada.
- [x] Mover una prenda o una carpeta conserva fichas, fotos, variantes y vínculos con conjuntos.
- [x] Renombrar marca, carpeta, prenda y variante funciona, y vaciar un campo opcional no borra la prenda.
- [x] Los talles se muestran de menor a mayor, sin repetir, y no dependen de la variante; un conjunto no tiene talles.
- [x] Los talles se cargan de a uno con «Agregar»; cada uno es una etiqueta que se puede quitar; los atajos 85 a 115 solo agregan y el campo abre el teclado numérico.
- [x] Una prenda es numérica o de talle único: «Talle único» excluye los talles numéricos y no se pueden agregar mientras está activo; un conjunto no tiene ninguno de los dos.
- [x] Una prenda de tipo prenda recuerda si es numérica o de talle único al reabrir la ficha y después de actualizar la app, y muestra el modo recordado.
- [x] Cambiar de modo de talles pide una sola confirmación, informa cuántas unidades de stock se pierden y, al confirmar, borra los talles numéricos y sus etiquetas y todas las filas y cantidades del modo anterior (o la columna «Único»), y la ficha queda sin talles; cancelar no cambia nada y volver al modo anterior no recupera talles ni cantidades.
- [x] Una prenda de marca de terceros no ofrece la sección de variantes ni al crear ni al editar; una variante de ejemplo cargada antes queda ignorada: no se muestra en la ficha, no cuenta como variante en los conteos de variantes ni en los avisos de borrado —sus fotos sí se cuentan en el aviso de fotos y se borran con la prenda— y no se ofrece en filtros ni en stock.
- [x] Mover a una marca de terceros una prenda propia con variantes se rechaza hasta quitarlas, aunque el stock esté en 0; mover a una marca propia una prenda de terceros con variantes o filas de stock guardadas se rechaza siempre, porque no hay forma de quitarlas en la app.
- [x] Marca sin carpetas, carpeta vacía y prenda sin fotos muestran un texto en español; la prenda sin fotos usa un placeholder.
- [x] Tocar una foto de una prenda (incluido un conjunto) o de una variante abre el visor a pantalla completa con la versión guardada de hasta 1600 píxeles, no la miniatura.
- [x] El botón «Cerrar» del visor vuelve a la ficha desde la que se abrió.
- [x] Con más de una foto, anterior y siguiente cambian la foto mostrada sin cerrar el visor.
- [ ] En el celular, la foto del visor se amplía y se reduce con dos dedos, sin cerrar el visor.
- [ ] RNF-2 medido en el Android real del taller: 500 prendas cargadas, primeras 10 miniaturas en 3 segundos o menos.
- [x] En la vista de 390 píxeles no hay desplazamiento de costado y los botones miden al menos 44 píxeles.
- [x] Actualizar la app con datos cargados conserva marcas, carpetas, prendas, fotos y conjuntos.
- [x] Actualizar la app con datos cargados conserva además el modo de talles de una prenda y las variantes ignoradas de marcas de terceros siguen ignoradas.
- [x] La tabla de trazabilidad está completa: cada RF tiene su test o su prueba manual.
- [ ] No quedan dudas abiertas (revisión de QA en curso).
- [ ] RF-21 probado en el Android real: al agregar una foto en una prenda, un conjunto y una variante hay dos botones separados, «Sacar foto» abre la cámara y «Elegir de la galería» abre la galería; lo mismo al reemplazar una foto desde una ficha abierta.
- [ ] RF-61 probado en el Android real: con la foto ampliada 2× y 4×, «Cerrar» sigue visible por encima de la foto y cierra el visor; «anterior» y «siguiente» también responden con zoom.
- [ ] El test de contrato de `frontend/js/api.js` comprueba que `createVariant` y `updateVariant` suben la foto con `readResponse(await fetch(...))` (no existe el patrón `readResponse(fetch(`) y que `sendPhoto`, `createSet` y `createNote` siguen esperando la respuesta (RF-26, RF-67).
- [ ] RF-26 y RF-67 probados en el Android real: una variante nueva con foto de cámara y otra con foto de galería se guardan sin error, agregar o cambiar la foto de una variante existente también se guarda, y si la subida falla se informa, la variante no se guarda, el formulario y la foto elegida quedan limpios y la siguiente variante sin foto no hereda la anterior.

### Trazabilidad RF → test o prueba manual

| RF | Verificación |
| --- | --- |
| RF-1 | Test: crear una marca propia y una de terceros. Manual: al editar, el tipo no se puede cambiar. |
| RF-2 | Test: crear y renombrar marca con "" y con "   " → error "el nombre es obligatorio". |
| RF-3 | Test: crear y renombrar marca con un nombre existente, incluso con otra combinación de mayúsculas → error "ya existe una marca con ese nombre". |
| RF-4 | Test: borrar marca vacía pide confirmación; borrar marca con 3 niveles informa carpetas, prendas, variantes (sin las ignoradas en marcas de terceros) y fotos, y no borra sin confirmar; las piezas se quitan de sus conjuntos y se avisa si alguno queda vacío. |
| RF-5 | Test: crear carpeta dentro de una marca y dentro de otra carpeta. |
| RF-6 | Test: crear 20 niveles de carpetas y abrir el último. |
| RF-7 | Test: abrir carpeta muestra subcarpetas, prendas y la ruta "Marca > Carpeta > Subcarpeta". Manual: revisar el texto en 390 px. |
| RF-8 | Test: carpeta con nombre vacío o solo espacios → error "el nombre es obligatorio". |
| RF-9 | Test: crear y renombrar carpeta con nombre repetido en el mismo lugar, incluso con otra combinación de mayúsculas → error; el mismo nombre en otra rama se acepta. |
| RF-10 | Test: renombrar carpeta con subcarpetas y prendas y comprobar que todo sigue. |
| RF-11 | Test: mover carpeta con subcarpetas y prendas; todo aparece en el destino y las prendas conservan ficha, fotos, variantes y vínculos con conjuntos. |
| RF-12 | Test: mover carpeta dentro de sí misma y dentro de una subcarpeta → error. |
| RF-13 | Test: mover carpeta a un destino que ya tiene una con ese nombre → error. |
| RF-14 | Test: borrar carpeta vacía pide confirmación; con contenido informa subcarpetas de todos los niveles, prendas, variantes (sin las ignoradas en marcas de terceros) y fotos; las piezas se quitan de sus conjuntos. |
| RF-15 | Test: crear prenda sin nombre o sin carpeta → error; con ambos se guarda con descripción, tela y talles numéricos o talle único. |
| RF-16 | Test: prenda con nombre vacío o solo espacios → error "el nombre es obligatorio". |
| RF-17 | Test: descripción larga con saltos de línea se guarda y se muestra completa. |
| RF-18 | Test: cargar cinco fotos en una prenda y una en una variante; la variante no consume cupo; un conjunto acepta cinco fotos. |
| RF-19 | Test: agregar la sexta foto a una prenda y a un conjunto → error "el máximo es cinco". |
| RF-20 | Test: foto de 3000 px queda en 1600 px de lado mayor; foto de 800 px queda igual; el archivo del celular sigue intacto. |
| RF-21 | Manual: en el Android real, con dos botones separados, «Sacar foto» abre la cámara y «Elegir de la galería» abre la galería, en prenda, conjunto y variante, al agregar y al reemplazar desde una ficha abierta. Test de contrato: `frontend/index.html` tiene dos inputs por contexto, uno con `capture="environment"` y otro sin `capture` (T11). |
| RF-22 | Test: subir un PDF o un .txt → error con el motivo. |
| RF-23 | Test: cortar la subida a mitad → no queda foto y el reintento funciona. |
| RF-24 | Test: eliminar una foto de prenda libera un lugar del cupo; eliminar la foto de una variante la deja sin foto y no libera cupo de la prenda. |
| RF-25 | Test: reemplazar una foto de una prenda con cinco cargadas (siguen cinco) y reemplazar la foto de una variante (no suma al máximo de la prenda). |
| RF-26 | Test: crear una variante con nombre y sin foto, y otra con foto en una prenda de marca propia; en una prenda de marca de terceros la sección de variantes no se ofrece al crear ni al editar y una variante guardada antes queda ignorada (no se muestra en la ficha, no cuenta como variante en los conteos de variantes ni en los avisos de borrado —sus fotos sí se cuentan en el aviso de fotos y se borran con la prenda— y no se ofrece en filtros ni en stock); mover una prenda propia con variantes a una marca de terceros se rechaza hasta quitarlas y mover una prenda de terceros con variantes o filas de stock de ejemplo a una marca propia se rechaza siempre, porque no hay forma de quitarlas en la app, así que no hay vía para exponerlas. La foto de variante conserva la compresión y el cupo de la prenda al crear y al editar. Test de contrato: `createVariant` y `updateVariant` suben la foto esperando la respuesta, con `readResponse(await fetch(...))` (T19). Manual en el Android real: variante con foto de cámara y con foto de galería, y foto agregada a una variante existente (T19). |
| RF-27 | Test: variante con nombre vacío o solo espacios → error "el nombre es obligatorio". |
| RF-28 | Test: crear y renombrar variante con un nombre ya usado en la prenda, incluso con otra combinación de mayúsculas → error; el mismo nombre en otra prenda se acepta. |
| RF-29 | Test: renombrar una variante y cambiarle la foto sin tocar descripción ni talles. |
| RF-30 | Test: eliminar una variante pide confirmación, borra su foto y deja las demás variantes. |
| RF-31 | Test: abrir una prenda de tipo prenda muestra fotos, descripción, tela, talles numéricos o talle único según el modo recordado, y variantes. |
| RF-32 | Test: editar nombre, descripción, tela, talles y su modo, fotos y variantes; lo no tocado queda igual. |
| RF-33 | Test: vaciar descripción, tela y talles; la prenda sigue existiendo y el resto no cambia; quitar un talle con stock pide confirmación e informa las unidades, varios talles con stock en la misma edición dan un solo aviso con la suma y un talle sin stock se quita sin confirmación (spec 002, RF-28). |
| RF-34 | Test: mover prenda con fotos, variantes y dos conjuntos dentro de marcas del mismo tipo: ficha y vínculos se conservan; el movimiento con variantes entre marcas de distinto tipo se rechaza (RF-26, spec 002, RF-31); mover un conjunto conserva sus piezas; mover a una marca de otro tipo un conjunto con piezas se rechaza con «No se puede mover un conjunto con piezas a una marca de otro tipo.» y un conjunto vacío se mueve; mover una prenda que es pieza de conjuntos a una marca de otro tipo se rechaza con «No se puede mover una prenda que es pieza de un conjunto a una marca de otro tipo.» hasta quitarla de todos. |
| RF-35 | Test: eliminar prenda con 2 variantes y 3 fotos (una de variante): el aviso dice 2 variantes y 3 fotos; tras confirmar no queda nada; una variante ignorada en una marca de terceros no suma al conteo. |
| RF-36 | Manual: marca sin carpetas, carpeta vacía y prenda sin fotos muestran texto en español; la prenda sin fotos usa placeholder. |
| RF-37 | Test: crear un conjunto con nombre, carpeta, fotos y descripción; se guarda como prenda de tipo conjunto y enlaza piezas sin copiarlas. En una marca de terceros se crea sin piezas y su ficha vacía es válida (RF-39); un conjunto al que se le quitan todas las piezas conserva su ficha válida (RF-48). |
| RF-38 | Test: la ficha de un conjunto no ofrece talles ni talle único ni variantes ni campos de stock propio; intentar cargarle un talle, un talle único o una variante se rechaza; solo muestra el total calculado de sus piezas propias (spec 002, RF-3). |
| RF-39 | Test: en una marca propia, crear un conjunto sin piezas → error «Un conjunto de una marca propia necesita al menos una pieza propia.» y con una pieza propia se crea; en una marca de terceros, sin piezas se crea y su ficha vacía es válida, y con una pieza de terceros también. |
| RF-40 | Test: una pieza de marca de terceros en un conjunto de marca propia no se ofrece ni se acepta; una pieza de marca propia en un conjunto de terceros, tampoco; un conjunto solo acepta piezas de su mismo tipo de marca, salvo las ya existentes en un conjunto mixto heredado, que se conservan y se pueden quitar (RF-68). |
| RF-41 | Test: la misma prenda aparece en dos conjuntos de marcas propias y en dos de marcas de terceros. |
| RF-42 | Test: agregar un conjunto como pieza → error "un conjunto no puede contener otro conjunto". |
| RF-43 | Test: agregar una prenda archivada a un conjunto nuevo → error; tras desarchivarla se puede. |
| RF-44 | Test: abrir una prenda que está en dos conjuntos muestra ambos. |
| RF-45 | Test: abrir un conjunto muestra su ficha (nombre, fotos y descripción) y sus piezas con su foto. |
| RF-46 | Test: editar nombre, descripción y fotos de un conjunto; las piezas y lo no tocado quedan igual y no hay campos de talle, talle único ni variante. Editar nombre, descripción o fotos no modifica las piezas. |
| RF-47 | Test: eliminar un conjunto y comprobar que sus prendas siguen en sus carpetas. |
| RF-48 | Test: quitar la última pieza de un conjunto propio y de uno de terceros → aviso de conjunto vacío y el conjunto sigue; un conjunto de terceros creado sin piezas muestra el aviso desde el alta. |
| RF-49 | Test: eliminar una marca y una carpeta con prendas que son piezas → se quitan de sus conjuntos y se avisa si quedan vacíos. |
| RF-50 | Test: archivar una prenda la oculta de la lista de su carpeta, se ve en la vista de archivadas —a la que se accede desde Inicio— y se desarchiva; archivar un conjunto no archiva sus piezas. |
| RF-51 | Test: la interfaz no ofrece archivar en marcas ni en carpetas. |
| RF-52 | Test: en un conjunto con una pieza archivada, la pieza se ve marcada como archivada y el conjunto la sigue mostrando. |
| RF-53 | Test: renombrar marca, carpeta, prenda, conjunto y variante; cada cambio se guarda. |
| RF-54 | Test: " Vestidos " se guarda como "Vestidos"; un nombre de solo espacios se rechaza en marca, carpeta, prenda y variante. |
| RF-55 | Test: "vestidos" y "Vestidos" se rechazan como repetidos en marca, carpeta del mismo lugar y variante de la misma prenda; "Bebé" y "Bebe" se aceptan; dos prendas con el mismo nombre se aceptan. |
| RF-56 | Test: "Ñandú Béis 100 %" se guarda y se muestra exactamente igual. |
| RF-57 | Test: nombre de 81 caracteres → error "el máximo es 80"; el de 80 se acepta. |
| RF-58 | Test: cargar 90, 85 y 95 → se muestran 85, 90, 95; un repetido no se duplica; sin talles la prenda se ve sin talles; una prenda de talle único no acepta talles numéricos; un conjunto no tiene talles ni talle único. |
| RF-59 | Test: ninguna pantalla muestra autor ni historial, y no hay campo de autor en las altas. |
| RF-60 | Manual: tocar la foto de una prenda, de un conjunto y de una variante; el visor la muestra a pantalla completa con la versión guardada de hasta 1600 px, no la miniatura. Revisar a 390 px y en el Android real. |
| RF-61 | Manual: abrir el visor y tocar «Cerrar»; se vuelve a la ficha desde la que se abrió y sus fotos siguen igual. Manual en el Android real: con la foto ampliada 2× y 4×, «Cerrar» sigue visible por encima de la foto y cierra el visor, y «anterior» y «siguiente» también reciben el toque. Verificación en Chrome DevTools con `transform` aplicado (T12). |
| RF-62 | Manual: con dos o más fotos, usar anterior y siguiente y comprobar que cambia la foto sin cerrar el visor, en el orden de la ficha; con una sola foto los controles no aparecen. |
| RF-63 | Manual: en el Android real, ampliar la foto con dos dedos y volver a reducir; el visor sigue abierto y en la misma foto. |
| RF-64 | Test: escribir 90 y tocar «Agregar» suma 90; volver a agregarlo no lo duplica; un atajo agrega su talle solo si no está y el ingreso libre de otro número sigue; 0, negativo, decimal y texto se rechazan con el mensaje de que debe ser un entero positivo. Manual a 390 px: cada talle es una etiqueta con su botón de quitar y el campo abre el teclado numérico. |
| RF-65 | Test: elegir «Talle único» borra los talles numéricos y sus etiquetas y no permite agregarlos; volver a numérico borra la columna «Único» y deja la ficha sin talles; reabrir la ficha y actualizar la app conservan el modo; un conjunto no ofrece ninguna de las dos opciones. |
| RF-66 | Test: cambiar de modo con stock pide una sola confirmación e informa la suma, incluidas las de «Sin variante»; al confirmar se borran los talles numéricos con sus etiquetas y todas las filas y cantidades del modo anterior, y la tabla muestra el nuevo modo vacío; al cancelar todo sigue igual; volver al modo anterior no recupera talles ni cantidades. Manual a 390 px: el aviso informa cuántas unidades se pierden. |
| RF-67 | Test de contrato: `frontend/js/api.js` sube la foto de variante con `readResponse(await fetch(...))` y no existe el patrón `readResponse(fetch(`; `sendPhoto`, `createSet` y `createNote` siguen con `await` (T19). Manual en el Android real: forzar una subida fallida al crear y al editar una variante y comprobar que se muestra el error, que la variante no se guarda, que el formulario y la foto elegida quedan limpios y que la siguiente variante sin foto no hereda la anterior. |
| RF-68 | Test (el conjunto mixto se siembra directo en la base, porque la app ya no permite crearlo): se abre con sus piezas de ambos tipos; agregar una pieza del otro tipo no se ofrece ni se acepta y quitar las que tiene se permite; deja de ser mixto cuando todas sus piezas son del mismo tipo de marca —también con un conjunto propio que solo conserva piezas de terceros o uno de terceros con solo piezas propias—, no muestra total ni estado de stock y no se mueve a una marca de otro tipo; si queda vacío, avisa; nada se borra ni se migra. |
| RF-69 | Test: agregar una pieza del mismo tipo a un conjunto ya creado y quitar otra; la prenda agregada y la quitada siguen en su carpeta y el conjunto conserva su ficha; agregar una pieza del otro tipo no se ofrece ni se acepta; quitar la última pieza deja el aviso de conjunto vacío; agregar un conjunto como pieza → error. |
| RNF-1 | Manual: probar la app en 390 px, sin desplazamiento de costado y con botones de al menos 44 px. |
| RNF-2 | Manual: con 500 prendas con fotos, abrir una carpeta en el Android real del taller con Wi-Fi y medir las primeras 10 miniaturas en 3 segundos o menos. |
| RNF-3 | Manual: actualizar la app con datos cargados y verificar que todo sigue, incluido el modo de talles de una prenda numérica y de una de talle único y las variantes ignoradas de marcas de terceros. |
| RNF-4 | Manual: recorrer las pantallas y comprobar que todos los textos están en español. |

## Decisiones tomadas
- Una prenda está en una sola carpeta; los conjuntos enlazan a sus piezas, sin copiarlas, y un conjunto es una prenda de tipo `conjunto` con nombre, fotos y descripción, pero sin talles ni variantes ni stock propio: así no se duplica nada, el stock sigue viviendo en la prenda y el conjunto se mueve, se edita y se archiva con las mismas reglas que cualquier prenda (RF-34, RF-37, RF-38, RF-44, RF-46).
- Un conjunto no tiene stock propio, pero muestra, cuando está en una marca propia y tiene al menos una pieza propia, un total calculado como el mínimo de los totales de sus piezas propias (spec 002): es un dato de consulta, no un stock que se edite, y así el conjunto no necesita un modelo aparte (RF-38).
- Un conjunto se puede archivar porque es una prenda y le aplica la regla general: hacer una excepción obligaría a mantener dos formas de ocultar lo mismo. Archivar un conjunto no archiva sus piezas, y archivar una pieza no archiva el conjunto, porque el conjunto y la pieza son fichas independientes (RF-50, RF-51, RF-52).
- Conjuntos con piezas del mismo tipo de marca: en una marca propia se exige al menos una pieza propia al crear, y en una de terceros el conjunto puede crearse sin piezas y sumar después solo piezas de terceros. Las piezas del otro tipo no se ofrecen ni se aceptan. La asimetría entre propia (mínimo de una pieza al crear) y terceros (puede nacer vacío) es por simplicidad y consistencia: un conjunto propio muestra un total calculado de piezas con stock, así que sin piezas no tendría nada que mostrar; un conjunto de terceros es una ficha de catálogo sin stock, que se puede armar después sin inventar una excepción para el alta. Una prenda se reusa en varios conjuntos del mismo tipo y no se anidan conjuntos (RF-39 a RF-42, RF-69).
- Un conjunto propio puede quedar vacío: se conserva con el aviso de conjunto vacío y no se bloquea —quitar la última pieza no se impide y no obliga a eliminar el conjunto—, porque bloquearlo obligaría a eliminar el conjunto o a no poder corregir una carga equivocada; el aviso alcanza para que se note que no tiene piezas (RF-48).
- Los conjuntos ya mezclados son datos heredados: no se migran ni se borran, se conservan visibles, no aceptan piezas del otro tipo y sí permiten quitarlas, así se limpian a mano en lugar de perder información o inventar una conversión. Un conjunto deja de ser mixto cuando todas sus piezas son del mismo tipo de marca, aunque no sea el de su marca: un conjunto propio con solo piezas de terceros y uno de terceros con solo piezas propias no muestran total ni estado de stock y no se mueven entre tipos, porque siguen teniendo piezas (RF-68).
- Un conjunto vacío sí se mueve entre tipos de marca; uno con piezas y una prenda que es pieza, no: mover una prenda que es pieza cambiaría el tipo de una pieza de su conjunto y dejaría una mezcla nueva o un conjunto apuntando a una marca de otro tipo, así que primero hay que quitarla de todos sus conjuntos (RF-34, RF-40).
- Pieza eliminada: se la quita de todos sus conjuntos y el conjunto sigue existiendo, avisando si queda vacío; la decisión fue borrar la prenda, no el conjunto. Lo mismo vale cuando la pieza desaparece porque se elimina su marca o su carpeta (RF-35, RF-48, RF-49). Pieza archivada: se sigue viendo marcada dentro del conjunto, porque la combinación ya estaba cargada, pero no se puede sumar a conjuntos nuevos para no armar looks con prendas fuera de uso (RF-43, RF-52).
- Eliminar un conjunto no elimina sus piezas: el conjunto es solo un enlace, y las prendas siguen en sus carpetas (RF-47).
- Solo se archivan prendas; marcas y carpetas no, porque archivarlas obligaría a manejar dos formas de ocultar lo mismo y una marca o carpeta sin uso se elimina con confirmación (RF-51, RF-4, RF-14).
- Archivar (recuperable) y eliminar (definitivo) son acciones separadas y no hay papelera (RF-35, RF-50).
- Las archivadas se ven en una vista de archivadas, desde donde se abren y se desarchivan; buscar o filtrar dentro de esa vista queda para la spec 003 (RF-50).
- Máximo cinco fotos por prenda, comprimidas a un lado mayor de hasta 1600 píxeles al subir y sin guardar el original: cinco alcanzan para ver el detalle, y así la app no ocupa de más ni se pone lenta (RF-18, RF-19, RF-20, RF-38). Las fotos de las variantes van aparte y no cuentan para ese tope (RF-18, RF-26).
- El cupo de cinco es de la prenda, no de la variante: si se elimina la foto de una variante, la variante queda sin foto y la prenda no recupera un lugar; reemplazar la foto de una variante tampoco suma al máximo de la prenda, porque la variante no consume cupo (RF-24, RF-25).
- La compresión cubre el peso del archivo, así que no hay un máximo de tamaño aparte; el original del celular no se modifica ni se borra, solo se guarda una copia comprimida (RF-20).
- Si una subida falla o se corta, no se guarda nada parcial y se puede reintentar: media foto sería peor que ninguna (RF-23).
- Eliminar o reemplazar una foto suelta permite corregir sin rehacer la ficha; en la prenda libera u ocupa el mismo lugar del cupo de cinco (RF-24, RF-25).
- El visor muestra el archivo ya guardado de hasta 1600 píxeles, el mismo que aparece en la ficha, sin generar otra copia ni una miniatura nueva: alcanza para ver el detalle y no duplica fotos, que es justo lo que la compresión busca evitar (RF-60).
- Tocar la miniatura abre el visor en vez de agrandar la tarjeta: la tira sigue chica para que la ficha cargue rápido y el detalle se ve a pantalla completa cuando la usuaria lo pide (RF-60).
- Dos botones de foto y no uno: un solo botón «Cámara o galería» no deja elegir en el Android real, que abre siempre la galería. «Sacar foto» y «Elegir de la galería» son dos acciones explícitas, cada una con su botón, en la prenda, el conjunto y la variante, al agregar y al reemplazar; se mantiene la misma compresión y el mismo cupo, porque cambia el disparador, no el guardado (RF-21, RF-20, RF-25).
- Los controles del visor van siempre por encima de la foto: con zoom la foto se agranda y puede quedar dibujada sobre la barra; si se queda con el toque, «Cerrar» deja de responder y no hay otra salida en el celular salvo el gesto del sistema. Por eso «Cerrar» y anterior/siguiente están en una capa superior y reciben el toque con cualquier ampliación, sin recortar la foto ni limitar el zoom a 4× (RF-61, RF-63).
- El visor solo permite ver, pasar de foto y ampliar; no desliza, no cuenta fotos, no comparte, no descarga ni edita, porque la spec pide consultar rápido y cada acción extra suma pasos en el celular (RF-60 a RF-63).
- Las variantes se pueden renombrar, cambiar de foto y eliminar con confirmación, y sus nombres son únicos dentro de la prenda para no confundir dos "Rojo" (RF-28, RF-29, RF-30). Solo las prendas de marcas propias las ofrecen: en una marca de terceros la prenda es solo ficha técnica y la sección no se muestra (RF-26).
- El alta y la edición de una variante con foto esperan la respuesta del servidor y, si fallan, limpian el formulario y la foto elegida: una foto que no se pudo guardar no puede viajar escondida en el siguiente intento —terminaría en otra variante, que es justo lo que se vio en el Android real— y volver a elegir la foto cuesta un paso, mientras que una foto en la variante equivocada hay que descubrirla y deshacerla (RF-67, RF-26).
- Nombres de hasta 80 caracteres, con tildes, ñ y símbolos tal cual: 80 entra en la pantalla del celular y alcanza para una marca o un modelo, y los nombres reales llevan tildes y símbolos (RF-56, RF-57).
- Todo nombre se guarda recortado y se compara sin distinguir mayúsculas, con las tildes significativas: " Vestidos " y "Vestidos" son el mismo nombre, y "Bebé" y "Bebe" son distintos. En las prendas no se controlan nombres repetidos, porque dos modelos distintos pueden llamarse igual y la spec nunca lo exigió; el recorte y la comparación sí les aplican (RF-54, RF-55).
- La unicidad se controla al crear y al renombrar, y al mover una carpeta se rechaza si el destino ya tiene una con ese nombre, para no terminar con dos "Vestidos" en el mismo lugar (RF-3, RF-9, RF-13, RF-28, RF-53).
- Renombrar incluye marca, carpeta, prenda (incluido conjunto) y variante (RF-53).
- El tipo de marca (propia o de terceros) indica si lleva stock, se fija al crear y no se cambia después, porque cambiarlo afectaría el stock ya cargado de la spec 002; la marca propia lleva su nombre real, porque "propia/terceros" es solo un tipo (RF-1).
- Los talles son de la prenda, no de la variante, y son opcionales, enteros positivos, sin repetir y de menor a mayor; una prenda puede tener talles numéricos o «Talle único», nunca las dos cosas, y un conjunto no tiene talles ni talle único. En la práctica suelen ir de 85 a 115, pero no hay un rango fijo (RF-58, RF-65).
- Las prendas de marcas de terceros no ofrecen variantes: lo que se anota de una marca ajena es la ficha técnica, no los colores que produce el taller. La app deja de ofrecer la sección y no migra las variantes que hubiera: las conserva guardadas pero las ignora —no se muestran en la ficha, no cuentan como variantes en los conteos de variantes ni en los avisos de borrado, aunque sus fotos sí se cuentan en el aviso de fotos y se borran con la prenda, y no se ofrecen en filtros ni en stock—, porque borrarlas sería tocar datos que no se pidió borrar. Son datos viejos de ejemplo: en la base de ejemplo de desarrollo se limpian con una base nueva y en una base real, a mano. Por la misma razón, una prenda con variantes o con filas de stock guardadas no se puede mover entre marcas de distinto tipo: al pasar a terceros el stock y las variantes quedarían ocultos sin aviso y hay que quitarlos primero, porque ahí sí se ven y se pueden quitar; al pasar de terceros a propia se expondrían datos de ejemplo, así que el movimiento se rechaza siempre mientras tenga filas guardadas y, como la app no las muestra ni las edita, tampoco ofrece forma de borrarlas (RF-26, spec 002, RF-31).
- Los talles se cargan de a uno, con «Agregar» y etiquetas quitables, atajos para 85 a 115 y teclado numérico: es más rápido en el celular y evita los errores de la lista separada por comas. Los atajos solo agregan y no reemplazan el ingreso libre, para que cualquier entero positivo siga siendo válido (RF-64).
- «Talle único» y talles numéricos son excluyentes: algunas prendas no tienen talle y un número inventado ensuciaría el filtro de talle y el stock. La opción excluye los numéricos, y el stock muestra una sola columna «Único» (RF-58, RF-65, spec 002, RF-33).
- Cambiar de modo de talles pide una sola confirmación e informa cuánto stock se pierde, y al confirmar se borran los talles numéricos y sus etiquetas y todas las filas y cantidades del modo anterior —o la columna «Único» y su stock—: un 90 no equivale a «Único» ni al revés, así que reinterpretar la cantidad sería inventar un dato, y conservar talles ocultos haría dudar de qué tiene la prenda. Al volver a numérico la ficha queda sin talles para cargarlos de nuevo; cancelar no cambia nada (RF-66, spec 002, RF-34, RF-35). La prenda recuerda su modo al reabrir y al actualizar, porque es un dato de la ficha y no de la sesión (RF-65, RNF-3).
- Estados vacíos con un texto en español y placeholder en la prenda sin fotos: una pantalla vacía no explica nada y una ficha sin imagen parece rota (RF-36).
- RNF-2 pasa a ser medible: 500 prendas con fotos y las primeras 10 miniaturas en 3 segundos o menos, en el Android real del taller con Wi-Fi, ya con los datos cargados. Las "primeras 10 miniaturas" fijan qué se mide, para que la prueba se pueda repetir igual (RNF-2).
- Una persona a la vez: esta spec asume un solo dispositivo; dos personas editando la misma ficha se trata en la spec 005 (uso compartido).
- Toda eliminación pide confirmación, incluso la de una marca o carpeta vacía, y el aviso informa carpetas de todos los niveles, prendas, variantes y fotos, para que coincida con lo que realmente desaparece (RF-4, RF-14, RF-35).
- No se registra autoría ni historial de cambios: son dos personas con el mismo nivel de acceso y sin inicio de sesión, así que anotar quién hizo cada cosa no aportaría y sumaría pasos al uso diario (RF-59).
