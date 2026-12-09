# Spec 003 · Búsqueda y filtros

> Estado: APROBADA. Describe el qué y el porqué; no nombra tecnología (eso va en `plan.md`).

## Contexto y objetivo

Con las fichas de la spec 001 y el stock de la spec 002, la app ya guarda todo lo del taller. Pero para encontrar una prenda hay que recorrer marca por marca y carpeta por carpeta: saber si hay un modelo en un talle, o qué hay en «Poco stock», obliga a abrir cada ficha. Esta spec agrega en **Inicio** un **buscador por texto** y **filtros** —marca, tipo de marca, carpeta, variante, talle y estado de stock— que miran **todas las marcas y carpetas a la vez**. La lista sigue mostrando cada prenda con su miniatura, su nombre, su ruta y sus etiquetas, y los conjuntos aparecen como un resultado más.

La búsqueda tiene que ser tolerante a cómo se escribe en el celular: sin importar mayúsculas ni tildes, sin exigir el orden de las palabras y sin exigir la palabra completa. Los filtros se combinan entre sí, se pueden elegir varios valores de un mismo filtro —también del estado— y se limpian de una vez. Nada de esto modifica datos: es una consulta sobre lo que ya está cargado.

## Usuarios / actores

- **Usuaria del taller:** quien busca una prenda o revisa qué stock hay, desde un celular Android, dentro del taller.
- Son las dos personas del taller, con el mismo nivel de acceso.
- Esta spec asume un solo dispositivo a la vez: no contempla que dos personas busquen mientras otra edita la misma ficha. El uso compartido entre dos celulares se trata en la spec 005.

## Historias de usuario

- Como usuaria, quiero escribir una o dos palabras y encontrar la prenda sin recorrer todas las carpetas, para no perder tiempo.
- Como usuaria, quiero que la búsqueda entienda lo que escribo aunque me olvide una tilde o use mayúsculas, para no pelear con el teclado del celular.
- Como usuaria, quiero filtrar por marca, tipo de marca, carpeta, variante o talle, para ver solo lo que me sirve en ese momento.
- Como usuaria, quiero filtrar por estado de stock y poder elegir más de un estado a la vez, para saber de un vistazo qué está agotado o por agotarse.
- Como usuaria, quiero poder combinar un filtro de marca con uno de talle, para responder preguntas concretas sin abrir fichas.
- Como usuaria, quiero ver los conjuntos en los resultados y encontrarlos por su nombre o su descripción, para ubicar una combinación igual que una prenda.
- Como usuaria, quiero ver en cada resultado su estado de stock y si es un conjunto, para reconocerlo sin abrir la ficha.
- Como usuaria, quiero limpiar todo de una vez, para volver a la lista completa sin borrar filtro por filtro.
- Como usuaria, quiero que me diga cuando no hay resultados, para saber que la búsqueda funcionó y no quedó cargando.

## Requisitos funcionales (EARS)

Cada requisito indica su tipo: **ubicuo** (vale siempre), **evento** (se dispara cuando pasa algo), **estado** (vale mientras dura una condición), **error** (situación no deseada) u **opcional** (función que puede no estar).

### Buscador por texto

- RF-1 (ubicuo): EL SISTEMA ofrecerá en Inicio un buscador de texto visible al abrir Inicio, junto a la lista de prendas y sin necesidad de desplazarse para encontrarlo; no hace falta que quede fijo al desplazar los resultados.
- RF-2 (ubicuo): EL SISTEMA buscará el texto en el nombre y la descripción de cada prenda o conjunto y, en las prendas de tipo prenda, también en la tela; no buscará en el nombre de la marca, de la carpeta ni de las variantes, porque esos datos se eligen con los filtros. Comparará sobre una forma normalizada del texto: todo en minúsculas y sin signos diacríticos, con la tilde, la diéresis y la ñ reemplazadas por su letra (á por a, ü por u, ñ por n), así que «bebe» encuentra «Bebé», «VESTIDO» encuentra «Vestido», «nino» encuentra «Niño» y «aguero» encuentra «Agüero». Cada palabra buscada coincide de forma parcial, como fragmento del texto normalizado de al menos uno de esos campos y sin exigir la palabra completa: «vestido» encuentra «Vestidos» y «bebe» encuentra «Bebés». La regla es de subcadena, no de singular y plural equivalentes: el singular encuentra el plural cuando está contenido en él, pero «vestidos» no encuentra «Vestido».
- RF-3 (ubicuo): EL SISTEMA exigirá que aparezcan todas las palabras escritas, en cualquier orden y sin exigir la frase exacta ni la palabra completa: «rojo vestido» y «vestido rojo» dan el mismo resultado, y cada palabra puede estar en un campo distinto (por ejemplo, una en el nombre y otra en la descripción). Cada palabra se compara con la misma regla parcial y normalizada de RF-2 y tiene que aparecer en al menos uno de esos campos, sin armarse entre dos campos.
- RF-4 (evento): CUANDO el usuario escriba, borre o corrija el texto del buscador, EL SISTEMA actualizará la lista y mostrará solo las prendas y conjuntos que coincidan, sin recargar la pantalla ni perder lo escrito.
- RF-5 (ubicuo): EL SISTEMA recortará los espacios al inicio y al final del texto buscado y tratará una búsqueda con solo espacios como una búsqueda vacía.

### Filtros

