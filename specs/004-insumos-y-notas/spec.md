# Spec 004 · Insumos y notas

> Estado: APROBADA. Describe el qué y el porqué; no nombra tecnología (eso va en `plan.md`), así que los finales de línea se describen como los envía el navegador, sin nombrar formatos.
>
> **Cambio de campo (11/12/2026):** pedido por el usuario; el estado sigue APROBADA. Debajo de cada foto ya subida de una nota queda solo el botón «Eliminar»; «Sacar foto» y «Elegir de la galería» aparecen una sola vez, en el área de agregar, y no se ofrece reemplazar: para cambiar una foto se elimina y se agrega otra. Es el mismo criterio que en prendas, conjuntos y variantes (spec 001, RF-21, RF-25). Con cinco fotos cargadas —también al crear la nota con cinco— el área de agregar no se ofrece (RF-23, RF-28). Los RF modificados (RF-23, RF-26, RF-33) no cambian el cupo de cinco, la compresión ni el visor; RF-30 mantiene los dos botones de foto.
>
> **Aprobación del cambio de fotos (11/12/2026):** este cambio, el de la spec 001 y `docs/design.md` quedaron aprobados por QA; el estado sigue APROBADA. El criterio de que cada foto ya subida muestre solo «Eliminar» y de que el área de agregar con «Sacar foto» y «Elegir de la galería» aparezca una sola vez —sin reemplazo y sin ofrecer agregar con cinco fotos, tampoco al crear— (RF-23, RF-26, RF-28, RF-30, RF-33) queda abierto hasta implementarlo en la tarea **T25** de `specs/001-fichas-y-carpetas/tasks.md`, que cubre prendas, conjuntos, variantes y notas. No cambian el cupo de cinco, la compresión, el visor, el backend ni el modelo de datos.

## Contexto y objetivo

Con las fichas de la spec 001, el stock de la spec 002 y la búsqueda de la spec 003, la app ya cubre las prendas. Pero en el taller hay dos cosas que no son prendas y siguen anotadas en papeles o en el chat del celular: **qué insumos hay que comprar** y **notas sueltas** con una medida, un proveedor o una idea, muchas veces con una foto.

Esta spec agrega dos listas únicas del taller, sin relación con marcas ni prendas:

- **Insumos:** cada insumo tiene un nombre y una cantidad anotada a mano —«2 metros», «un poco», «3 botones»— y una tilde de «comprado» para saber qué falta. Se agrega, se edita para corregir su nombre o su cantidad, se borra de a uno y se pueden limpiar todos los comprados de una vez.
- **Notas:** cada nota tiene un título obligatorio, un texto opcional y hasta cinco fotos opcionales; puede ser solo un título. Se ven completas, con sus fotos en el mismo visor que ya usan las prendas; el título y el texto se pueden editar después —sin tocar las fotos—, y se borran con confirmación informando cuántas fotos se pierden. Las fotos son de la nota y no de una prenda ni de una variante: no ocupan el cupo de cinco de ninguna prenda y no se pierden al archivar o eliminar prendas, variantes, marcas o carpetas.

En el taller un insumo no se cuenta siempre en unidades: «2 metros», «un poco» y «3 botones» conviven en la misma lista. Por eso la cantidad es **texto libre** y no un número: obligar a un número obligaría a inventar una unidad y a convertir a mano lo que la usuaria ya sabe decir.

Corregir es parte de anotar: un insumo con el nombre mal escrito o con una cantidad que cambió, o una nota a la que le falta un dato en el texto, se arreglan en el momento. La edición reutiliza las mismas validaciones del alta y no pasa por borrar y volver a crear —en una nota, eso significaría perder sus fotos y su lugar en la lista—.

Las dos secciones se suman a la barra inferior, que pasa a tener cuatro: Inicio, Marcas, Insumos y Notas.

## Usuarios / actores

- **Usuaria del taller:** quien anota los insumos que faltan y guarda notas con fotos, desde un celular Android, dentro del taller.
- Son las dos personas del taller, con el mismo nivel de acceso: hay una única lista de insumos y una única lista de notas del taller, no una lista por persona.
- Esta spec asume un solo dispositivo a la vez: no contempla que dos personas editen los insumos o las notas al mismo tiempo. El uso compartido entre dos celulares queda fuera de alcance (spec posterior).

## Historias de usuario

- Como usuaria, quiero anotar qué insumo falta comprar con la cantidad tal como la digo, para no olvidarme ni tener que pasarla a números.
- Como usuaria, quiero tildar lo que ya compré y poder destildarlo si me equivoqué, para ver de un vistazo qué falta.
- Como usuaria, quiero limpiar de una vez los insumos comprados, para que la lista no crezca sin control.
- Como usuaria, quiero que borrar un insumo o limpiar los comprados me avise antes, para no borrar por error.
- Como usuaria, quiero corregir el nombre o la cantidad de un insumo sin borrarlo y volver a escribirlo, para arreglar un error sin que se mueva de su lugar.
- Como usuaria, quiero guardar una nota con un título, un texto y fotos, para consultar después una medida, un proveedor o una idea, aunque tenga el celular lleno de fotos sueltas.
- Como usuaria, quiero ver la nota completa y abrir una de sus fotos a pantalla completa, para revisar el detalle.
- Como usuaria, quiero que borrar una nota me diga cuántas fotos se pierden, para decidir con la información a la vista.
- Como usuaria, quiero corregir el título o el texto de una nota sin perder sus fotos, para completar o arreglar lo que ya anoté.
- Como usuaria, quiero que cada foto de una nota ya subida se pueda solo eliminar y que «Sacar foto» y «Elegir de la galería» estén en un solo lugar, para no confundirme con botones de más.
- Como usuaria, quiero encontrar Insumos y Notas en la barra inferior, al mismo nivel que Marcas, para llegar en un toque.

## Requisitos funcionales (EARS)

Cada requisito indica su tipo: **ubicuo** (vale siempre), **evento** (se dispara cuando pasa algo), **estado** (vale mientras dura una condición), **error** (situación no deseada) u **opcional** (función que puede no estar).

### Insumos

- RF-1 (ubicuo): EL SISTEMA mantendrá una única lista de insumos del taller —una sola lista para las dos personas, no una lista por persona— sin asociarla a ninguna marca, carpeta ni prenda, en la que cada insumo tendrá un nombre y una cantidad escritos como texto libre —por ejemplo «2 metros», «un poco» o «3 botones»—; la cantidad se guardará y se mostrará tal como se escribió, sin interpretarla como un número, sin convertir unidades y sin afectar el stock.
- RF-2 (evento): CUANDO el usuario abra Insumos, EL SISTEMA mostrará la lista de insumos con el nombre, la cantidad y la tilde de «comprado» de cada uno, en el orden de RF-43.
- RF-3 (evento): CUANDO el usuario abra el alta de un insumo, EL SISTEMA le pedirá un nombre y una cantidad; al confirmar, lo sumará a la lista y el insumo nuevo empezará sin la tilde de «comprado».
- RF-4 (error): SI el usuario intenta agregar un insumo con un nombre vacío o con solo espacios, ENTONCES EL SISTEMA rechazará la operación e informará que el nombre es obligatorio.
- RF-5 (error): SI el usuario intenta agregar un insumo con una cantidad vacía o con solo espacios, ENTONCES EL SISTEMA rechazará la operación e informará que la cantidad es obligatoria.
- RF-6 (ubicuo): EL SISTEMA recortará los espacios al inicio y al final del nombre y de la cantidad antes de guardarlos y antes de contar su longitud; aceptará nombres de hasta 80 caracteres y cantidades de hasta 40, con tildes, ñ, símbolos, números y espacios intermedios, y los guardará y mostrará tal cual se escribieron.
- RF-7 (error): SI el nombre de un insumo supera los 80 caracteres, ENTONCES EL SISTEMA rechazará la operación e informará que el máximo es 80 caracteres.
- RF-8 (error): SI la cantidad de un insumo supera los 40 caracteres, ENTONCES EL SISTEMA rechazará la operación e informará que el máximo es 40 caracteres.
- RF-9 (ubicuo): EL SISTEMA no controlará nombres repetidos entre insumos: dos insumos pueden llamarse igual, aunque tengan la misma cantidad o cantidades distintas, porque la lista es un recordatorio de compras y no un catálogo; los títulos de las notas tampoco se controlan, así que dos notas pueden titularse igual.
- RF-10 (evento): CUANDO el usuario tilde «comprado» en un insumo, EL SISTEMA lo marcará como comprado sin pedir confirmación, lo mostrará en el grupo de comprados según RF-43 y conservará la tilde de «comprado» al volver a abrir la lista.
- RF-11 (evento): CUANDO el usuario destilde un insumo comprado, EL SISTEMA lo devolverá a pendiente sin pedir confirmación, lo mostrará en el grupo de pendientes según RF-43 y conservará su nombre y su cantidad.
- RF-12 (evento): CUANDO el usuario pida borrar un insumo, EL SISTEMA pedirá confirmación y solo lo eliminará cuando el usuario confirme, sin modificar los demás insumos; la eliminación es definitiva.
- RF-13 (evento): CUANDO el usuario use «Limpiar comprados», EL SISTEMA pedirá confirmación e informará cuántos insumos comprados va a borrar, y solo los eliminará —conservando los pendientes— cuando el usuario confirme.
- RF-14 (estado): MIENTRAS no haya ningún insumo comprado, EL SISTEMA no ofrecerá la acción «Limpiar comprados» ni mostrará un grupo de comprados vacío; la acción aparecerá en cuanto haya al menos uno.
- RF-15 (estado): MIENTRAS no haya ningún insumo, EL SISTEMA mostrará en Insumos el texto «Todavía no hay insumos» junto a la acción de agregar, con el mismo patrón de los estados vacíos de `docs/design.md`.

