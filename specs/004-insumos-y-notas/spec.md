# Spec 004 · Insumos y notas

> Estado: APROBADA. Describe el qué y el porqué; no nombra tecnología (eso va en `plan.md`).

## Contexto y objetivo

Con las fichas de la spec 001, el stock de la spec 002 y la búsqueda de la spec 003, la app ya cubre las prendas. Pero en el taller hay dos cosas que no son prendas y siguen anotadas en papeles o en el chat del celular: **qué insumos hay que comprar** y **notas sueltas** con una medida, un proveedor o una idea, muchas veces con una foto.

Esta spec agrega dos listas únicas del taller, sin relación con marcas ni prendas:

- **Insumos:** cada insumo tiene un nombre y una cantidad anotada a mano —«2 metros», «un poco», «3 botones»— y una tilde de «comprado» para saber qué falta. Se agrega, se borra de a uno y se pueden limpiar todos los comprados de una vez.
- **Notas:** cada nota tiene un título obligatorio, un texto opcional y hasta cinco fotos opcionales; puede ser solo un título. Se ven completas, con sus fotos en el mismo visor que ya usan las prendas, y se borran con confirmación informando cuántas fotos se pierden. Las fotos son de la nota y no de una prenda ni de una variante: no ocupan el cupo de cinco de ninguna prenda y no se pierden al archivar o eliminar prendas, variantes, marcas o carpetas.

En el taller un insumo no se cuenta siempre en unidades: «2 metros», «un poco» y «3 botones» conviven en la misma lista. Por eso la cantidad es **texto libre** y no un número: obligar a un número obligaría a inventar una unidad y a convertir a mano lo que la usuaria ya sabe decir.

Las dos secciones se suman a la barra inferior, que pasa a tener cuatro: Inicio, Marcas, Insumos y Notas.

## Usuarios / actores

- **Usuaria del taller:** quien anota los insumos que faltan y guarda notas con fotos, desde un celular Android, dentro del taller.
- Son las dos personas del taller, con el mismo nivel de acceso: hay una única lista de insumos y una única lista de notas del taller, no una lista por persona.
- Esta spec asume un solo dispositivo a la vez: no contempla que dos personas editen los insumos o las notas al mismo tiempo. El uso compartido entre dos celulares se trata en la spec 005.

## Historias de usuario

- Como usuaria, quiero anotar qué insumo falta comprar con la cantidad tal como la digo, para no olvidarme ni tener que pasarla a números.
- Como usuaria, quiero tildar lo que ya compré y poder destildarlo si me equivoqué, para ver de un vistazo qué falta.
- Como usuaria, quiero limpiar de una vez los insumos comprados, para que la lista no crezca sin control.
- Como usuaria, quiero que borrar un insumo o limpiar los comprados me avise antes, para no borrar por error.
- Como usuaria, quiero guardar una nota con un título, un texto y fotos, para consultar después una medida, un proveedor o una idea, aunque tenga el celular lleno de fotos sueltas.
- Como usuaria, quiero ver la nota completa y abrir una de sus fotos a pantalla completa, para revisar el detalle.
- Como usuaria, quiero que borrar una nota me diga cuántas fotos se pierden, para decidir con la información a la vista.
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
- RF-20 (ubicuo): EL SISTEMA recortará los espacios al inicio y al final del título y del texto antes de guardarlos y antes de contar su longitud, aceptará títulos de hasta 80 caracteres y textos de hasta 2000 caracteres —cada salto de línea cuenta como un carácter del texto—, y los guardará y mostrará tal cual se escribieron.
- RF-21 (error): SI el título de una nota supera los 80 caracteres, ENTONCES EL SISTEMA rechazará la operación e informará que el máximo es 80 caracteres.
- RF-22 (error): SI el texto de una nota supera los 2000 caracteres, ENTONCES EL SISTEMA rechazará la operación e informará que el máximo es 2000 caracteres.
- RF-23 (evento): CUANDO el usuario abra una nota, EL SISTEMA mostrará su título, su texto completo con los saltos de línea tal como se escribieron y, si tiene al menos una foto, su tira de fotos; la acción de agregar una foto estará disponible siempre que la nota tenga menos de cinco fotos, haya o no tira de fotos, así que una nota sin fotos se verá sin tira de fotos y sin placeholder, pero con la acción de agregar una foto. Una nota sin texto se verá sin la sección de texto; con cinco fotos no se ofrecerá agregar.
- RF-24 (evento): CUANDO el usuario pida borrar una nota, EL SISTEMA pedirá confirmación e informará cuántas fotos se eliminan cuando la nota tenga al menos una, y solo la eliminará junto con su texto y sus fotos cuando el usuario confirme, volviendo a la lista de notas.
- RF-25 (estado): MIENTRAS no haya ninguna nota, EL SISTEMA mostrará en Notas el texto «Todavía no hay notas» junto a la acción de agregar, con el mismo patrón de los estados vacíos de `docs/design.md`.
- RF-26 (evento): CUANDO el usuario pida quitar una foto individual de una nota, EL SISTEMA pedirá confirmación y, al confirmar, la eliminará y liberará un lugar del cupo de cinco (RF-27), conservando el título, el texto y las demás fotos en su orden (RF-27); si era la última foto, la nota quedará sin tira de fotos y conservará la acción de agregar una foto (RF-23).