- RF-6 (ubicuo): EL SISTEMA ofrecerá en Inicio filtros por marca, por tipo de marca (propia o de terceros), por carpeta, por variante, por talle y por estado de stock (sin stock, poco stock, con stock), y permitirá elegir uno o varios valores de cada filtro, también del estado. Las opciones del filtro de variante se tomarán de las prendas no archivadas de todas las marcas y carpetas, se ofrecerán una sola vez por su forma normalizada —si «Bebé» y «Bebe» coexisten, habrá una sola opción que trae ambas— y nunca incluirán «Sin variante», que no es una variante.
- RF-7 (ubicuo): EL SISTEMA sumará los valores elegidos dentro de un mismo filtro (basta que coincida uno) y exigirá a la vez los valores de filtros distintos: dos marcas dan las prendas de cualquiera de las dos, «Sin stock» y «Poco stock» dan las de cualquiera de esos dos estados, y una marca más un talle dan solo las de esa marca que tengan ese talle.
- RF-8 (ubicuo): EL SISTEMA considerará que una prenda coincide con el filtro de marca cuando esté en una carpeta de alguna de las marcas elegidas; un conjunto se ubica en la marca de la carpeta donde vive.
- RF-9 (ubicuo): EL SISTEMA considerará que una prenda coincide con el filtro de tipo de marca según el tipo de la marca en la que está: propia o de terceros.
- RF-10 (ubicuo): EL SISTEMA considerará que una prenda coincide con el filtro de carpeta cuando esté en esa carpeta o en cualquiera de sus subcarpetas, a cualquier profundidad; si se eligen varias carpetas, sumará sus contenidos sin repetir una prenda que caiga en más de una.
- RF-11 (ubicuo): EL SISTEMA considerará que una prenda coincide con el filtro de variante cuando el nombre de alguna de sus variantes tenga la misma forma normalizada que el valor elegido —minúsculas y sin tildes, ñ ni diéresis, como en RF-2—, con coincidencia exacta y no parcial: elegir «Rojo» no coincide con «Rojito». Una prenda con dos variantes que normalizan igual, como «Bebé» y «Bebe», coincide por la única opción que las representa; una prenda sin variantes no coincide con este filtro y «Sin variante» no se ofrece como valor.
- RF-12 (ubicuo): EL SISTEMA considerará que una prenda coincide con el filtro de talle cuando ese talle esté entre los talles de su ficha, tenga o no stock cargado y sea de marca propia o de terceros; los conjuntos no tienen talles y no coinciden con este filtro.
- RF-13 (ubicuo): EL SISTEMA usará para el filtro de estado el estado calculado de la spec 002, con el mismo umbral: total 0 es «Sin stock», de 1 a 6 es «Poco stock» y 7 o más es «Con stock»; en un conjunto el estado sale de su total calculado, que es el mínimo de sus piezas propias, contando también las piezas archivadas.
- RF-14 (evento): CUANDO el usuario toque «Aplicar» en la hoja de filtros, EL SISTEMA actualizará la lista, el contador y los chips con los valores elegidos y cerrará la hoja, sin recargar la pantalla. Elegir o quitar valores dentro de la hoja no cambiará la lista hasta ese momento: la hoja trabaja sobre un borrador y solo «Aplicar» lo confirma.

### Combinación y limpieza

- RF-15 (estado): MIENTRAS el texto no esté vacío después de recortar los espacios o haya al menos un filtro elegido, EL SISTEMA mostrará una acción para limpiar todo junto.
- RF-16 (evento): CUANDO el usuario use la acción de limpiar todo, EL SISTEMA quitará el texto y todos los filtros y volverá a mostrar la lista completa de Inicio.
- RF-17 (error): SI ninguna prenda ni conjunto coincide con el texto y los filtros elegidos, ENTONCES EL SISTEMA mostrará la lista vacía, el contador en 0 y el mensaje «Ningún resultado», distinto del estado vacío de Inicio, sin descartar por su cuenta el texto ni ningún filtro y ofreciendo la acción de limpiar todo.
- RF-18 (estado): MIENTRAS no haya texto después de recortar ni filtros elegidos, EL SISTEMA mostrará en Inicio la lista normal con todas las prendas y conjuntos no archivados, en el orden de RF-19; si además no hay marcas ni prendas cargadas, mostrará el estado vacío de Inicio —«Todavía no hay marcas» con «Crear la primera marca» si no hay marcas, o «Todavía no hay prendas» con «Ir a Marcas» si hay marcas pero ninguna prenda—, que no es un resultado de búsqueda.
- RF-19 (ubicuo): EL SISTEMA mantendrá los resultados en el orden alfabético por nombre que ya usa la lista de Inicio y, a igual nombre, los desempatará por la ruta completa (marca > carpeta > subcarpeta), para que la lista no cambie de orden entre búsquedas.
- RF-20 (evento): CUANDO cambie el texto o algún filtro, EL SISTEMA actualizará el contador de resultados para que muestre la cantidad de prendas y conjuntos que coinciden, en singular o en plural según corresponda.

### Resultados