### Notas

- RF-16 (ubicuo): EL SISTEMA mantendrá una única lista de notas del taller —una sola lista para las dos personas, no una lista por persona—, sin asociarla a ninguna marca, carpeta ni prenda, en la que cada nota tendrá un título obligatorio, un texto opcional y hasta cinco fotos opcionales (RF-27); una nota puede ser solo título. Cada foto de una nota pertenece a esa nota y no a una prenda ni a una variante: no ocupa el cupo de cinco de una prenda (RF-18 de la spec 001), no suma a los conteos de fotos que la spec 001 informa al eliminar una marca, una carpeta o una prenda (RF-4, RF-14 y RF-35 de la spec 001) y se conserva al archivar o eliminar prendas, variantes, marcas y carpetas.
- RF-17 (evento): CUANDO el usuario abra Notas, EL SISTEMA mostrará la lista de notas en el orden de RF-44, cada una con su título y, si tiene fotos, la miniatura de la primera foto en el orden de RF-27 —la misma foto comprimida mostrada chica, como en la lista de prendas de la spec 001—; una nota sin fotos se verá solo con su título.
- RF-18 (evento): CUANDO el usuario abra el alta de una nota, EL SISTEMA le pedirá un título y permitirá completar un texto y elegir hasta cinco fotos; al confirmar, sumará la nota a la lista con su título, su texto y sus fotos. El título es obligatorio y el texto y las fotos son opcionales.
- RF-19 (error): SI el usuario intenta agregar una nota con un título vacío o con solo espacios, ENTONCES EL SISTEMA rechazará la operación e informará que el título es obligatorio.
- RF-20 (ubicuo): EL SISTEMA normalizará los finales de línea que envía el navegador a un salto simple antes de recortar, contar y guardar el texto; recortará los espacios al inicio y al final del título y del texto antes de guardarlos y antes de contar su longitud; aceptará títulos de hasta 80 caracteres y textos de hasta 2000 caracteres, contando cada salto de línea como un carácter del texto, de modo que un final de línea doble cuente uno solo; y guardará y mostrará el título tal cual se escribió y el texto con un salto simple por línea.
- RF-21 (error): SI el título de una nota supera los 80 caracteres, ENTONCES EL SISTEMA rechazará la operación e informará que el máximo es 80 caracteres.
- RF-22 (error): SI el texto de una nota supera los 2000 caracteres, ENTONCES EL SISTEMA rechazará la operación e informará que el máximo es 2000 caracteres.
- RF-23 (evento): CUANDO el usuario abra una nota, EL SISTEMA mostrará su título, su texto completo con un salto simple por línea y, si tiene al menos una foto, su tira de fotos; cada foto ya subida mostrará solo el botón «Eliminar» (RF-26), y el área de agregar tendrá una sola vez «Sacar foto» y «Elegir de la galería» (RF-30), disponible siempre que la nota tenga menos de cinco fotos, haya o no tira de fotos, así que una nota sin fotos se verá sin tira de fotos y sin placeholder, pero con el área de agregar. Una nota sin texto se verá sin la sección de texto; con cinco fotos no se ofrecerá agregar, tampoco al crear la nota con cinco (RF-28).
- RF-24 (evento): CUANDO el usuario pida borrar una nota, EL SISTEMA pedirá confirmación e informará cuántas fotos se eliminan cuando la nota tenga al menos una, y solo la eliminará junto con su texto y sus fotos cuando el usuario confirme, volviendo a la lista de notas.
- RF-25 (estado): MIENTRAS no haya ninguna nota, EL SISTEMA mostrará en Notas el texto «Todavía no hay notas» junto a la acción de agregar, con el mismo patrón de los estados vacíos de `docs/design.md`.
- RF-26 (evento): CUANDO el usuario pida quitar una foto individual de una nota, EL SISTEMA pedirá confirmación y, al confirmar, la eliminará y liberará un lugar del cupo de cinco (RF-27), conservando el título, el texto y las demás fotos en su orden (RF-27); el botón «Eliminar» es la única acción debajo de una foto ya subida (RF-23, RF-33). Si era la última foto, la nota quedará sin tira de fotos y conservará el área de agregar con los dos botones una sola vez (RF-23).

### Fotos de las notas

- RF-27 (ubicuo): EL SISTEMA permitirá hasta cinco fotos por nota, tanto al crearla como después, y las mostrará en el orden en que se agregaron, de la más antigua a la más nueva; ese orden define cuál es «la primera foto», la que se usa como miniatura en la lista (RF-17) y la que se ve primero en el visor (RF-35).
- RF-28 (error): SI el usuario intenta agregar una sexta foto a una nota, ENTONCES EL SISTEMA rechazará la operación e informará que el máximo es cinco; con cinco fotos cargadas el área de agregar no se ofrece (RF-23), así que para agregar otra hay que eliminar una antes.
- RF-29 (evento): CUANDO el usuario agregue una foto a una nota, al crearla o desde una nota ya abierta, EL SISTEMA la comprimirá para que su lado mayor quede de hasta 1600 píxeles, sin agrandar las imágenes menores, y guardará solo la versión comprimida; el archivo original del celular no se modifica ni se borra.
- RF-30 (evento): CUANDO el usuario agregue una foto a una nota desde un celular, al crear la nota o desde una nota ya abierta, EL SISTEMA le ofrecerá dos acciones separadas, cada una con su propio botón: «Sacar foto», que abre la cámara, y «Elegir de la galería», que abre la galería; en una nota abierta los dos botones aparecerán una sola vez, en el área de agregar, y no en cada foto ya subida (RF-23). La foto elegida se subirá con las mismas reglas de compresión y de cupo (RF-29).
- RF-31 (error): SI el archivo elegido para una nota no es una imagen, ENTONCES EL SISTEMA lo rechazará, informará el motivo y no lo agregará a la nota; si ocurre al crear la nota, el título y el texto ya escritos se conservarán y la nota se creará con las demás fotos.
- RF-32 (error): SI la subida de una foto de una nota falla o se corta antes de terminar, ENTONCES EL SISTEMA no guardará una foto parcial ni una foto incompleta, informará el motivo del fallo y permitirá reintentar; si ocurre al crear la nota, la nota se creará con las fotos que sí se subieron —o sin la foto fallida—, el título y el texto ya escritos no se perderán, la foto fallida no quedará en la nota y el reintento se hará desde la nota ya creada, con la misma acción de agregar una foto (RF-23).
- RF-33 (ubicuo): EL SISTEMA no ofrecerá reemplazar una foto de una nota: para cambiar una foto se quita y se agrega otra, con el mismo cupo de cinco (RF-26, RF-29). Cada foto ya subida mostrará solo el botón «Eliminar» y los dos botones de agregar aparecerán una sola vez, en el área de agregar, y no en cada foto (RF-23, RF-30); las fotos se agregan y se quitan una por una. Agregar una foto se ofrece siempre que la nota tenga menos de cinco, aunque no tenga ninguna todavía (RF-23, RF-27). El título y el texto, en cambio, sí se editan sin tocar las fotos (RF-52, RF-58).