### Fotos de las notas

- RF-27 (ubicuo): EL SISTEMA permitirá hasta cinco fotos por nota, tanto al crearla como después, y las mostrará en el orden en que se agregaron, de la más antigua a la más nueva; ese orden define cuál es «la primera foto», la que se usa como miniatura en la lista (RF-17) y la que se ve primero en el visor (RF-35).
- RF-28 (error): SI el usuario intenta agregar una sexta foto a una nota, ENTONCES EL SISTEMA rechazará la operación e informará que el máximo es cinco.
- RF-29 (evento): CUANDO el usuario agregue una foto a una nota, al crearla o desde una nota ya abierta, EL SISTEMA la comprimirá para que su lado mayor quede de hasta 1600 píxeles, sin agrandar las imágenes menores, y guardará solo la versión comprimida; el archivo original del celular no se modifica ni se borra.
- RF-30 (evento): CUANDO el usuario agregue una foto a una nota desde un celular, EL SISTEMA le permitirá tomarla en ese momento con la cámara o elegirla de la galería.
- RF-31 (error): SI el archivo elegido para una nota no es una imagen, ENTONCES EL SISTEMA lo rechazará, informará el motivo y no lo agregará a la nota; si ocurre al crear la nota, el título y el texto ya escritos se conservarán y la nota se creará con las demás fotos.
- RF-32 (error): SI la subida de una foto de una nota falla o se corta antes de terminar, ENTONCES EL SISTEMA no guardará una foto parcial ni una foto incompleta, informará el motivo del fallo y permitirá reintentar; si ocurre al crear la nota, la nota se creará con las fotos que sí se subieron —o sin la foto fallida—, el título y el texto ya escritos no se perderán, la foto fallida no quedará en la nota y el reintento se hará desde la nota ya creada, con la misma acción de agregar una foto (RF-23).
- RF-33 (ubicuo): EL SISTEMA no ofrecerá reemplazar una foto de una nota ni editar su título o su texto después de creada: para cambiar una foto se quita y se agrega otra, con el mismo cupo de cinco (RF-26, RF-29), y las fotos de una nota se agregan y se quitan una por una. Agregar una foto se ofrece siempre que la nota tenga menos de cinco, aunque no tenga ninguna todavía (RF-23, RF-27).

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
- Nota sin fotos —solo con título o a la que se le quitó la última foto—: no muestra tira de fotos ni placeholder, pero sí la acción de agregar una foto, y al agregarla aparece la tira.
- Nota con una foto en el medio de otras dos: al quitarla, las otras dos se conservan en el mismo orden.
- Título de nota vacío o con solo espacios: se rechaza; título de 80 caracteres se acepta y de 81 se rechaza.
- Texto de nota de 2000 caracteres con saltos de línea, contando cada salto como un carácter (se acepta), y de 2001 (se rechaza).
- Nota con cinco fotos: no se ofrece agregar una más; el intento de sexta foto se rechaza.
- Nota con dos fotos: se quita una, queda una y se puede volver a agregar hasta cinco.
- Nota a la que se le quita la única foto: queda con su título y su texto, sin tira de fotos y con la acción de agregar una foto.
- Foto de una nota que no es una imagen, y subida que se corta a mitad: se rechazan sin foto parcial; si pasa al crear la nota, el título y el texto se conservan, la nota se crea con las demás fotos y la foto se agrega después desde la nota.
- Borrar una nota con tres fotos: el aviso informa tres fotos; borrar una nota sin fotos también pide confirmación.
- Insumos y notas que existen antes y después de eliminar una marca, una carpeta, una prenda o una variante, o de archivar una prenda: siguen igual, con sus fotos.
- Palabra que está en un insumo o en una nota: buscarla en Inicio no cambia los resultados de prendas y conjuntos.
- Nota con una, tres y cinco fotos: la miniatura de la lista es la primera foto en el orden de alta, y agregar o quitar fotos después no cambia el lugar de la nota en la lista.
- Barra inferior a 390 píxeles: las cuatro secciones se ven completas, sin desplazamiento de costado, con al menos 44 píxeles de área táctil cada una.
- Barra inferior con el visor de una foto abierto o con una hoja de alta o un diálogo de confirmación en pantalla: la barra no se muestra.
- Nota con cinco fotos abierta en el visor: anterior y siguiente recorren las cinco sin cerrarlo.
- Actualizar la app con insumos pendientes y comprados y con notas con y sin fotos: todo sigue igual.