- RF-21 (ubicuo): EL SISTEMA mostrará cada prenda o conjunto como un único resultado, aunque cumpla por más de un valor elegido, tenga dos variantes que normalizan igual o caiga en dos carpetas solapadas, y cada resultado tendrá la miniatura de su primera foto —o un placeholder si no tiene fotos—, el nombre, la ruta completa separada por «>» (marca > carpeta > subcarpeta), la etiqueta de estado cuando corresponda y, si es un conjunto, «Conjunto»; no mostrará etiquetas de tipo de marca.
- RF-22 (ubicuo): EL SISTEMA usará en los resultados solo las etiquetas que ya existen y con el mismo significado: «Sin stock», «Poco stock», «Con stock», «Ficha técnica» y «Conjunto»; no agregará «Propia» ni «Terceros», porque «Ficha técnica» ya distingue a las prendas de terceros.
- RF-23 (evento): CUANDO el usuario toque un resultado, EL SISTEMA abrirá la ficha de esa prenda o de ese conjunto, como desde cualquier lista.

### Alcance de la búsqueda

- RF-24 (ubicuo): EL SISTEMA buscará y filtrará en todas las marcas y carpetas a la vez; la búsqueda y los filtros viven en Inicio y no cambian lo que muestran las pantallas de marca, carpeta ni Archivadas. La vista de Archivadas no tendrá buscador propio.
- RF-25 (ubicuo): EL SISTEMA mostrará los conjuntos como un resultado más, con su etiqueta «Conjunto», y los buscará por su nombre y su descripción, porque no tienen tela; los excluirá cuando haya un filtro de variante o de talle activo, porque no tienen esos datos, y les aplicará los filtros de marca, tipo de marca, carpeta y estado.
- RF-26 (ubicuo): EL SISTEMA no mostrará un conjunto cuando haya un filtro de estado de stock activo y el conjunto no tenga estado calculado (sin piezas propias, vacío o en una marca de terceros); sin filtro de stock, ese conjunto se muestra igual con su etiqueta «Conjunto» y sin etiqueta de estado.
- RF-27 (ubicuo): EL SISTEMA no mostrará prendas de tipo prenda de marcas de terceros cuando haya un filtro de estado de stock activo, porque no llevan stock; sin ese filtro las mostrará con la etiqueta «Ficha técnica». Un conjunto en una marca de terceros se rige por RF-26.
- RF-28 (ubicuo): EL SISTEMA nunca mostrará prendas archivadas (incluidos los conjuntos archivados) en los resultados, aunque coincidan con el texto o con los filtros.

## Requisitos no funcionales

- RNF-1: EL SISTEMA se podrá usar con comodidad en la pantalla de un celular Android de 390 píxeles de ancho, sin desplazamiento de costado en la página, y el buscador, los filtros y cada resultado tendrán al menos 44 píxeles de área táctil.
- RNF-2: Todos los textos de la interfaz estarán en español, incluidos el mensaje «Ningún resultado» y las etiquetas de los filtros.
- RNF-3: EL SISTEMA mostrará en 3 segundos o menos la lista de resultados, su contador y las miniaturas visibles, con 500 prendas no archivadas con fotos repartidas entre todas las marcas y carpetas, en el peor caso: buscador vacío y sin filtros, es decir, todos los resultados a la vez. Se mide en el Android real del taller, con la conexión Wi-Fi del local y con los datos ya cargados, desde que se abre Inicio hasta que se ven la lista, el contador y las miniaturas visibles.
- RNF-4: EL SISTEMA no perderá ni modificará ningún dato al buscar o filtrar: la búsqueda y los filtros solo consultan lo que ya está cargado.
- RNF-5: EL SISTEMA mostrará en los resultados las mismas etiquetas de estado, con el mismo texto y color, que ya se usan en la ficha y en las listas, y el estado nunca se indicará solo con color.

## Casos límite