### Visor de fotos

- RF-34 (evento): CUANDO el usuario toque una foto de una nota, EL SISTEMA abrirá el visor a pantalla completa con esa foto, mostrando la versión guardada de hasta 1600 píxeles (RF-29) y no su miniatura, igual que con una prenda.
- RF-35 (estado): MIENTRAS el visor muestra una foto de una nota que tiene más de una foto, EL SISTEMA ofrecerá pasar a la foto anterior y a la siguiente en el orden de alta de las fotos de la nota (RF-27), y al usarlos mostrará esa foto sin cerrar el visor.
- RF-36 (evento): CUANDO el visor esté abierto, EL SISTEMA mostrará un botón «Cerrar» que, al tocarlo, cerrará el visor y devolverá al usuario a la nota desde la que lo abrió.
- RF-37 (evento): CUANDO el usuario amplíe o reduzca una foto de una nota con dos dedos en el celular, EL SISTEMA respetará esa ampliación dentro del visor, sin cerrarlo y sin cambiar de foto.

### Alcance global y navegación

- RF-38 (ubicuo): EL SISTEMA ofrecerá en la barra inferior cuatro secciones —Inicio, Marcas, Insumos y Notas—, mostrará cuál está activa y permitirá pasar de una a otra desde cualquier pantalla principal (Inicio, Marcas, una marca, una carpeta, la ficha de una prenda o un conjunto, Insumos, la lista de Notas, una nota y Archivadas); el visor de fotos, las hojas de alta y los diálogos de confirmación no mostrarán la barra inferior.
- RF-39 (ubicuo): EL SISTEMA no incluirá los insumos ni las notas en la búsqueda ni en los filtros de Inicio de la spec 003: escribir una palabra que esté en un insumo o en una nota no cambiará los resultados de prendas y conjuntos.
- RF-40 (ubicuo): EL SISTEMA no hará que los insumos ni las notas afecten el stock, los estados, los conteos ni los totales de prendas, marcas y carpetas de las specs 001 y 002.
- RF-41 (evento): CUANDO el usuario elimine una marca, una carpeta, una prenda o una variante, o archive o desarchive una prenda, EL SISTEMA conservará los insumos y las notas sin cambios, incluidas sus fotos.
- RF-42 (ubicuo): EL SISTEMA no registrará ni mostrará quién creó, tildó o editó un insumo o una nota, y no mantendrá un historial de cambios.

### Orden de las listas

- RF-43 (ubicuo): EL SISTEMA ordenará los insumos con los pendientes primero y los comprados después y, dentro de cada grupo, en el orden en que se agregaron, del más antiguo al más nuevo, para que tildar un insumo no cambie el orden del resto.
- RF-44 (ubicuo): EL SISTEMA ordenará las notas con la más reciente primero, entendiendo por «reciente» la fecha de alta de la nota y no su última modificación: agregar o quitar fotos después no cambia el lugar de la nota en la lista.

### Edición

- RF-45 (evento): CUANDO el usuario pida editar un insumo, EL SISTEMA le ofrecerá una edición con su nombre y su cantidad ya escritos y, al confirmar, guardará los valores nuevos sin pedir confirmación y sin borrar el insumo, para no tener que borrarlo y volver a crearlo.
- RF-46 (error): SI el usuario intenta guardar un insumo editado con un nombre vacío o con solo espacios, ENTONCES EL SISTEMA rechazará la operación, informará que el nombre es obligatorio y conservará el nombre y la cantidad que el insumo tenía.
- RF-47 (error): SI el usuario intenta guardar un insumo editado con una cantidad vacía o con solo espacios, ENTONCES EL SISTEMA rechazará la operación, informará que la cantidad es obligatoria y conservará el nombre y la cantidad que el insumo tenía.
- RF-48 (ubicuo): EL SISTEMA aplicará a la edición de un insumo las mismas reglas que al crearlo: recortará los espacios al inicio y al final del nombre y de la cantidad antes de guardarlos y antes de contar su longitud, y guardará y mostrará la cantidad tal como se escribió, sin interpretarla como un número ni convertir unidades (RF-1, RF-6).
- RF-49 (error): SI el nombre de un insumo editado supera los 80 caracteres, ENTONCES EL SISTEMA rechazará la operación, informará que el máximo es 80 caracteres y no guardará ningún cambio del insumo.
- RF-50 (error): SI la cantidad de un insumo editado supera los 40 caracteres, ENTONCES EL SISTEMA rechazará la operación, informará que el máximo es 40 caracteres y no guardará ningún cambio del insumo.
- RF-51 (evento): CUANDO el usuario edite un insumo, EL SISTEMA conservará su tilde de «comprado» y su lugar en el orden de RF-43: un insumo comprado seguirá comprado y en el grupo de comprados, uno pendiente seguirá pendiente y en el grupo de pendientes, y ninguno cambiará de lugar por editarse.
- RF-52 (evento): CUANDO el usuario pida editar una nota, EL SISTEMA le ofrecerá una edición con su título y su texto ya escritos y, al confirmar, guardará los valores nuevos sin pedir confirmación, sin cambiar la fecha de alta de la nota (RF-44) y sin tocar sus fotos.
- RF-53 (error): SI el usuario intenta guardar una nota editada con un título vacío o con solo espacios, ENTONCES EL SISTEMA rechazará la operación, informará que el título es obligatorio y conservará el título y el texto que la nota tenía.
- RF-54 (ubicuo): EL SISTEMA aplicará a la edición de una nota las mismas reglas que al crearla: normalizará los finales de línea que envía el navegador a un salto simple antes de recortar, contar y guardar; recortará los espacios al inicio y al final del título y del texto antes de guardarlos y antes de contar su longitud; exigirá el título; aceptará dejar el texto vacío; contará cada salto de línea como un carácter del texto, de modo que un final de línea doble cuente uno solo; y guardará y mostrará el título tal como se escribió y el texto con un salto simple por línea, con esas mismas reglas del alta (RF-18, RF-20).
- RF-55 (error): SI el título de una nota editada supera los 80 caracteres, ENTONCES EL SISTEMA rechazará la operación, informará que el máximo es 80 caracteres y conservará el título y el texto que la nota tenía.
- RF-56 (error): SI el texto de una nota editada supera los 2000 caracteres, ENTONCES EL SISTEMA rechazará la operación, informará que el máximo es 2000 caracteres y conservará el título y el texto que la nota tenía.
- RF-57 (evento): CUANDO el usuario edite una nota, EL SISTEMA la conservará en el mismo lugar de la lista (RF-44) y con las mismas fotos, en su orden de alta (RF-27) y con la misma miniatura (RF-17): la edición solo cambia el título y el texto.
- RF-58 (ubicuo): EL SISTEMA no permitirá editar, agregar, quitar ni reemplazar fotos desde la edición de una nota: las fotos se siguen agregando y quitando una por una con las acciones de la nota (RF-23, RF-26, RF-33), y el cupo de cinco (RF-27) no cambia por editar el título o el texto.
- RF-59 (ubicuo): EL SISTEMA no pedirá confirmación para guardar la edición de un insumo ni de una nota, porque editar no borra nada, y no registrará ni mostrará autor, fecha de modificación ni historial de la edición (RF-42).
- RF-60 (ubicuo): EL SISTEMA ofrecerá «Editar» en el menú de acciones de cada insumo y en el detalle de cada nota, como una acción de al menos 44 píxeles de área táctil, y cerrar la edición sin confirmar no guardará ningún cambio en el insumo, en la nota ni en sus fotos.

## Requisitos no funcionales

- RNF-1: EL SISTEMA se podrá usar con comodidad en la pantalla de un celular Android de 390 píxeles de ancho, sin desplazamiento de costado en la página, con botones, tildes de «comprado», campos y filas de lista de al menos 44 píxeles de área táctil.
- RNF-2: Todos los textos de la interfaz estarán en español.
- RNF-3: EL SISTEMA no perderá los insumos, las notas ni sus fotos ya guardados cuando se actualice la aplicación; se prueba actualizando con insumos pendientes y comprados y con notas con y sin fotos, y verificando que todo sigue igual.
- RNF-4: EL SISTEMA guardará solo la versión comprimida de cada foto de una nota y abrirá el visor con esa misma versión, sin generar copias ni miniaturas adicionales; la miniatura de la lista de notas es esa misma foto mostrada más chica, como en la spec 001.

## Casos límite