## Relación con las specs 001 a 003

- **Reutiliza las fotos y el visor de la spec 001:** las fotos de una nota se rigen por las mismas reglas que las de una prenda —máximo cinco por nota, sin compartir ese cupo con ninguna prenda, compresión a un lado mayor de hasta 1600 píxeles sin agrandar y sin guardar el original, cámara o galería, rechazo de lo que no es una imagen, subida cortada sin dejar archivos parciales, y visor a pantalla completa con «Cerrar», anterior y siguiente y zoom de dos dedos— (RF-26 a RF-32 y RF-34 a RF-37), con la única diferencia de que una foto de nota no se reemplaza (RF-33). No se crea una segunda forma de guardar ni de ver fotos.
- **Suma un dueño nuevo al modelo de fotos de la 001:** una foto de nota pertenece a la nota, no a una prenda ni a una variante, y por eso no ocupa el cupo de cinco de una prenda ni cuenta en los conteos de fotos que la 001 informa al eliminar una marca, una carpeta o una prenda (RF-4, RF-14 y RF-35 de la 001), y se conserva al archivar o eliminar prendas, variantes, marcas y carpetas (RF-16, RF-40, RF-41). Esta spec no cambia la 001: el plan deberá resolver cómo una foto pasa a poder pertenecer también a una nota.
- **Respeta la spec 002 sin tocarla:** los insumos y las notas no llevan stock, no suman unidades y no cambian estados ni conteos de prendas, marcas, carpetas y conjuntos (RF-40). La tilde de «comprado» de un insumo no es stock: no hay cantidades numéricas ni totales, solo un texto (RF-1).
- **Queda fuera de la búsqueda de la spec 003:** la 003 busca y filtra solo prendas y conjuntos, y esta spec confirma que los insumos y las notas no aparecen en Inicio ni se ofrecen como filtros (RF-39), con lo que queda resuelto su fuera de alcance «Insumos y notas con fotos».
- **Completa el fuera de alcance de la spec 001:** la 001 dejó pendiente la «Lista de insumos y notas con fotos»; acá se definen como dos listas globales del taller, sin cambiar el modelo de marcas, carpetas, prendas, variantes, talles ni conjuntos. Cada lista es una sola para el taller, no una por persona; la sincronización entre los dos celulares es la spec 005.
- **Respeta RF-59 de la spec 001:** no hay autor ni historial tampoco en los insumos y las notas (RF-42).
- **Respeta RF-36 de la spec 001 y la guía de diseño:** las listas vacías muestran «Todavía no hay insumos» o «Todavía no hay notas» y la acción de agregar (RF-15, RF-25), y la barra inferior pasa a cuatro secciones como anticipa `docs/design.md` (RF-38).