- Búsqueda con mayúsculas, minúsculas, tildes, ñ y diéresis: «bebe» encuentra «Bebé», «NINO» encuentra «Niño» y «aguero» encuentra «Agüero».
- Búsqueda por fragmento y en singular o plural: «vestido» encuentra «Vestidos», «bebe» encuentra «Bebés» y «Vest» encuentra «Vestido»; «vestidos» no encuentra «Vestido», porque la regla es de subcadena.
- Varias palabras en distinto orden: «rojo vestido» y «vestido rojo» dan el mismo resultado.
- Palabra que está en la descripción y otra en la tela, sin estar en el nombre: la prenda aparece igual.
- Conjunto buscado por una palabra de su descripción, sin estar en el nombre: aparece igual, porque los conjuntos no tienen tela.
- El texto no busca nombres de marca, de carpeta ni de variante: escribir «Taller» no trae todas las prendas de esa marca; para eso se usa el filtro.
- Búsqueda vacía y búsqueda con solo espacios: se comportan como si no hubiera texto.
- Texto con espacios al inicio o al final: se recorta y se busca igual.
- Ningún resultado: lista vacía, contador en 0 y el mensaje «Ningún resultado» con la acción de limpiar todo.
- Inicio sin nada cargado: se ve «Todavía no hay marcas» con «Crear la primera marca», o «Todavía no hay prendas» con «Ir a Marcas» si ya hay marcas, distinto del mensaje de ningún resultado.
- Marca sin carpetas: no aporta resultados, pero su nombre sigue disponible en el filtro de marca.
- Carpeta con subcarpetas de varios niveles: el filtro de esa carpeta trae también lo de sus subcarpetas.
- Dos carpetas solapadas (una dentro de otra) elegidas a la vez: cada prenda aparece una sola vez.
- Prenda con dos variantes que normalizan igual, como «Bebé» y «Bebe», y filtro de variante: aparece una sola vez.
- Prenda archivada que coincide con el texto o con los filtros: no aparece.
- Prenda de tipo prenda de marca de terceros sin filtro de stock: aparece con «Ficha técnica»; con filtro de stock: no aparece.
- Prenda de marca de terceros con el talle 90 en la ficha y sin stock: coincide con el filtro de talle 90 y no coincide con ningún filtro de stock.
- Conjunto con estado calculado y filtro de stock: aparece si su estado coincide.
- Conjunto con una pieza archivada con stock: la pieza cuenta en su estado calculado, pero no aparece como resultado aunque coincida con el texto o con los filtros.
- Conjunto sin estado (sin piezas propias, vacío o en marca de terceros) con filtro de stock: no aparece; sin filtro de stock: aparece con «Conjunto» y sin etiqueta de estado.
- Conjunto con filtro de variante o de talle: no aparece; con filtros de marca, tipo, carpeta o estado: sí, cuando corresponda.
- Filtro de variante sobre una prenda sin variantes: no coincide; «Sin variante» no se ofrece como valor del filtro.
- Filtro de variante con coincidencia exacta: elegir «Rojo» trae la variante «rojo» y no una variante «Rojito».
- Filtro de talle sobre una prenda que tiene ese talle en la ficha pero sin stock: coincide.
- Filtro de marca de una marca y filtro de carpeta de otra marca: no hay resultados y se ve el mensaje, sin descartar ningún filtro.
- Casillas de la hoja de filtros: marcar y desmarcar varios valores no cambia la lista, el contador ni los chips; al tocar «Aplicar» se actualizan los tres a la vez y la hoja se cierra sin recargar la página. Cerrar la hoja sin aplicar —con «Quitar todo» o con Cancelar— descarta el borrador y deja la lista como estaba.
- Combinación de todos los filtros y texto a la vez: se exigen todos y se ven solo las prendas y conjuntos que cumplen todo.
- Limpiar todo: se borran el texto y todos los filtros y vuelve la lista completa.
- Prenda sin fotos en un resultado: se ve el placeholder.
- Conjunto sin fotos en un resultado: se ve el placeholder y su ruta.
- Muchos resultados en la lista: la página no se desplaza de costado y los controles siguen midiendo al menos 44 píxeles.

## Relación con las specs 001 y 002

- **Cumple el fuera de alcance de la spec 001 (búsqueda y filtros):** esta spec define el buscador y los filtros que la 001 dejó pendientes, sobre las mismas listas y etiquetas que ya existen, sin agregar campos a la ficha ni cambiar el modelo de marcas, carpetas, prendas, variantes, talles, fotos o conjuntos.
- **Cumple el fuera de alcance de la spec 002 (chips de filtro por stock):** los estados «Sin stock», «Poco stock» y «Con stock» se ofrecen como valores del filtro de estado y se leen con el mismo umbral y la misma cuenta de la 002 (total de la prenda; mínimo de las piezas propias en un conjunto, contando las archivadas). Calcular el estado para filtrar no agrega una forma nueva de contarlo.
- **Respeta RF-7 (ruta y lista de la carpeta):** la ruta de cada resultado se sigue mostrando separada por «>», y la pantalla de una carpeta no cambia.
- **Respeta RF-25 (etiquetas en las listas):** los resultados usan las mismas etiquetas de estado que Inicio y la carpeta, más «Conjunto» en los conjuntos; esta spec no crea etiquetas nuevas ni agrega etiquetas de tipo de marca.
- **Respeta RF-36 (estados vacíos):** el caso sin resultados se cubre con el mensaje «Ningún resultado», distinto del estado vacío de Inicio —«Todavía no hay marcas» con «Crear la primera marca» o «Todavía no hay prendas» con «Ir a Marcas»—, y una prenda sin fotos se ve con placeholder en el resultado.
- **Respeta RF-5 de la spec 002 (pieza archivada):** una pieza archivada sigue contando en el estado calculado de su conjunto y se ve marcada en su ficha, pero no aparece como resultado de la búsqueda (RF-13, RF-28).
- **Resuelve la remisión de RF-50 (archivo):** la 001 dejó para la 003 la búsqueda y los filtros sobre las archivadas. Esta spec ratifica que las prendas archivadas nunca aparezcan en los resultados de Inicio y que la vista de Archivadas siga como está, sin buscador propio; buscar o filtrar dentro de esa vista queda fuera de alcance, porque la lista de archivadas ya es corta y agregarle un buscador suma una pantalla y pasos al uso diario.
- **Respeta RF-1, RF-3 y RF-22 de la spec 002:** el tipo de marca se sigue fijando al crear, el estado solo se muestra con texto y las prendas de terceros siguen sin stock ni cantidades.
- No cambia el modelo de datos, el significado de las etiquetas ni las reglas de stock: solo consulta lo que ya está guardado.

## Fuera de alcance

- Elegir el criterio de orden (por nombre, por stock, por marca o por fecha): los resultados mantienen el orden alfabético que ya tiene Inicio.
- Búsquedas guardadas, búsquedas recientes, historial de búsquedas y sugerencias mientras se escribe.
- Búsqueda aproximada o difusa más allá de la coincidencia parcial normalizada: no corrige letras faltantes ni errores de tipeo; la coincidencia es por fragmento, no por parecido.
- Buscar por el nombre de una marca, de una carpeta o de una variante desde el buscador: esos datos se eligen con los filtros.
- Operadores de búsqueda (comillas para frase exacta, signo menos para excluir, comodines, «o» lógico escrito en el texto).
- Resaltar en el resultado la parte del texto que coincidió.
- Buscar por foto, por voz o por código.
- Búsqueda y filtros dentro de la vista de Archivadas, de una marca o de una carpeta: viven solo en Inicio.
- Filtros por tela, por rango de talles, por cantidad, por fecha o por autor.
- Compartir o exportar los resultados.
- Insumos y notas con fotos (spec 004).
- Instalación como app, uso compartido entre dos celulares y edición simultánea de la misma ficha por dos personas (spec 005).