- Nombre de insumo vacío o con solo espacios: se rechaza; con espacios al inicio o al final se guarda recortado, y si al recortarlo queda vacío, se rechaza.
- Cantidad de insumo vacía o con solo espacios: se rechaza.
- Nombre de insumo de exactamente 80 caracteres, contados después de recortar los espacios de los extremos (se acepta), y de 81 (se rechaza).
- Cantidad de insumo de 40 caracteres, contados después de recortar los espacios de los extremos (se acepta), y de 41 (se rechaza).
- Cantidades como «2 metros», «un poco», «3 botones», «1/2 metro» y «2,5 m»: se guardan y se muestran tal cual, sin convertirlas a número ni a otra unidad.
- Dos insumos con el mismo nombre y distinta cantidad, y dos con el mismo nombre y la misma cantidad: se aceptan y se ven como dos filas.
- Insumo tildado y destildado: vuelve a pendientes con su nombre y su cantidad, y cambia de grupo en el orden de RF-43.
- «Limpiar comprados» sin comprados: la acción no aparece y no se ve un grupo de comprados vacío.
- «Limpiar comprados» con tres comprados y dos pendientes: el aviso informa tres y, al confirmar, quedan los dos pendientes.
- Borrar un insumo pendiente y borrar uno comprado: los dos piden confirmación y solo borran al confirmar.
- Lista de insumos vacía: se ve «Todavía no hay insumos» y la acción de agregar.
- Nota solo con título, sin texto y sin fotos.
- Nota sin texto con fotos, y nota con texto y sin fotos.
- Nota sin fotos —solo con título o a la que se le quitó la última foto—: no muestra tira de fotos ni placeholder, pero sí el área de agregar con los dos botones, y al agregarla aparece la tira.
- Nota con una foto en el medio de otras dos: al quitarla, las otras dos se conservan en el mismo orden.
- Título de nota vacío o con solo espacios: se rechaza; título de 80 caracteres se acepta y de 81 se rechaza.
- Texto de nota de 2000 caracteres con saltos de línea, contando cada salto como un carácter (se acepta), y de 2001 (se rechaza).
- Texto de nota que llega con los finales de línea que envía el navegador: se normaliza a un salto simple por línea antes de recortar, contar y guardar, cada salto cuenta un solo carácter, uno de exactamente 2000 caracteres contados así se acepta y uno de 2001 se rechaza.
- Nota con cinco fotos: no se ofrece agregar una más, tampoco al crearla con cinco; el intento de sexta foto se rechaza.
- Nota con dos fotos: se quita una, queda una y se puede volver a agregar hasta cinco.
- Nota a la que se le quita la única foto: queda con su título y su texto, sin tira de fotos y con el área de agregar de los dos botones.
- Foto de una nota que no es una imagen, y subida que se corta a mitad: se rechazan sin foto parcial; si pasa al crear la nota, el título y el texto se conservan, la nota se crea con las demás fotos y la foto se agrega después desde la nota.
- Alta de una nota y nota abierta: «Sacar foto» abre la cámara y «Elegir de la galería» abre la galería; cada botón hace solo lo suyo y ninguno abre la opción del otro. En una nota abierta los dos botones están una sola vez, en el área de agregar, y cada foto ya subida muestra solo «Eliminar».
- Nota con fotos ya subidas: cada foto muestra solo «Eliminar» (con confirmación) y, mientras haya menos de cinco, el área de agregar tiene «Sacar foto» y «Elegir de la galería» una sola vez; no hay reemplazo: para cambiar una foto se elimina y se agrega otra.
- Nota a la que se le quita una foto del medio y se le agrega otra: la nueva ocupa un lugar del cupo y las demás conservan su orden de alta.
- Nota abierta con cinco fotos: los dos botones de foto no se ofrecen, porque no queda cupo (RF-27, RF-28).
- Borrar una nota con tres fotos: el aviso informa tres fotos; borrar una nota sin fotos también pide confirmación.
- Insumos y notas que existen antes y después de eliminar una marca, una carpeta, una prenda o una variante, o de archivar una prenda: siguen igual, con sus fotos.
- Palabra que está en un insumo o en una nota: buscarla en Inicio no cambia los resultados de prendas y conjuntos.
- Nota con una, tres y cinco fotos: la miniatura de la lista es la primera foto en el orden de alta, y agregar o quitar fotos después no cambia el lugar de la nota en la lista.
- Barra inferior a 390 píxeles: las cuatro secciones se ven completas, sin desplazamiento de costado, con al menos 44 píxeles de área táctil cada una.
- Barra inferior con el visor de una foto abierto o con una hoja de alta o un diálogo de confirmación en pantalla: la barra no se muestra.
- Nota con cinco fotos abierta en el visor: anterior y siguiente recorren las cinco sin cerrarlo.
- Actualizar la app con insumos pendientes y comprados y con notas con y sin fotos: todo sigue igual.
- Nombre o cantidad de un insumo editado vacíos o con solo espacios: se rechazan con el mismo mensaje del alta y el insumo queda con el nombre y la cantidad que tenía.
- Nombre de insumo editado de exactamente 80 caracteres, contados después de recortar los espacios de los extremos (se acepta), y de 81 (se rechaza); cantidad editada de 40 (se acepta) y de 41 (se rechaza).
- Insumo editado con espacios al inicio o al final: se guarda recortado, y una cantidad como «2 metros» o «un poco» se sigue guardando y mostrando tal cual, sin pasarla a número.
- Insumo comprado editado: sigue comprado, en el grupo de comprados y en el mismo lugar; insumo pendiente editado: sigue pendiente y en el mismo lugar, aunque cambie el nombre o la cantidad.
- Editar un insumo y dejarle el nombre de otro insumo, y editar una nota y dejarle el título de otra: se aceptan, sin aviso de nombre o título repetido (RF-9).
- Título de nota editado vacío o con solo espacios: se rechaza y la nota conserva el título y el texto que tenía.
- Título de nota editado de 80 caracteres (se acepta) y de 81 (se rechaza); texto editado de 2000 caracteres con saltos de línea, contando cada salto como un carácter (se acepta), y de 2001 (se rechaza).
- Texto de nota editado que llega con los finales de línea que envía el navegador: se guarda con un salto simple por línea y cuenta un carácter por salto, con las mismas reglas del alta; uno de 2000 caracteres contados así se acepta y uno de 2001 se rechaza.
- Texto de nota editado con solo espacios o solo saltos de línea: al recortarlo queda vacío y la nota se guarda sin texto, sin error.
- Nota editada a la que se le borra todo el texto: queda con su título y sus fotos, sin sección de texto.
- Nota con dos fotos editada: las fotos, su orden de alta y la miniatura de la lista no cambian, y la lista muestra el título nuevo.
- Editar y no reordenar: con tres insumos, editar el primero lo deja primero y en su grupo; con tres notas, editar la del medio la deja en el mismo lugar de la lista.
- Guardar una edición de un insumo o de una nota: no pide confirmación y no deja autor ni historial.
- «Editar» en el menú de acciones de cada insumo y en el detalle de cada nota: abre la edición con los valores ya escritos y, a 390 píxeles, la acción mide al menos 44 píxeles de área táctil.
- Cerrar la edición de un insumo o de una nota sin confirmar, con o sin cambios escritos: no se guarda nada y el insumo o la nota quedan con sus valores, sus fotos y su lugar en la lista.

## Relación con las specs 001 a 003