## Fuera de alcance

- Editar el título o el texto de una nota después de crearla; para corregirlos hay que borrarla y volver a crearla. (Sus fotos sí se agregan y se quitan, RF-26, RF-29, RF-33.)
- Editar un insumo después de crearlo, incluido cambiarle la cantidad: se borra y se vuelve a agregar.
- Asociar insumos o notas a una marca, a una carpeta o a una prenda.
- Buscar, filtrar u ordenar a mano insumos o notas; solo se usa el orden de RF-43 y RF-44.
- Archivar insumos o notas: los insumos están pendientes o comprados, y lo que no se usa se elimina; no hay papelera.
- Historial de cambios, autor, fecha de compra, recordatorios o alertas de reposición.
- Cantidades numéricas de insumos, unidades fijas, conversión entre unidades, costos, precios, proveedores o stock de insumos.
- Reemplazar una foto de una nota en su lugar.
- Compartir o exportar insumos y notas (por ejemplo, a PDF o a otra app).
- Stock de prendas, búsqueda de prendas, instalación como app y uso compartido entre dos celulares (specs 001 a 003 y 005).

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
- [x] La nota abierta muestra título, texto completo y fotos; sin texto no se ve la sección de texto y sin fotos no se ve la tira, pero sí la acción de agregar una foto.
- [x] A una nota sin fotos —creada solo con título o después de quitarle la última— se le puede agregar una foto y aparece la tira.
- [x] La sexta foto de una nota se rechaza con el mensaje de que el máximo es cinco, y la sexta foto tampoco se ofrece.
- [x] Una foto de una nota queda con un lado mayor de hasta 1600 píxeles, una menor no se agranda, el original del celular sigue intacto y la foto agregada a una nota ya creada también se comprime.
- [x] Una subida cortada no deja foto parcial y se puede reintentar; un archivo que no es una imagen se rechaza con el motivo; si pasa al crear la nota, el título y el texto se conservan y la nota se crea con las fotos válidas.
- [ ] En el celular se puede tomar una foto con la cámara o elegirla de la galería, al crear una nota y al agregar una foto a una nota abierta.
- [x] Quitar una foto de una nota pide confirmación, la elimina, conserva el resto en su orden y libera un lugar del cupo de cinco.
- [x] No hay acción para reemplazar una foto ni para editar el título o el texto de una nota creada.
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
- [x] La tabla de trazabilidad está completa: cada RF y RNF tiene su test o su prueba manual.
- [x] No quedan dudas abiertas.