## Criterios de finalización

- [x] En Inicio se ve el buscador al abrir la pantalla y, al escribir, la lista se reduce a las prendas y conjuntos que coinciden, sin recargar la pantalla.
- [x] «bebe» encuentra «Bebé», «NINO» encuentra «Niño» y «VESTIDO» encuentra «Vestido»: no importan mayúsculas, tildes ni ñ.
- [x] Cada palabra coincide de forma parcial: «vestido» encuentra «Vestidos» y «bebe» encuentra «Bebés»; «vestidos» no encuentra «Vestido».
- [x] «rojo vestido» y «vestido rojo» dan el mismo resultado, y una palabra puede estar en el nombre y otra en la descripción o en la tela; un conjunto se encuentra por su descripción.
- [x] El texto no busca nombres de marca, carpeta ni variante: esos datos se eligen con los filtros.
- [x] Una búsqueda vacía o con solo espacios se comporta como si no hubiera texto, y se recortan los espacios de los extremos.
- [x] Los filtros de marca, tipo de marca, carpeta, variante, talle y estado están disponibles en Inicio.
- [x] Elegir dos marcas suma sus prendas; elegir dos filtros distintos exige que se cumplan los dos; elegir «Sin stock» y «Poco stock» trae los de cualquiera de los dos estados.
- [x] El filtro de marca trae las prendas de las carpetas de esa marca, y un conjunto aparece por la marca de la carpeta donde vive.
- [x] El filtro por tipo de marca separa las prendas propias de las de terceros según el tipo de su marca.
- [x] El filtro de carpeta trae también lo de todas sus subcarpetas, y dos carpetas solapadas no repiten prendas.
- [x] El filtro de variante usa coincidencia exacta del nombre normalizado, ofrece una sola opción por forma normalizada —«Bebé» y «Bebe» traen ambas—, no ofrece «Sin variante» y una prenda sin variantes no aparece.
- [x] El filtro de talle usa los talles de la ficha y no el stock: una prenda con el talle y 0 unidades aparece con «Sin stock», y una prenda de terceros con ese talle coincide con el talle pero no con un filtro de stock.
- [x] El filtro de estado usa los cortes 0 = «Sin stock», 1 a 6 = «Poco stock» y 7 o más = «Con stock», coincide con el estado que muestra la ficha y la lista, y en los conjuntos usa el total calculado de la spec 002, contando las piezas archivadas.
- [x] Los conjuntos aparecen como un resultado más con «Conjunto»; con filtro de variante o de talle no aparecen, y con el resto de los filtros sí cuando corresponden.
- [x] Un conjunto sin estado no aparece con filtro de stock y sí aparece sin ese filtro, con «Conjunto» y sin etiqueta de estado.
- [x] Una prenda de tipo prenda de terceros no aparece con filtro de stock y sí aparece sin ese filtro, con «Ficha técnica»; un conjunto en una marca de terceros aparece con «Conjunto» y sin etiqueta de estado.
- [x] Ninguna prenda archivada aparece en los resultados, aunque coincida, y la vista de Archivadas no tiene buscador.
- [x] La búsqueda y los filtros miran todas las marcas y carpetas a la vez y no cambian las pantallas de marca, carpeta ni Archivadas.
- [x] Texto y filtros se combinan y cambiar uno no borra los demás; limpiar todo vuelve a la lista completa.
- [x] Sin coincidencias se ve «Ningún resultado», el contador en 0 y la opción de limpiar todo; una base sin datos se distingue con «Todavía no hay marcas» y «Crear la primera marca», o «Todavía no hay prendas» e «Ir a Marcas» si ya hay marcas.
- [x] Cada prenda o conjunto aparece una sola vez, aunque cumpla por varios valores, tenga dos variantes que normalizan igual o caiga en dos carpetas solapadas.
- [x] Cada resultado muestra miniatura o placeholder, nombre, ruta con «>», la etiqueta de estado cuando corresponde y, si es un conjunto, «Conjunto»; no muestra «Propia» ni «Terceros».
- [x] En los resultados solo se ven «Sin stock», «Poco stock», «Con stock», «Ficha técnica» y «Conjunto»; no hay etiquetas de tipo de marca (RF-22).
- [x] Las etiquetas de estado de los resultados son las mismas que las de la ficha y la lista, con el mismo texto y color, y nunca se indican solo con color (RNF-5).
- [x] Tocar un resultado abre su ficha.
- [x] La lista mantiene el orden alfabético por nombre de Inicio, con desempate estable por ruta, y el contador refleja la cantidad de resultados, en singular o en plural.
- [x] En la vista de 390 píxeles no hay desplazamiento de costado y los controles miden al menos 44 píxeles.
- [x] Todos los textos de la interfaz están en español.
- [ ] Con 500 prendas no archivadas con fotos repartidas entre todas las marcas y carpetas, Inicio con buscador vacío y sin filtros muestra la lista, el contador y las miniaturas visibles en 3 segundos o menos en el Android real del taller con Wi-Fi.
- [x] Buscar y filtrar no cambia ni borra ningún dato.
- [x] La tabla de trazabilidad está completa: cada RF y RNF tiene su test o su prueba manual.
- [x] No quedan dudas abiertas.