- **Reutiliza las fotos y el visor de la spec 001:** las fotos de una nota se rigen por las mismas reglas que las de una prenda —máximo cinco por nota, sin compartir ese cupo con ninguna prenda, compresión a un lado mayor de hasta 1600 píxeles sin agrandar y sin guardar el original, los dos botones de foto —«Sacar foto» y «Elegir de la galería»—, rechazo de lo que no es una imagen, subida cortada sin dejar archivos parciales, y visor a pantalla completa con «Cerrar», anterior y siguiente y zoom de dos dedos— (RF-26 a RF-32 y RF-34 a RF-37). Además comparte con las prendas que una foto no se reemplaza: se elimina y se agrega otra, con los dos botones de agregar una sola vez en el área de agregar y solo «Eliminar» debajo de cada foto ya subida (RF-33; spec 001, RF-21, RF-25). No se crea una segunda forma de guardar ni de ver fotos. Las correcciones de campo del 09/12/2026 de la 001 valen también acá, porque el componente es el mismo: dos botones separados de foto (RF-30) y «Cerrar» y anterior/siguiente por encima de la foto con cualquier zoom (RF-61 de la 001).
- **Suma un dueño nuevo al modelo de fotos de la 001:** una foto de nota pertenece a la nota, no a una prenda ni a una variante, y por eso no ocupa el cupo de cinco de una prenda ni cuenta en los conteos de fotos que la 001 informa al eliminar una marca, una carpeta o una prenda (RF-4, RF-14 y RF-35 de la 001), y se conserva al archivar o eliminar prendas, variantes, marcas y carpetas (RF-16, RF-40, RF-41). Esta spec no cambia la 001: el plan deberá resolver cómo una foto pasa a poder pertenecer también a una nota.
- **Respeta la spec 002 sin tocarla:** los insumos y las notas no llevan stock, no suman unidades y no cambian estados ni conteos de prendas, marcas, carpetas y conjuntos (RF-40). La tilde de «comprado» de un insumo no es stock: no hay cantidades numéricas ni totales, solo un texto (RF-1).
- **Queda fuera de la búsqueda de la spec 003:** la 003 busca y filtra solo prendas y conjuntos, y esta spec confirma que los insumos y las notas no aparecen en Inicio ni se ofrecen como filtros (RF-39), con lo que queda resuelto su fuera de alcance «Insumos y notas con fotos».
- **Completa el fuera de alcance de la spec 001:** la 001 dejó pendiente la «Lista de insumos y notas con fotos»; acá se definen como dos listas globales del taller, sin cambiar el modelo de marcas, carpetas, prendas, variantes, talles ni conjuntos. Cada lista es una sola para el taller, no una por persona; la sincronización entre los dos celulares queda fuera de alcance (spec posterior).
- **Respeta RF-59 de la spec 001:** no hay autor ni historial tampoco en los insumos y las notas (RF-42).
- **Respeta RF-36 de la spec 001 y la guía de diseño:** las listas vacías muestran «Todavía no hay insumos» o «Todavía no hay notas» y la acción de agregar (RF-15, RF-25), y la barra inferior pasa a cuatro secciones como anticipa `docs/design.md` (RF-38).
- **`docs/design.md` ya acompaña la edición de esta spec.** La guía se actualizó antes de implementar T5 con «Editar» en el menú de acciones de cada insumo y en el detalle de cada nota, sus hojas de edición con los valores precargados y los mismos errores del alta, y conserva que no hay reemplazo de foto ni autor, fecha de modificación o historial (RF-45 a RF-60).

## Fuera de alcance

- Asociar insumos o notas a una marca, a una carpeta o a una prenda.
- Buscar, filtrar u ordenar a mano insumos o notas; solo se usa el orden de RF-43 y RF-44.
- Archivar insumos o notas: los insumos están pendientes o comprados, y lo que no se usa se elimina; no hay papelera.
- Historial de cambios, autor, fecha de compra, recordatorios o alertas de reposición.
- Cantidades numéricas de insumos, unidades fijas, conversión entre unidades, costos, precios, proveedores o stock de insumos.
- Reemplazar una foto de una nota en su lugar; editar el título o el texto no toca las fotos, que se siguen agregando y quitando una por una (RF-58).
- Editar una foto de una nota —recortarla o girarla—: la edición de la nota no toca las fotos (RF-58).
- Compartir o exportar insumos y notas (por ejemplo, a PDF o a otra app).
- Stock de prendas y búsqueda de prendas (specs 001 a 003); instalación como app (spec 006); uso compartido entre dos celulares queda fuera de alcance (spec posterior).

## Criterios de finalización

- [x] Se puede agregar un insumo con nombre y cantidad escrita tal como se dice («2 metros»), y se ve en la lista junto a los demás.
- [x] Nombre o cantidad vacíos se rechazan con su mensaje; el nombre de 81 caracteres y la cantidad de 41 se rechazan con el máximo, y un nombre de 80 y una cantidad de 40 se aceptan.
- [x] Dos insumos con el mismo nombre se aceptan aunque tengan la misma cantidad, y dos notas pueden titularse igual.
- [x] Un insumo se tilda y se destilda sin confirmación, y vuelve a su lugar en el grupo de pendientes.
- [x] «Limpiar comprados» pide confirmación, informa cuántos borra y conserva los pendientes; sin comprados, la acción no aparece y no se ve un grupo de comprados vacío.
- [x] Borrar un insumo pide confirmación y no borra nada hasta confirmar.
- [x] La lista de insumos vacía muestra «Todavía no hay insumos» y la acción de agregar.
- [x] Se puede crear una nota solo con título, una con texto y una con cinco fotos.
- [x] Un título vacío se rechaza; el título de 81 caracteres y el texto de 2001 se rechazan con su máximo, y el de 80 y el de 2000 se aceptan.
- [x] La nota abierta muestra título, texto completo y fotos; sin texto no se ve la sección de texto y sin fotos no se ve la tira, pero sí el área de agregar.
- [x] A una nota sin fotos —creada solo con título o después de quitarle la última— se le puede agregar una foto y aparece la tira.
- [x] La sexta foto de una nota se rechaza con el mensaje de que el máximo es cinco, y la sexta foto tampoco se ofrece.
- [x] Una foto de una nota queda con un lado mayor de hasta 1600 píxeles, una menor no se agranda, el original del celular sigue intacto y la foto agregada a una nota ya creada también se comprime.
- [x] Una subida cortada no deja foto parcial y se puede reintentar; un archivo que no es una imagen se rechaza con el motivo; si pasa al crear la nota, el título y el texto se conservan y la nota se crea con las fotos válidas.
- [ ] En el Android real, al crear una nota y al agregar una foto a una nota abierta, «Sacar foto» abre la cámara y «Elegir de la galería» abre la galería, cada botón hace solo lo suyo y ninguno abre la opción del otro (RF-30).
- [x] Quitar una foto de una nota pide confirmación, la elimina, conserva el resto en su orden y libera un lugar del cupo de cinco.
- [x] A 390 píxeles, debajo de cada foto ya subida de una nota hay solo el botón «Eliminar», y «Sacar foto» y «Elegir de la galería» aparecen una sola vez, en el área de agregar; no hay acción de reemplazo: para cambiar una foto se elimina y se agrega otra (RF-23, RF-26, RF-33).
- [x] Borrar una nota pide confirmación, informa cuántas fotos se eliminan y, al confirmar, no queda nada de la nota.
- [ ] Tocar una foto de una nota abre el visor a pantalla completa con la versión guardada de hasta 1600 píxeles; «Cerrar» vuelve a la nota, anterior y siguiente cambian de foto sin cerrarlo y el zoom de dos dedos funciona.
- [x] La lista de notas vacía muestra «Todavía no hay notas» y la acción de agregar.
- [x] Los insumos y las notas no dependen de marcas ni prendas, no cambian el stock ni los conteos y no aparecen en la búsqueda de Inicio.
- [x] Las fotos de una nota no ocupan el cupo de cinco de una prenda ni suman a los conteos de fotos al eliminar una marca, una carpeta o una prenda.
- [x] Eliminar una marca, una carpeta, una prenda o una variante, o archivar una prenda, deja los insumos y las notas como estaban, con sus fotos.
- [x] La barra inferior muestra Inicio, Marcas, Insumos y Notas, con la sección activa marcada y el cambio desde cualquier pantalla principal; no se muestra en el visor, en las hojas de alta ni en los diálogos.
- [x] Los insumos se ven con los pendientes primero y, dentro de cada grupo, en el orden de alta; las notas, con la última creada primero, y agregar o quitar fotos no cambia ese orden.
- [x] Ninguna pantalla de Insumos ni de Notas muestra autor ni historial.
- [x] En la vista de 390 píxeles no hay desplazamiento de costado y los controles miden al menos 44 píxeles.
- [x] Todos los textos de la interfaz están en español.
- [x] Actualizar la app con insumos y notas cargados conserva todo, incluidas las fotos.
- [x] Las fotos de las notas se guardan solo comprimidas, la miniatura de la lista es esa misma foto mostrada chica y el visor usa esa misma versión, sin copias nuevas; el guardado se comprueba con test y el visor a mano.
- [x] Se puede editar el nombre y la cantidad de un insumo, y la cantidad se sigue guardando tal como se escribió («2 metros»), recortada y como texto libre.
- [x] Editar un insumo con el nombre o la cantidad vacíos, o con un nombre de 81 o una cantidad de 41 caracteres, se rechaza con el mismo mensaje del alta y el insumo queda como estaba.
- [x] Editar un insumo no cambia su tilde de «comprado» ni su lugar en la lista.
- [x] Se puede editar el título y el texto de una nota sin perder sus fotos, su orden, su miniatura ni su lugar en la lista.
- [x] Editar una nota con el título vacío o de 81 caracteres, o con un texto de 2001, se rechaza con el mismo mensaje del alta y la nota conserva sus valores anteriores.
- [x] Editar no pide confirmación y la edición no muestra autor, fecha de modificación ni historial.
- [x] «Editar» está en el menú de acciones de cada insumo y en el detalle de cada nota, con al menos 44 píxeles de área táctil, y cerrar la edición sin confirmar no guarda nada.
- [x] La tabla de trazabilidad está completa: cada RF y RNF tiene su test o su prueba manual.
- [x] No quedan dudas abiertas.