La tabla de trazabilidad es la cobertura completa de cada RF y RNF; esta lista es el resumen de aceptación. RNF-1, RNF-2 y RNF-3 se verifican a mano; RNF-4 se verifica con test en la parte de almacenamiento y a mano solo en el visor.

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
| RF-9 | Test: dos insumos llamados «Elástico» con cantidades distintas y dos con la misma cantidad se aceptan y se ven como dos filas; dos notas con el mismo título se aceptan. |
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
| RF-20 | Test: «  Lista de compras  » se guarda recortado; un texto con saltos de línea se guarda, cuenta cada salto como un carácter y se muestra completo. |
| RF-21 | Test: título de 80 caracteres se acepta; de 81 se rechaza con «el máximo es 80 caracteres». |
| RF-22 | Test: texto de 2000 caracteres se acepta; de 2001 se rechaza con «el máximo es 2000 caracteres». |
| RF-23 | Test: abrir una nota muestra título, texto y tira de fotos; una sin texto no muestra sección de texto; una sin fotos no muestra tira ni placeholder pero sí ofrece agregar una foto; una con cinco fotos no ofrece agregar. Manual: revisar a 390 px que una nota solo con título, y otra a la que se le quitó la última foto, muestran la acción de agregar. |
| RF-24 | Test: borrar una nota con tres fotos informa tres y no borra hasta confirmar; una nota sin fotos también pide confirmación; al confirmar se vuelve a la lista y no queda título, texto ni fotos. |
| RF-25 | Manual: con la lista de notas vacía se ve «Todavía no hay notas» y la acción de agregar. |
| RF-26 | Test: quitar una foto del medio de una nota con tres pide confirmación, deja dos en el mismo orden y no toca el título ni el texto; quitar la única foto deja la nota sin tira y con la acción de agregar. |
| RF-27 | Test: una nota acepta cinco fotos al crearla y también cinco en total al agregarlas después; las fotos se muestran en el orden de alta, y la miniatura de la lista y la primera foto del visor son la primera agregada. |
| RF-28 | Test: la sexta foto de una nota → error «el máximo es cinco». |
| RF-29 | Test: una foto de 3000 px queda en 1600 px de lado mayor; una de 800 px queda igual; el archivo del celular sigue intacto; la foto agregada a una nota ya creada también se comprime. |
| RF-30 | Manual: en el celular, tomar una foto con la cámara y elegir otra de la galería, al crear una nota y al agregar una foto a una nota abierta. |
| RF-31 | Test: subir un PDF o un .txt a una nota → error con el motivo; al crear una nota con título, texto y un archivo que no es imagen, el título y el texto se conservan y la nota se crea con las fotos válidas. |
| RF-32 | Test: cortar la subida a mitad → no queda foto parcial y el reintento desde la nota creada funciona; al crear la nota, el título y el texto no se pierden y la nota queda con las fotos que llegaron. |
| RF-33 | Test: quitar una foto y agregar otra ocupa el mismo cupo de cinco; no existe acción de reemplazo; a una nota sin fotos se le puede agregar una. Manual: no hay acción para editar el título ni el texto de una nota creada. |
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
| RNF-1 | Manual: a 390 px, recorrer Insumos, una nota y el visor; la página no se desplaza de costado y los botones, las tildes, los campos y las filas miden al menos 44 px. |
| RNF-2 | Manual: recorrer Insumos y Notas y comprobar que todos los textos están en español. |
| RNF-3 | Manual: actualizar la app con insumos pendientes y comprados y con notas con y sin fotos, y verificar que todo sigue igual. |
| RNF-4 | Test: cargar cinco fotos en una nota y comprobar que se guarda una sola versión comprimida por foto, sin archivos adicionales. Manual: el visor muestra esa misma versión y la miniatura de la lista es la misma foto mostrada chica. |

## Decisiones tomadas