La tabla de trazabilidad es la cobertura completa de cada RF y RNF; esta lista de criterios es el resumen de aceptación. El registro de ejecución de cada criterio —tests de `pytest` y revisión manual a 390 px— está en `tasks.md`; el único criterio abierto es RNF-3, que se mide en el Android real del taller.

### Trazabilidad RF → test o prueba manual

| RF | Verificación |
| --- | --- |
| RF-1 | Manual: al abrir Inicio a 390 px se ve el buscador junto a la lista, sin desplazarse para encontrarlo; no hace falta que quede fijo al desplazar 500 resultados. |
| RF-2 | Test: «bebe» encuentra «Bebé», «VESTIDO» encuentra «Vestido», «nino» encuentra «Niño» y «aguero» encuentra «Agüero»; «vestido» encuentra «Vestidos» y «bebe» encuentra «Bebés»; «vestidos» no encuentra «Vestido»; un conjunto se encuentra por su descripción; escribir el nombre de una marca, carpeta o variante no trae resultados. |
| RF-3 | Test: «rojo vestido» y «vestido rojo» dan el mismo resultado; una palabra en el nombre y otra en la descripción o en la tela también coincide; «vestido rojo» no exige la frase literal; cada palabra se compara como fragmento. |
| RF-4 | Test: escribir y borrar texto actualiza la lista y el texto escrito no se pierde. Manual: revisar a 390 px que no recarga la pantalla. |
| RF-5 | Test: «   » se comporta como búsqueda vacía; «  vestido  » coincide igual que «vestido». |
| RF-6 | Manual: Inicio ofrece los seis filtros con sus valores en español y permite elegir varios de cada uno, también del estado. Test: el filtro de variante ofrece una sola opción para «Bebé» y «Bebe» y no ofrece «Sin variante». |
| RF-7 | Test: dos marcas devuelven la unión; «Sin stock» y «Poco stock» devuelven los de cualquiera de los dos estados; marca más talle devuelve solo las de esa marca con ese talle. |
| RF-8 | Test: filtrar por una marca trae solo sus prendas, y un conjunto de esa marca también aparece por la marca de la carpeta donde vive. |
| RF-9 | Test: filtrar por propia y por terceros separa las prendas según el tipo de su marca. |
| RF-10 | Test: una carpeta con subcarpetas de tres niveles devuelve todo su contenido; dos carpetas solapadas devuelven cada prenda una sola vez. |
| RF-11 | Test: el filtro «Rojo» encuentra una prenda con la variante «rojo» y no una con «Rojito»; «Bebé» y «Bebe» coinciden por la única opción; «Sin variante» no se ofrece; una prenda sin variantes y un conjunto no coinciden. |
| RF-12 | Test: el talle 90 coincide con una prenda que lo tiene en la ficha aunque no tenga stock, también en una de terceros; un conjunto no coincide. |
| RF-13 | Test: totales 0, 1, 6 y 7 caen en «Sin stock», «Poco stock», «Poco stock» y «Con stock»; un conjunto con piezas propias de 8 y 3 coincide con «Poco stock»; una pieza archivada cuenta en ese total. |
| RF-14 | Manual: en la hoja de filtros, marcar y desmarcar varias casillas y comprobar que la lista, el contador y los chips no cambian hasta tocar «Aplicar»; al aplicar, se actualizan los tres a la vez, la hoja se cierra y la página no se recarga, y ni el texto ni los demás filtros se pierden. |
| RF-15 | Test: sin texto ni filtros la acción de limpiar no aparece; con un texto de solo espacios tampoco; con cualquier filtro o texto no vacío aparece. |
| RF-16 | Test: con texto y tres filtros, limpiar todo deja la lista completa y el contador con todas las prendas. |
| RF-17 | Test: una palabra inexistente deja la lista vacía, el contador en 0, «Ningún resultado» y la acción de limpiar todo; el texto sigue escrito. |
| RF-18 | Test: con tres prendas no archivadas llamadas «Blusa», «Pollera» y «Vestido», y una archivada llamada «Camisa», repartidas en dos marcas, Inicio sin texto ni filtros muestra «Blusa», «Pollera» y «Vestido» en ese orden; sin marcas muestra «Todavía no hay marcas» y «Crear la primera marca», y con marcas pero sin prendas, «Todavía no hay prendas» e «Ir a Marcas». |
| RF-19 | Test: con varios resultados, el orden es alfabético por nombre como en Inicio; a igual nombre, por ruta, y dos búsquedas seguidas dan el mismo orden. |
| RF-20 | Test: el contador muestra la cantidad de resultados y usa singular con una sola prenda. |
| RF-21 | Test: un resultado con foto muestra su miniatura; uno sin fotos muestra el placeholder; ambos muestran nombre, ruta con «>», etiqueta de estado cuando corresponde y, si es conjunto, «Conjunto», sin «Propia» ni «Terceros»; una prenda con «Bebé» y «Bebe» que coincide por variante aparece una sola vez. Manual: revisar a 390 px. |
| RF-22 | Manual: en los resultados solo se ven «Sin stock», «Poco stock», «Con stock», «Ficha técnica» y «Conjunto», con el mismo texto y color que en la ficha y en las listas. |
| RF-23 | Test: tocar un resultado de prenda y uno de conjunto abre la ficha correspondiente. |
| RF-24 | Test: una búsqueda devuelve prendas de dos marcas y de carpetas de distinto nivel; la pantalla de una carpeta, la de una marca y la de Archivadas no cambian, y Archivadas no tiene buscador. |
| RF-25 | Test: un conjunto se encuentra por una palabra de su descripción y aparece con «Conjunto»; con filtro de variante o de talle no aparece; con filtro de marca, tipo, carpeta o estado aparece cuando corresponde. |
| RF-26 | Test: un conjunto sin piezas propias, uno vacío y uno de marca de terceros no aparecen con filtro de stock y sí aparecen sin ese filtro, sin etiqueta de estado. |
| RF-27 | Test: una prenda de tipo prenda de terceros no aparece con filtro de stock y aparece sin ese filtro con «Ficha técnica»; un conjunto de esa marca se rige por RF-26. |
| RF-28 | Test: una prenda archivada cuyo nombre coincide con el texto no aparece; tampoco con filtros que cumple, ni siquiera si es pieza de un conjunto que sí cuenta para el estado de ese conjunto. |
| RNF-1 | Manual: a 390 px, la página no se desplaza de costado y el buscador, los filtros y cada resultado miden al menos 44 px. |
| RNF-2 | Manual: recorrer Inicio con búsqueda y filtros y comprobar que todos los textos están en español. |
| RNF-3 | Manual: con 500 prendas no archivadas con fotos repartidas entre todas las marcas y carpetas, abrir Inicio con buscador vacío y sin filtros en el Android real del taller con Wi-Fi y medir hasta que se ven la lista, el contador y las miniaturas visibles: 3 segundos o menos. |
| RNF-4 | Manual: buscar y filtrar, y después comprobar que fichas, fotos, variantes, talles, conjuntos y stock siguen igual. |
| RNF-5 | Manual: comparar la etiqueta de estado de un resultado con la de la ficha y la lista; mismo texto y color, y siempre con texto además del color. |