La tabla de trazabilidad es la cobertura completa de cada RF y RNF; esta lista es el resumen de aceptación. RNF-1, RNF-2 y RNF-3 se verifican a mano; RNF-4 se verifica con test en la parte de almacenamiento y a mano solo en el visor.

> **Correcciones de campo (09/12/2026):** la prueba en el Android real mostró que un solo botón de foto abre solo la galería; RF-30 pasa a dos acciones separadas, «Sacar foto» y «Elegir de la galería», al crear la nota y en una nota abierta. Se implementa en la tarea T11 de la spec 001, porque el componente de fotos y el visor son compartidos; acá no hay tarea nueva ni se duplica T11 (ver `tasks.md`).

### Trazabilidad RF → test o prueba manual

| RF | Verificación |
| --- | --- |
| RF-1 | Test: agregar un insumo («Elástico», «2 metros») y comprobar que vive en la lista única del taller y que no cambia el stock ni los conteos de marcas, carpetas y prendas. Manual: la cantidad se ve tal como se escribió. |
| RF-2 | Test: abrir Insumos devuelve cada insumo con su nombre, su cantidad y su tilde. Manual: revisar a 390 px. |
| RF-3 | Test: agregar un insumo con nombre y cantidad lo suma a la lista sin tilde. |
| RF-4 | Test: nombre «» y «   » → error «el nombre es obligatorio» y el insumo no se agrega. |
| RF-5 | Test: cantidad «» y «   » → error «la cantidad es obligatoria» y el insumo no se agrega. |
| RF-6 | Test: «  Elástico  » y « 2 metros » se guardan recortados; «Ñandú 100 %» y «1/2 metro» se guardan y se muestran igual. |
| RF-7 | Test: nombre de 80 caracteres se acepta; de 81 se rechaza con «el máximo es 80 caracteres». |
| RF-8 | Test: cantidad de 40 caracteres se acepta; de 41 se rechaza con «el máximo es 40 caracteres». |
| RF-9 | Test: dos insumos llamados «Elástico» con cantidades distintas y dos con la misma cantidad se aceptan y se ven como dos filas; dos notas con el mismo título se aceptan; editar un insumo hasta dejarlo con el nombre de otro insumo se acepta, y editar una nota hasta dejarla con el título de otra también. |
| RF-10 | Test: tildar un insumo lo deja comprado, lo mueve al grupo de comprados, no pide confirmación y sigue tildado al reabrir la lista. |
| RF-11 | Test: destildar un insumo comprado lo devuelve a pendientes con el mismo nombre y la misma cantidad. |
| RF-12 | Test: borrar un insumo pendiente y uno comprado pide confirmación, no borra hasta confirmar y deja los demás intactos. |
| RF-13 | Test: con tres comprados y dos pendientes, «Limpiar comprados» informa tres y, al confirmar, quedan los dos pendientes; sin confirmar no se borra nada. |
| RF-14 | Test: sin comprados la acción no se ofrece y no hay grupo de comprados vacío; con uno aparece. Manual: revisar a 390 px. |
| RF-15 | Manual: con la lista de insumos vacía se ve «Todavía no hay insumos» y la acción de agregar. |
| RF-16 | Test: crear una nota solo con título, una con texto y una con cinco fotos; ninguna afecta el stock ni los conteos; las fotos de una nota no suman al cupo de una prenda ni a los conteos de fotos de la 001, y se conservan al eliminar o archivar prendas, variantes, marcas y carpetas. |
| RF-17 | Test: la lista muestra los títulos y la miniatura de la primera foto en el orden de alta de cada nota con fotos, que es la misma foto comprimida mostrada chica; una nota sin fotos se ve solo con su título. Manual: revisar a 390 px. |
| RF-18 | Test: en el alta de una nota, una con solo título se crea; una con texto y dos fotos se crea; sin título se rechaza (RF-19). |
| RF-19 | Test: título «» y «   » → error «el título es obligatorio» y la nota no se crea. |
| RF-20 | Test: «  Lista de compras  » se guarda recortado; un texto con saltos de línea se guarda, cuenta cada salto como un carácter y se muestra completo; un texto de 2000 caracteres que llega con los finales de línea que envía el navegador se acepta —guardado con un salto simple por línea— y el mismo texto con 2001 se rechaza. |
| RF-21 | Test: título de 80 caracteres se acepta; de 81 se rechaza con «el máximo es 80 caracteres». |
| RF-22 | Test: texto de 2000 caracteres se acepta; de 2001 se rechaza con «el máximo es 2000 caracteres». |
| RF-23 | Test: abrir una nota muestra título, texto y tira de fotos; una sin texto no muestra sección de texto; una sin fotos no muestra tira ni placeholder pero sí el área de agregar con los dos botones; una con cinco fotos —abierta o creada con cinco— no ofrece agregar; cada foto ya subida muestra solo «Eliminar». Manual: revisar a 390 px que una nota solo con título, y otra a la que se le quitó la última foto, muestran el área de agregar. |
| RF-24 | Test: borrar una nota con tres fotos informa tres y no borra hasta confirmar; una nota sin fotos también pide confirmación; al confirmar se vuelve a la lista y no queda título, texto ni fotos. |
| RF-25 | Manual: con la lista de notas vacía se ve «Todavía no hay notas» y la acción de agregar. |
| RF-26 | Test: cada foto ya subida muestra solo «Eliminar»; quitar una foto del medio de una nota con tres pide confirmación, deja dos en el mismo orden y no toca el título ni el texto; quitar la única foto deja la nota sin tira y con el área de agregar de los dos botones. |
| RF-27 | Test: una nota acepta cinco fotos al crearla y también cinco en total al agregarlas después; las fotos se muestran en el orden de alta, y la miniatura de la lista y la primera foto del visor son la primera agregada. |
| RF-28 | Test: la sexta foto de una nota → error «el máximo es cinco». |
| RF-29 | Test: una foto de 3000 px queda en 1600 px de lado mayor; una de 800 px queda igual; el archivo del celular sigue intacto; la foto agregada a una nota ya creada también se comprime. |
| RF-30 | Manual: en el Android real, al crear una nota y al agregar una foto a una nota abierta, «Sacar foto» abre la cámara y «Elegir de la galería» abre la galería; en la nota abierta los dos botones están una sola vez, en el área de agregar, y no en cada foto ya subida. Test de contrato del componente compartido: ver T11 de la spec 001. |
| RF-31 | Test: subir un PDF o un .txt a una nota → error con el motivo; al crear una nota con título, texto y un archivo que no es imagen, el título y el texto se conservan y la nota se crea con las fotos válidas. |
| RF-32 | Test: cortar la subida a mitad → no queda foto parcial y el reintento desde la nota creada funciona; al crear la nota, el título y el texto no se pierden y la nota queda con las fotos que llegaron. |
| RF-33 | Test: quitar una foto y agregar otra ocupa el mismo cupo de cinco; no existe acción de reemplazo; cada foto ya subida muestra solo «Eliminar» y el área de agregar tiene los dos botones una sola vez; a una nota sin fotos se le puede agregar una. Manual: no hay acción para reemplazar una foto, y el título y el texto se editan sin tocar las fotos (RF-52, RF-58). |
| RF-34 | Manual: tocar una foto de una nota y comprobar que el visor la muestra a pantalla completa con la versión guardada de hasta 1600 px, no la miniatura. |
| RF-35 | Manual: con dos o más fotos en una nota, usar anterior y siguiente y comprobar que cambia la foto sin cerrar el visor, en el orden de alta de la nota; con una sola foto los controles no aparecen. |
| RF-36 | Manual: tocar «Cerrar» y comprobar que se vuelve a la nota desde la que se abrió, con sus fotos como estaban. |
| RF-37 | Manual: en el Android real, ampliar una foto de una nota con dos dedos y volver a reducirla; el visor sigue abierto y en la misma foto. |
| RF-38 | Manual: a 390 px, la barra inferior muestra Inicio, Marcas, Insumos y Notas, marca la sección activa y lleva a cada una desde cualquier pantalla principal; el visor, las hojas de alta y los diálogos no muestran la barra. |
| RF-39 | Test: un insumo y una nota con la palabra «vestido» no cambian los resultados de Inicio al buscar «vestido», y los filtros de Inicio no ofrecen insumos ni notas. |
| RF-40 | Test: cargar insumos y notas no cambia el stock, los estados ni los conteos de marcas, carpetas y prendas. |
| RF-41 | Test: eliminar una marca con carpetas y prendas, o una prenda, o una variante, o archivar una prenda, deja los insumos y las notas iguales, con sus fotos. |
| RF-42 | Manual: ninguna pantalla de Insumos ni de Notas muestra autor ni historial. |
| RF-43 | Test: con pendientes y comprados, los pendientes se ven primero; el orden de alta dentro de cada grupo se mantiene al tildar y destildar. Manual: revisar a 390 px. |
| RF-44 | Test: tres notas creadas en orden dan la última creada primero; agregar o quitar fotos a una nota no la mueve de lugar. |
| RF-45 | Test: editar un insumo cambia su nombre y su cantidad ya escritos, guarda sin pedir confirmación y devuelve los valores nuevos; el insumo sigue existiendo. |
| RF-46 | Test: editar con nombre «» y «   » → error «el nombre es obligatorio» y el insumo conserva su nombre y su cantidad. |
| RF-47 | Test: editar con cantidad «» y «   » → error «la cantidad es obligatoria» y el insumo conserva su nombre y su cantidad. |
| RF-48 | Test: «  Elástico  » y « 2 metros » editados se guardan recortados; «1/2 metro» y «un poco» se guardan tal cual y se muestran igual. |
| RF-49 | Test: nombre editado de 80 caracteres se acepta; de 81 se rechaza con «el máximo es 80 caracteres» y el insumo no cambia. |
| RF-50 | Test: cantidad editada de 40 caracteres se acepta; de 41 se rechaza con «el máximo es 40 caracteres» y el insumo no cambia. |
| RF-51 | Test: editar un insumo comprado lo deja comprado y en el mismo lugar del grupo de comprados; editar uno pendiente lo deja pendiente y en su lugar. |
| RF-52 | Test: editar una nota con dos fotos cambia el título y el texto, no pide confirmación, no toca las fotos y no cambia la fecha de alta; la lista muestra el título nuevo y el conteo de fotos y la miniatura de la fila siguen iguales. |
| RF-53 | Test: editar con título «» y «   » → error «el título es obligatorio» y la nota conserva su título y su texto. |
| RF-54 | Test: un texto editado que llega con los finales de línea que envía el navegador se guarda con un salto simple por línea y cada salto cuenta uno —2000 se aceptan y 2001 se rechazan—; dejar el texto vacío se acepta. El recorte de un título editado («  Lista de compras  ») no tiene un test propio: lo cubre `notes.normalize`, ya probado en el alta, porque la edición reutiliza el mismo normalizador. |
| RF-55 | Test: título editado de 80 caracteres se acepta; de 81 se rechaza con «el máximo es 80 caracteres» y la nota no cambia. |
| RF-56 | Test: texto editado de 2000 caracteres se acepta; de 2001 se rechaza con «el máximo es 2000 caracteres» y la nota no cambia. |
| RF-57 | Test: con tres notas, editar la del medio la deja en el mismo lugar, con las mismas fotos en su orden, el mismo conteo de fotos y la misma miniatura, y la lista muestra el título nuevo. |
| RF-58 | Test: editar una nota no agrega, no quita ni reemplaza fotos; agregar y quitar fotos sigue por las acciones de la nota (RF-23, RF-26). Manual: la hoja de edición no ofrece fotos. |
| RF-59 | Test (API): guardar una edición de insumo y de nota responde sin pedir confirmación. Manual (vista): la hoja de edición no muestra autor, fecha de modificación ni historial. |
| RF-60 | Test: la edición de un insumo se abre desde «Editar» en el menú de acciones de su fila y la de una nota desde «Editar» en su detalle; cerrar la edición sin confirmar deja el insumo y la nota con sus valores, sus fotos y su lugar, sin guardar nada. Manual: a 390 px, «Editar» mide al menos 44 px en los dos lugares. |
| RNF-1 | Manual: a 390 px, recorrer Insumos, una nota y el visor; la página no se desplaza de costado y los botones, las tildes, los campos y las filas miden al menos 44 px. |
| RNF-2 | Manual: recorrer Insumos y Notas y comprobar que todos los textos están en español. |
| RNF-3 | Manual: actualizar la app con insumos pendientes y comprados y con notas con y sin fotos, y verificar que todo sigue igual. |
| RNF-4 | Test: cargar cinco fotos en una nota y comprobar que se guarda una sola versión comprimida por foto, sin archivos adicionales. Manual: el visor muestra esa misma versión y la miniatura de la lista es la misma foto mostrada chica. |