- **Insumos: una lista global del taller, no por marca.** Los insumos son lo que hay que comprar para el taller, no un dato de un modelo ni de una marca; colgarlos de una marca obligaría a repetir el mismo elástico en cada una y a recorrer marcas para ver la lista de compras (RF-1). Es una sola lista para las dos personas, no una lista por persona: las dos ven y tocan la misma, y la sincronización entre los dos celulares es la spec 005.
- **La cantidad de un insumo es texto libre.** «2 metros», «un poco» y «3 botones» no comparten unidad; un número obligaría a inventar una unidad y a convertir a mano. Se guarda tal cual y no se interpreta ni se convierte, así que tampoco se suma ni se muestra como total (RF-1, RF-6).
- **Longitudes: nombre de insumo hasta 80, cantidad hasta 40, título de nota hasta 80 y texto hasta 2000 caracteres, contados después de recortar los espacios de los extremos.** El nombre y el título siguen el máximo de 80 de la spec 001 (RF-56) para que un nombre se comporte igual en toda la app; 40 alcanza para «2 metros y medio de elástico de 3 cm» sin cortar lo que se quiere decir, y 2000 cubre una nota larga con saltos de línea sin convertirla en un documento; cada salto de línea cuenta como un carácter, porque se guarda y se muestra tal cual (RF-6 a RF-8, RF-20 a RF-22).
- **Nombres de insumos repetidos permitidos.** Es un recordatorio de compras, no un catálogo: dos «Elástico» con la misma cantidad o con cantidades distintas son dos compras reales. Controlar la unicidad agregaría un error que nadie pidió y obligaría a inventar nombres; por la misma razón, los títulos de las notas tampoco se controlan (RF-9).
- **Tildar y destildar «comprado» no pide confirmación.** Es un cambio reversible con un solo toque y no borra nada; solo las bajas definitivas piden confirmación (RF-10, RF-11).
- **«Limpiar comprados» avisa cuántos borra; sin comprados, la acción no aparece.** Es un borrado en bloque y definitivo, así que el aviso dice el número exacto; ofrecer la acción con cero comprados sería un botón que no hace nada (RF-13, RF-14).
- **Notas: una lista global, con título obligatorio y texto y fotos opcionales.** Una nota del taller (una medida, un proveedor, una idea) no pertenece a una prenda ni a una marca; y muchas veces el título alcanza, así que exigir texto o fotos obligaría a rellenar para guardar. Es una sola lista para las dos personas, no una lista por persona (RF-16, RF-18).
- **Una foto de nota pertenece a la nota.** No es una foto de una prenda ni de una variante: tiene su propio dueño, así que no ocupa el cupo de cinco de ninguna prenda ni cuenta en los conteos de fotos que la 001 informa al eliminar una marca, una carpeta o una prenda (RF-4, RF-14 y RF-35 de la 001), y no se pierde al archivar o eliminar prendas, variantes, marcas y carpetas (RF-16, RF-40, RF-41). La 001 no cambia; el plan resolverá cómo una foto puede pertenecer también a una nota.
- **Las fotos de una nota reutilizan todo lo de las prendas de la 001, salvo el reemplazo.** Misma compresión a 1600 píxeles sin agrandar y sin guardar el original, sin un máximo de peso aparte porque la compresión cubre el tamaño del archivo (RF-20 de la 001), mismo rechazo de lo que no es una imagen, misma subida sin archivos parciales y mismo visor (pantalla completa, «Cerrar», anterior y siguiente, zoom de dos dedos). Dos formas de guardar o de ver fotos serían dos lugares donde arreglar lo mismo, y reutilizar mantiene el peso de la app y el comportamiento que la usuaria ya conoce; la única diferencia es que una foto de nota no se reemplaza (RF-26 a RF-33, RF-34 a RF-37).
- **Una foto fallida no frena el alta de la nota.** Si la subida se corta o el archivo no es una imagen, la nota se crea con las fotos válidas —o sin la que falló— y el título y el texto escritos no se pierden; la foto fallida no queda a medias y se vuelve a intentar desde la nota ya creada, con la misma acción de agregar foto. Descartar toda la nota por una foto obligaría a escribir de nuevo lo que ya estaba escrito (RF-31, RF-32).
- **Se puede quitar una foto individual y liberar el cupo.** Una foto mal elegida no debe obligar a borrar la nota entera; como el cupo de cinco solo tiene sentido si después se puede volver a cargar, las fotos de una nota se agregan y se quitan una por una, también después de crearla, y quitar una del medio conserva el resto en su orden de alta (RF-23, RF-26, RF-27, RF-29).
- **Agregar una foto está siempre disponible mientras haya lugar.** La acción depende del cupo de cinco, no de que haya una tira de fotos: una nota creada solo con título, o a la que se le quitó la última foto, se ve sin tira y sin placeholder, pero con la acción de agregar; si dependiera de la tira, esa nota nunca podría recibir su primera foto (RF-23, RF-26, RF-33).
- **No se reemplaza una foto de una nota.** Para cambiarla se quita y se agrega otra, que ocupa el mismo lugar del cupo; una acción de reemplazo sumaría un control para el mismo resultado (RF-33).
- **Editar el título o el texto queda fuera; las fotos no.** Corregir un texto obligaría a una pantalla de edición completa, que la spec no necesita; agregar o quitar fotos, en cambio, es una acción puntual que ya existe en la tira de fotos y es lo que hace útil el cupo de cinco (RF-33, fuera de alcance).
- **Toda eliminación pide confirmación.** Borrar un insumo, limpiar los comprados, quitar una foto y borrar una nota son definitivos y sin papelera, en línea con la regla de la spec 001 de que toda baja se avisa (allí, RF-4, RF-14 y RF-35), así que el aviso dice qué se pierde: cuántos insumos en la limpieza y cuántas fotos al borrar una nota (RF-12, RF-13, RF-24, RF-26).
- **Orden simple y estable: insumos con pendientes primero y por orden de alta; notas con la última creada primero.** En insumos lo que importa es lo que falta comprar, y dentro de cada grupo el orden de alta hace que la lista no se reacomode al tildar; en notas lo último que se anotó es lo que se busca, como en una libreta, y «reciente» es la fecha de alta: agregar o quitar fotos no mueve la nota, porque lo anotado no cambió (RF-43, RF-44).
- **Lista de notas con el título y la miniatura de la primera foto, y nota abierta sin placeholder.** La fila de lista es chica y sirve para reconocer la nota; la miniatura es la misma foto comprimida mostrada chica, como en la 001, sin generar otra copia. El placeholder de la 001 existe porque en una ficha la foto es lo principal, mientras que una nota es texto y un hueco de imagen vacío sería ruido; en cambio la acción de agregar sí se ve siempre que haya lugar (RF-17, RF-23, RF-27; RNF-4).
- **Estados vacíos con texto en español y la acción de agregar.** Una pantalla vacía no explica nada; el texto dice qué falta y el botón evita buscar cómo empezar. Los textos son «Todavía no hay insumos» y «Todavía no hay notas», con el mismo patrón de `docs/design.md`; el grupo de comprados no se muestra vacío, así que no hay un cuarto texto (RF-14, RF-15, RF-25).
- **La barra inferior pasa a cuatro secciones: Inicio, Marcas, Insumos y Notas.** Es lo que anticipa `docs/design.md`; Insumos y Notas son secciones del taller, no datos de una marca, así que viven al mismo nivel que Marcas y se llega en un toque. La barra es de las pantallas principales: el visor, las hojas de alta y los diálogos ocupan la pantalla y no la muestran (RF-38).
- **Sin autor ni historial.** Son dos personas con el mismo nivel de acceso y sin inicio de sesión, y la spec 001 ya fijó que no se registra autoría; anotar quién tildó un insumo sumaría pasos sin aportar (RF-42).
- **No se archiva ni se busca lo que no es una prenda.** Un insumo se compra o se borra y una nota se lee o se borra; archivar y buscar agregarían dos formas más de ocultar y de encontrar, para listas que se recorren de un vistazo. La búsqueda de Inicio sigue siendo solo de prendas y conjuntos (RF-39, fuera de alcance).

No quedan dudas abiertas: lo que la spec no fija expresamente quedó resuelto en «Decisiones tomadas», siempre con la opción más simple.