## Decisiones tomadas

- **Buscar en nombre, descripción y tela:** son los tres campos donde está lo que se recuerda de una prenda (el modelo, un detalle y la tela); sumar más campos haría aparecer resultados por datos que no se buscan. Un conjunto no tiene tela, así que se busca por su nombre y su descripción; el nombre de la marca, de la carpeta y de la variante no se busca porque se elige con los filtros (RF-2, RF-25).
- **Coincidencia parcial sobre el texto normalizado:** se compara en minúsculas y sin tildes, ñ ni diéresis, y cada palabra vale como fragmento, para que «vestido» encuentre «Vestidos» y «bebe» encuentre «Bebé» o «Bebés». Es la forma más simple de no pelear con el teclado del celular. La regla es de subcadena, no de singular y plural equivalentes: el singular encuentra el plural cuando está contenido, pero «vestidos» no encuentra «Vestido» (RF-2, RF-3).
- **La misma forma normalizada en el filtro de variante, pero exacta:** el filtro se elige de una lista de opciones, no se escribe, así que no tiene sentido que sea parcial; se exige la misma forma normalizada y no «Rojito» para «Rojo». Las opciones se deduplican por esa forma —«Bebé» y «Bebe» dan una sola— y «Sin variante» queda afuera porque no es una variante (RF-6, RF-11).
- **Todas las palabras, en cualquier orden, sin frase exacta ni palabra completa:** es la forma más simple de buscar y la que más encuentra; exigir la frase exacta obligaría a recordar el orden en que está escrita la ficha. Cada palabra puede estar en un campo distinto porque la usuaria recuerda partes sueltas de la prenda (RF-3).
- **Buscador y filtros solo en Inicio y globales:** Inicio ya reúne todas las prendas, así que es el lugar donde la búsqueda sirve; repetirla en cada marca o carpeta sumaría pantallas y no resolvería el problema de no saber dónde está la prenda (RF-1, RF-24).
- **Cualquiera de los valores dentro de un filtro y todos los filtros a la vez:** es la forma habitual de filtrar y permite preguntas concretas como «de esta marca, en este talle»; exigir todos los valores de un mismo filtro daría casi siempre cero resultados. El estado también admite varios valores a la vez y se suman, así que «Sin stock» y «Poco stock» se pueden mirar juntos (RF-6, RF-7).
- **Los filtros se confirman con «Aplicar»:** la hoja trabaja sobre un borrador, así marcar seis casillas no dispara seis pedidos ni hace saltar la lista en cada toque; al tocar «Aplicar» se actualizan juntos lista, contador y chips y la hoja se cierra. Cerrar la hoja sin aplicar —con «Quitar todo» o Cancelar— descarta el borrador y deja todo como estaba, sin sorpresas al volver a Inicio (RF-14).
- **El chip «Todas» se reemplaza por «Limpiar todo»:** la referencia visual de `docs/design.md` muestra «Todas» entre los chips de stock; con filtros de estado múltiples, «Todas» y «Limpiar todo» harían lo mismo y dos controles para la misma acción confunden. Queda avisado el cambio respecto de `docs/design.md` (RF-15, RF-16).
- **La carpeta incluye sus subcarpetas:** en el taller lo que importa es el contenido de una rama, no solo lo que está colgado del nivel exacto; si no, elegir una carpeta escondería la mayor parte de sus prendas. Elegir dos carpetas solapadas no duplica porque un resultado repetido confunde el contador (RF-10).
- **Variante por su nombre:** la variante es el color o la estampa y su nombre es lo que se ve en la ficha; buscar por un código interno no tendría sentido para la usuaria. Una prenda sin variantes no puede coincidir con un filtro de variante porque no tiene ese dato (RF-11).
- **Talle por la ficha y no por el stock:** el talle existe en la prenda aunque no haya unidades; así se puede buscar «qué hay en 90» y ver tanto lo agotado como lo disponible, también en una prenda de terceros. Los conjuntos no tienen talles y quedan fuera de ese filtro (RF-12).
- **Estado de stock con la cuenta de la spec 002:** se reutiliza el total y el umbral 0 / 1–6 / 7+ y, en conjuntos, el mínimo de las piezas propias, contando las archivadas; así el filtro nunca dice algo distinto de la etiqueta que se ve en la ficha (RF-13, RF-22).
- **Conjuntos como un resultado más:** se buscan por nombre y descripción —no tienen tela—, pero no tienen variantes ni talles, así que con esos filtros activos se excluyen en vez de mostrarse como si no coincidieran. Los demás filtros —marca, tipo, carpeta y estado— sí les aplican porque son datos que el conjunto tiene (RF-25).
- **Conjunto sin estado fuera del filtro de stock:** si el conjunto no tiene estado calculado, no hay forma de decir si está sin stock, con poco o con stock; mostrarlo en cualquiera de los tres valores sería inventar un dato. Sin filtro de stock se sigue viendo, con su etiqueta «Conjunto» (RF-26).
- **Prendas de terceros fuera del filtro de stock:** no llevan cantidades, así que no pueden cumplir «Sin stock», «Poco stock» ni «Con stock»; el filtro de stock es, en la práctica, «lo que se fabrica en el taller». Sin ese filtro aparecen con «Ficha técnica», como en el resto de la app (RF-27).
- **Archivadas siempre afuera:** archivar es sacar de circulación; una prenda archivada que aparece al buscar genera dudas sobre si está disponible. Se resuelve así la remisión de RF-50 de la spec 001: la búsqueda nunca muestra archivadas y la vista de Archivadas se queda como está, sin buscador propio (RF-28, RF-24).
- **Limpiar todo de una vez:** con varios filtros y texto, borrarlos uno por uno en el celular es tedioso; una sola acción vuelve a la lista completa, reemplaza al chip «Todas» y el mensaje de ningún resultado la ofrece (RF-15 a RF-17).
- **Orden alfabético fijo y estable:** ya es el orden de Inicio; a igual nombre se desempata por la ruta completa, para que dos búsquedas seguidas no cambien el orden. Elegir otro criterio es una función aparte y queda fuera de alcance (RF-19).
- **Cada resultado una sola vez:** una prenda o un conjunto que cumple por dos valores, que tiene dos variantes que normalizan igual o que cae en dos carpetas solapadas se muestra una vez; repetirlo infla el contador y confunde (RF-21).
- **Filtros que no pueden coincidir:** si se elige una marca y una carpeta de otra marca, no se descarta ninguno en silencio: la lista queda vacía, el contador en 0 y el mensaje lo explica, para que la usuaria vea qué eligió y pueda limpiar (RF-17).
- **Ningún resultado no es lo mismo que Inicio vacío:** «Ningún resultado» explica que la búsqueda funcionó y no encontró coincidencias, con la acción de limpiar todo; «Todavía no hay marcas» con «Crear la primera marca» o «Todavía no hay prendas» con «Ir a Marcas» explican que todavía no se cargó nada. Mezclarlos haría dudar de si la app está vacía o de si la búsqueda falló (RF-17, RF-18).
- **Resultados con placeholder y etiquetas ya existentes:** se reutiliza lo que la app ya muestra para no inventar una forma nueva de presentar una prenda; el placeholder evita que un resultado sin foto parezca roto. Cada resultado muestra solo la etiqueta de estado y, si es conjunto, «Conjunto»; no se agregan «Propia» ni «Terceros», porque «Ficha técnica» ya distingue a las de terceros y así se mantiene la fila de Inicio de `docs/design.md` (miniatura, nombre, ruta y estado) (RF-21, RF-22).
- **Solo consulta:** buscar y filtrar no escribe nada, así que no hay riesgo de pérdida de datos y toda la lógica se puede probar sin tocar lo guardado (RNF-4).
- **Rendimiento distinto de RNF-2 de la 001:** la 001 mide abrir una carpeta con 500 prendas y sus primeras 10 miniaturas; acá la búsqueda cruza todas las marcas y carpetas, así que se mide el peor caso, Inicio sin texto ni filtros con todos los resultados, incluidas la lista, el contador y las miniaturas visibles. Se usan 500 prendas no archivadas con fotos repartidas entre todas las marcas y carpetas, en el Android real con Wi-Fi, y 3 segundos o menos (RNF-3).
- **Sin funciones de búsqueda avanzada:** resaltar coincidencias, sugerencias, búsquedas guardadas, operadores y búsqueda aproximada suman interfaz y pasos; con texto parcial tolerante a tildes y filtros alcanza para el taller. Todo eso queda fuera de alcance para no agrandar la spec.