## Decisiones tomadas

- **Insumos: una lista global del taller, no por marca.** Los insumos son lo que hay que comprar para el taller, no un dato de un modelo ni de una marca; colgarlos de una marca obligaría a repetir el mismo elástico en cada una y a recorrer marcas para ver la lista de compras (RF-1). Es una sola lista para las dos personas, no una lista por persona: las dos ven y tocan la misma, y la sincronización entre los dos celulares queda fuera de alcance (spec posterior).
- **La cantidad de un insumo es texto libre.** «2 metros», «un poco» y «3 botones» no comparten unidad; un número obligaría a inventar una unidad y a convertir a mano. Se guarda tal cual y no se interpreta ni se convierte, así que tampoco se suma ni se muestra como total (RF-1, RF-6).
- **Longitudes: nombre de insumo hasta 80, cantidad hasta 40, título de nota hasta 80 y texto hasta 2000 caracteres, contados después de recortar los espacios de los extremos.** El nombre y el título siguen el máximo de 80 de la spec 001 (RF-56) para que un nombre se comporte igual en toda la app; 40 alcanza para «2 metros y medio de elástico de 3 cm» sin cortar lo que se quiere decir, y 2000 cubre una nota larga con saltos de línea sin convertirla en un documento; cada salto de línea cuenta como un carácter, porque se guarda y se muestra con sus saltos y los finales de línea que envía el navegador se normalizan a un salto simple (RF-6 a RF-8, RF-20 a RF-22).
- **Nombres de insumos repetidos permitidos.** Es un recordatorio de compras, no un catálogo: dos «Elástico» con la misma cantidad o con cantidades distintas son dos compras reales. Controlar la unicidad agregaría un error que nadie pidió y obligaría a inventar nombres; por la misma razón, los títulos de las notas tampoco se controlan (RF-9).
- **Tildar y destildar «comprado» no pide confirmación.** Es un cambio reversible con un solo toque y no borra nada; solo las bajas definitivas piden confirmación (RF-10, RF-11).
- **«Limpiar comprados» avisa cuántos borra; sin comprados, la acción no aparece.** Es un borrado en bloque y definitivo, así que el aviso dice el número exacto; ofrecer la acción con cero comprados sería un botón que no hace nada (RF-13, RF-14).
- **Notas: una lista global, con título obligatorio y texto y fotos opcionales.** Una nota del taller (una medida, un proveedor, una idea) no pertenece a una prenda ni a una marca; y muchas veces el título alcanza, así que exigir texto o fotos obligaría a rellenar para guardar. Es una sola lista para las dos personas, no una lista por persona (RF-16, RF-18).
- **Una foto de nota pertenece a la nota.** No es una foto de una prenda ni de una variante: tiene su propio dueño, así que no ocupa el cupo de cinco de ninguna prenda ni cuenta en los conteos de fotos que la 001 informa al eliminar una marca, una carpeta o una prenda (RF-4, RF-14 y RF-35 de la 001), y no se pierde al archivar o eliminar prendas, variantes, marcas y carpetas (RF-16, RF-40, RF-41). La 001 no cambia; el plan resolverá cómo una foto puede pertenecer también a una nota.
- **Las fotos de una nota reutilizan todo lo de las prendas de la 001.** Misma compresión a 1600 píxeles sin agrandar y sin guardar el original, sin un máximo de peso aparte porque la compresión cubre el tamaño del archivo (RF-20 de la 001), mismo rechazo de lo que no es una imagen, misma subida sin archivos parciales, mismo visor (pantalla completa, «Cerrar», anterior y siguiente, zoom de dos dedos) y mismo criterio de fotos: cada foto ya subida muestra solo «Eliminar» y los dos botones de agregar están una sola vez en el área de agregar, porque una foto no se reemplaza (RF-33; spec 001, RF-21, RF-25). Dos formas de guardar o de ver fotos serían dos lugares donde arreglar lo mismo, y reutilizar mantiene el peso de la app y el comportamiento que la usuaria ya conoce (RF-26 a RF-33, RF-34 a RF-37).
- **Una foto fallida no frena el alta de la nota.** Si la subida se corta o el archivo no es una imagen, la nota se crea con las fotos válidas —o sin la que falló— y el título y el texto escritos no se pierden; la foto fallida no queda a medias y se vuelve a intentar desde la nota ya creada, con la misma acción de agregar foto. Descartar toda la nota por una foto obligaría a escribir de nuevo lo que ya estaba escrito (RF-31, RF-32).
- **Se puede quitar una foto individual y liberar el cupo.** Una foto mal elegida no debe obligar a borrar la nota entera; como el cupo de cinco solo tiene sentido si después se puede volver a cargar, las fotos de una nota se agregan y se quitan una por una, también después de crearla, y quitar una del medio conserva el resto en su orden de alta (RF-23, RF-26, RF-27, RF-29).
- **Agregar una foto está siempre disponible mientras haya lugar.** La acción depende del cupo de cinco, no de que haya una tira de fotos: una nota creada solo con título, o a la que se le quitó la última foto, se ve sin tira y sin placeholder, pero con el área de agregar de los dos botones; si dependiera de la tira, esa nota nunca podría recibir su primera foto (RF-23, RF-26, RF-33).
- **No se reemplaza una foto y cada foto ya subida muestra solo «Eliminar».** Para cambiarla se quita y se agrega otra, que ocupa el mismo lugar del cupo; una acción de reemplazo sumaría un control para el mismo resultado y repetiría cámara y galería en cada foto. Por eso «Sacar foto» y «Elegir de la galería» aparecen una sola vez, en el área de agregar: menos botones por foto y un solo lugar donde agregar, el mismo criterio que en prendas, conjuntos y variantes (RF-33; spec 001, RF-21, RF-25).
- **Editar reutiliza las mismas validaciones y límites del alta.** Un insumo editado se recorta y se valida igual que uno nuevo —nombre obligatorio de hasta 80, cantidad obligatoria de hasta 40 y siempre texto libre—, y una nota editada también: título obligatorio de hasta 80, texto opcional de hasta 2000 con cada salto contado y los finales de línea normalizados, con los mismos mensajes del alta (RF-6 a RF-8, RF-18 a RF-22, RF-48 a RF-50, RF-54 a RF-56). Dos juegos de reglas dejarían guardados datos que la app no habría aceptado al crear, y un límite más estricto en una pantalla que en la otra haría que el mismo texto fuera válido al crearlo e inválido al corregirlo; reutilizar las reglas también evita duplicar mensajes y pruebas.
- **Editar no pide confirmación.** La confirmación existe para lo definitivo: borrar un insumo, limpiar los comprados, quitar una foto o borrar una nota. Editar no pierde nada —el insumo o la nota siguen ahí, con sus fotos y su lugar—, así que un aviso extra sería un paso de más en la corrección de todos los días (RF-45, RF-52, RF-59).
- **«Editar» vive donde ya están las acciones de cada cosa.** En un insumo, en el menú de acciones de su fila, el mismo que borra; en una nota, en su detalle, donde se lee el texto que se va a corregir. No se agrega una pantalla nueva ni un botón suelto por fila: una sola acción por lugar, con 44 píxeles como el resto, y cerrar la edición sin confirmar no guarda nada porque editar es un cambio explícito (RF-45, RF-52, RF-60).
- **Editar no reordena ni cambia fechas ni estado.** Un insumo conserva su tilde de «comprado» y su lugar dentro de su grupo, y una nota conserva su fecha de alta y su posición en la lista, porque el orden cuenta cuándo se anotó cada cosa y no cuándo se corrigió; si editar moviera filas, corregir un nombre reacomodaría la lista que la usuaria estaba mirando y le costaría seguir el hilo, y una nota corregida no es una nota nueva (RF-51, RF-52, RF-57, RF-43, RF-44).
- **La edición de una nota no toca sus fotos.** Se cambian solo el título y el texto; las fotos se agregan y se quitan una por una con las acciones que ya existen en la nota, así que el cupo de cinco, el orden de alta y la miniatura de la lista no dependen de la edición y no hay dos formas de cambiar una foto (RF-33, RF-52, RF-57, RF-58).
- **Toda eliminación pide confirmación.** Borrar un insumo, limpiar los comprados, quitar una foto y borrar una nota son definitivos y sin papelera, en línea con la regla de la spec 001 de que toda baja se avisa (allí, RF-4, RF-14 y RF-35), así que el aviso dice qué se pierde: cuántos insumos en la limpieza y cuántas fotos al borrar una nota (RF-12, RF-13, RF-24, RF-26).
- **Orden simple y estable: insumos con pendientes primero y por orden de alta; notas con la última creada primero.** En insumos lo que importa es lo que falta comprar, y dentro de cada grupo el orden de alta hace que la lista no se reacomode al tildar; en notas lo último que se anotó es lo que se busca, como en una libreta, y «reciente» es la fecha de alta: agregar o quitar fotos no mueve la nota, porque lo anotado no cambió (RF-43, RF-44).
- **Lista de notas con el título y la miniatura de la primera foto, y nota abierta sin placeholder.** La fila de lista es chica y sirve para reconocer la nota; la miniatura es la misma foto comprimida mostrada chica, como en la 001, sin generar otra copia. El placeholder de la 001 existe porque en una ficha la foto es lo principal, mientras que una nota es texto y un hueco de imagen vacío sería ruido; en cambio la acción de agregar sí se ve siempre que haya lugar (RF-17, RF-23, RF-27; RNF-4).
- **Estados vacíos con texto en español y la acción de agregar.** Una pantalla vacía no explica nada; el texto dice qué falta y el botón evita buscar cómo empezar. Los textos son «Todavía no hay insumos» y «Todavía no hay notas», con el mismo patrón de `docs/design.md`; el grupo de comprados no se muestra vacío, así que no hay un cuarto texto (RF-14, RF-15, RF-25).
- **La barra inferior pasa a cuatro secciones: Inicio, Marcas, Insumos y Notas.** Es lo que anticipa `docs/design.md`; Insumos y Notas son secciones del taller, no datos de una marca, así que viven al mismo nivel que Marcas y se llega en un toque. La barra es de las pantallas principales: el visor, las hojas de alta y los diálogos ocupan la pantalla y no la muestran (RF-38).
- **Sin autor ni historial.** Son dos personas con el mismo nivel de acceso y sin usuarios ni autoría (spec 005), y la spec 001 ya fijó que no se registra autoría; anotar quién tildó o editó un insumo o una nota sumaría pasos sin aportar, y una edición tampoco guarda fecha de modificación ni la versión anterior (RF-42, RF-59).
- **No se archiva ni se busca lo que no es una prenda.** Un insumo se compra o se borra y una nota se lee o se borra; archivar y buscar agregarían dos formas más de ocultar y de encontrar, para listas que se recorren de un vistazo. La búsqueda de Inicio sigue siendo solo de prendas y conjuntos (RF-39, fuera de alcance).

No hay dudas abiertas: lo que la spec no fija expresamente quedó resuelto en «Decisiones tomadas», siempre con la opción más simple. La spec está aprobada y la edición quedó implementada en la tarea T5 del plan, así que sus criterios ya están marcados; los que siguen sin marcar son dos pruebas en el Android real: la cámara y la galería (RF-30) y el visor —abrir, «Cerrar», anterior y siguiente y zoom de dos dedos (RF-37)—. El layout a 390 píxeles con solo «Eliminar» debajo de cada foto ya subida y los dos botones una sola vez en el área de agregar, sin reemplazo, quedó verificado en local en T25 (RF-23, RF-26, RF-33).
