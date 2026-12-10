# Guía de diseño — App del Taller
Referencia visual aprobada (mockup navegable). La interfaz debe seguirla. Si algo choca con una spec, manda la spec y se avisa.

## Pantallas (390 px de ancho, una sola página con barra inferior)
1. **Inicio:** buscador global y botón de filtros visibles al abrir, con la cantidad de activos y su hoja; con texto o filtros, debajo van los chips de resumen y «Limpiar todo». Sin texto ni filtros se ven las **marcas como tarjetas**, un acceso a **Archivadas** y **«Últimas agregadas»** con hasta 4 prendas y conjuntos **no archivados**, **siempre en miniatura** y con su etiqueta de estado o «Ficha técnica» (y «Conjunto» cuando corresponde); la lista completa de resultados aparece solo al buscar o filtrar. En los resultados se ven el contador y un botón de dos opciones, **«Lista»** y **«Miniaturas»**, con una sola preferencia por celular; **sin búsqueda ni filtros ese botón no aparece**. En lista: miniatura, nombre, ruta y estado; en miniaturas: tarjeta con la primera foto o placeholder, nombre y etiquetas, **sin ruta**. El antiguo chip «Todas» se reemplaza por «Limpiar todo»: harían lo mismo y dos controles para la misma acción confunden.
2. **Marcas:** lista con etiqueta Propia o Terceros y botón «+ Nueva marca». Aclaración: el nombre se puede cambiar.
3. **Carpeta:** migas de pan (Marca › Carpeta › Subcarpeta) tocables, subcarpetas con cantidad de prendas, prendas en **lista** o en **miniaturas** con el mismo botón de dos opciones de los resultados de Inicio; una sola preferencia por celular, recordada entre sesiones. Esa preferencia **no se aplica a las últimas 4 de Inicio**, que siempre van en miniatura. Estado vacío y botones «+ Carpeta», «+ Prenda» y «+ Conjunto» (los dos últimos, solo dentro de una carpeta).
4. **Ficha de prenda:** tira de fotos con botones «Sacar foto» y «Elegir de la galería», nombre, etiqueta de estado, ruta, «Forma parte de» (si es pieza de un conjunto), tarjeta con tela, descripción y talles, variantes, tabla de stock (solo marca propia), piezas (solo conjuntos) y botones «Archivar» y «Eliminar». Los talles se cargan de a uno en la hoja de edición con un campo numérico y «Agregar»; allí se ven como etiquetas que se pueden quitar, mientras que la ficha los muestra separados por coma. Tienen atajos 85, 90, 95, 100, 105, 110 y 115 y el campo abre el teclado numérico; la opción **«Talle único»** reemplaza a los talles numéricos. En una prenda de marca de terceros no aparece la sección de variantes, porque es solo ficha técnica; si quedaron variantes guardadas de antes, **no se muestran, no cuentan como variantes en los conteos ni en los avisos de borrado —sus fotos sí se cuentan en el aviso de fotos y se borran con la prenda— y no se ofrecen en filtros ni stock**.
5. **Insumos:** lista única del taller con los pendientes primero y los comprados después, en el orden en que se agregaron; cada fila muestra el nombre, la cantidad tal como se escribió y una tilde de «comprado» de al menos 44 px. Tildar y destildar no pide confirmación y mueve la fila de grupo. «+ Agregar insumo» abre una hoja con nombre (80) y cantidad (40), ambos obligatorios, con los errores de la API en la hoja. «Limpiar comprados» aparece solo con al menos un comprado, pide confirmación e informa cuántos borra; borrar un insumo también pide confirmación desde el menú de la fila. El mismo menú ofrece «Editar», que abre una hoja con el nombre y la cantidad **ya escritos**, los mismos límites (80 y 40) y los mismos mensajes del alta; al guardar no se pide confirmación y la fila conserva su tilde de «comprado» y su lugar en el orden. Cerrar esa hoja sin guardar no cambia nada. Sin insumos: «Todavía no hay insumos» y la acción de agregar; no se muestra un grupo de comprados vacío. No hay autor, fecha de modificación ni historial.
6. **Notas:** lista con la última creada primero, cada una con su título y, si tiene fotos, la miniatura de la primera; una nota sin fotos se ve solo con su título. «+ Nueva nota» abre una hoja con título (obligatorio, 80), texto opcional (2000, con saltos de línea) y hasta cinco fotos con «Sacar foto» y «Elegir de la galería». El detalle muestra el título, el texto completo con sus saltos y la tira de fotos: sin texto no se ve la sección, sin fotos no hay tira ni placeholder pero sí «Sacar foto» y «Elegir de la galería» mientras haya menos de cinco. Tocar una foto abre el visor compartido con la versión comprimida de hasta 1600 px, «Cerrar», anterior y siguiente y zoom de dos dedos; quitar una foto pide confirmación y libera un lugar. «Eliminar nota» informa cuántas fotos se pierden y vuelve a la lista. «Editar» abre una hoja con el título y el texto **ya escritos** (mismos límites y mensajes que el alta); al guardar no pide confirmación, no cambia la fecha de alta y no toca las fotos, su orden, la miniatura ni el lugar de la nota en la lista; cerrar sin guardar no cambia nada y la hoja no ofrece fotos ni reemplazo de foto. Sin notas: «Todavía no hay notas» y «Crear la primera nota». No hay autor, fecha de modificación ni historial.
- Barra superior con botón volver y título. La barra inferior tiene cuatro secciones —**Inicio**, **Marcas**, **Insumos** y **Notas**— con ícono de línea y texto; la activa se marca con color de acento y `aria-current="page"`. Marcas, una marca, una carpeta, la ficha de una prenda o conjunto y Archivadas marcan Marcas; una nota marca Notas. La barra se ve en todas las pantallas principales y se oculta al abrir una hoja de alta o de edición, un diálogo de confirmación o el visor de fotos.
- Crear (marca, carpeta, prenda, insumo, nota) se hace en una hoja que sube desde abajo. Editar un insumo o una nota también se hace en una hoja que sube desde abajo; cerrarla sin guardar no cambia nada. Confirmar eliminar o archivar, en un diálogo centrado.

## Buscador y filtros de Inicio
- **Buscador global:** busca en el nombre, la descripción y la tela (los conjuntos no tienen tela) de todas las marcas y carpetas a la vez. No distingue mayúsculas, tildes, ñ ni diéresis, y cada palabra vale por fragmento y en cualquier orden: todas las palabras escritas tienen que aparecer, cada una en al menos uno de esos campos. No busca el nombre de la marca, de la carpeta ni de la variante; esos datos se eligen con los filtros. Una búsqueda vacía o con solo espacios es como no tener texto.
- **Seis filtros de selección múltiple:** Marca, Tipo de marca (propia o de terceros), Carpeta, Variante, Talle y Estado de stock. Se puede elegir más de un valor de cada filtro y se suman (basta que coincida uno); los filtros distintos se exigen a la vez. En el filtro de talle, «Único» coincide con las prendas de talle único y se suma por OR con los talles numéricos: «Único» y 90 traen ambas, y una prenda con 90 no coincide con «Único». La carpeta incluye todas sus subcarpetas, y una misma prenda no se repite si cae en dos carpetas solapadas. También se ofrecen marcas y carpetas vacías; los talles y variantes salen solo de prendas no archivadas, y las variantes solo de marcas propias. La hoja de filtros muestra cada opción con su texto en español y casillas de 44 px; la carpeta muestra su ruta («Taller > Vestidos») y avisa «Incluye sus subcarpetas». «Aplicar» confirma el borrador y cierra la hoja; «Quitar todo» limpia el borrador sin cerrar; «Cancelar» cierra sin aplicar.
- **Chips y «Limpiar todo»:** con texto o algún filtro, debajo del buscador se listan los valores activos como resumen («Texto: alba», «Marca: Taller», «Talle: 90», «Estado: Poco stock»). «Limpiar todo» es la acción global: borra el texto y los seis filtros y vuelve a Inicio con las marcas como tarjetas y las últimas 4; aparece solo con texto o algún filtro. No confundirlo con «Quitar todo», que solo limpia el borrador de la hoja de filtros.
- **Resultados:** cada prenda o conjunto aparece una vez, con miniatura o placeholder, nombre, ruta separada por «>» y, cuando corresponde, la etiqueta de estado («Sin stock», «Poco stock», «Con stock» o «Ficha técnica») y «Conjunto». En lista se agrega la ruta; en miniaturas, no. No se muestra el tipo de marca: no aparecen «Propia» ni «Terceros», porque «Ficha técnica» ya distingue a las prendas de terceros.
- **Inicio sin búsqueda:** sin texto ni filtros se muestran las marcas como tarjetas, un acceso a **Archivadas** y «Últimas agregadas» con hasta 4 prendas y conjuntos no archivados de cualquier marca, de la más nueva a la más vieja, siempre en miniatura y con su etiqueta de estado o «Ficha técnica», y «Conjunto» cuando corresponde. Desarchivar no cambia el orden de alta: la prenda recupera su lugar según esa fecha. La lista completa mezclada no se muestra hasta escribir o aplicar un filtro.
- **Lista o miniaturas:** botón de dos opciones en los resultados de Inicio y en cada carpeta; una sola preferencia por celular, recordada entre sesiones. En miniaturas, tarjeta con la primera foto o placeholder, nombre y etiquetas, **sin ruta**; en lista, miniatura, nombre, ruta y etiquetas. En Inicio sin búsqueda el botón no aparece y las últimas 4 siguen en miniatura. Tampoco aparece en Archivadas, en la lista de subcarpetas de una marca (sí aparece en la lista de prendas de una carpeta) ni en el selector de piezas de un conjunto, que mantienen su vista. Cambiar de vista no toca texto, filtros, contador ni orden.
- **Estados vacíos:** con texto o filtros y sin coincidencias se ve «Ningún resultado» con «Limpiar todo», sin borrar lo escrito ni los filtros. Sin texto ni filtros y sin marcas se ve «Todavía no hay marcas» + «Crear la primera marca». Con marcas pero sin ninguna prenda ni conjunto no archivado (porque no hay o porque están todas archivadas) se ven las tarjetas, «Todavía no hay prendas» + «Ir a Marcas» y el acceso a Archivadas.

## Talles y stock de la ficha
- **Carga de talles:** en la hoja de edición, campo numérico + «Agregar», sin listas ni comas; cada talle es una etiqueta con su botón de quitar. Los atajos 85, 90, 95, 100, 105, 110 y 115 solo agregan, y el campo abre el teclado numérico. Se rechazan 0, negativos, decimales y texto con un mensaje de entero positivo.
- **Quitar un talle:** sin stock no pide confirmación; con stock pide confirmación e informa las unidades que se pierden.
- **«Talle único»:** excluyente con los talles numéricos; un conjunto no lo ofrece. La prenda recuerda el modo al reabrir la ficha y al actualizar.
- **Cambio de modo:** pide **una sola confirmación**, informa el stock que se pierde y, al confirmar, borra los talles numéricos con sus etiquetas y las filas y cantidades del modo anterior (o la columna «Único» y su stock); la tabla queda con el nuevo modo vacío. Al volver a numérico no reaparecen los talles anteriores; cancelar no cambia nada.
- **Tabla de stock:** columnas por talle o una sola columna **«Único»**; mismo total, estado y umbral en ambos modos.
- **Marcas de terceros:** sin variantes visibles, con «Ficha técnica» y sin tabla de stock; las variantes guardadas no se muestran, no cuentan como variantes en los conteos ni en los avisos de borrado —sus fotos sí se cuentan en el aviso de fotos y se borran con la prenda— y no se ofrecen en filtros ni stock. Una prenda de terceros con variantes o filas de stock guardadas (datos viejos de ejemplo) no se puede mover a una marca propia.

## Colores
| Uso | Color |
|---|---|
| Fondo | `#FBF7F2` |
| Texto | `#2A2421` |
| Texto secundario | `#6B605A` |
| Acento (botones, activo) | `#9A3B5A` |
| Tarjetas | `#FFFFFF` con borde `#E9E0D8` |
| Bordes de campos y chips | `#CFC4BB` |
| Peligro (eliminar) | `#9B2C2C` |

Etiquetas de estado (fondo / texto):
- Con stock: `#E1EEE5` / `#2F5A41`
- Poco stock: `#FBEBC8` / `#6E4700`
- Sin stock: `#F8DEDE` / `#8E2A2A`
- Ficha técnica: `#E8E4DF` / `#4A423D`
- Conjunto: `#EDE7F3` / `#4B3A66`
- Marca propia: `#F4DDE3` / `#7A2C45`; Terceros: `#E8E4DF` / `#4A423D`

El estado nunca se indica solo con color: siempre lleva texto.

## Tipografía
- Títulos: Fraunces (peso 600), con respaldo Georgia, serif.
- Texto: Inter 15 px, con respaldo system-ui.
- Etiquetas pequeñas de sección en mayúsculas, 12 px, peso 600, color secundario.

## Forma y tamaños
- Radios: tarjetas 16, botones 14, campos 12, chips 18, etiquetas 10.
- Áreas táctiles de al menos 44 px; botones principales de 48 px y filas de lista de 64 px.
- Margen lateral de 16 px; la página no se desplaza de costado (solo la tabla de stock y las tiras de fotos, dentro de su caja).
- Botón principal: fondo acento y texto blanco. Botón secundario: blanco con borde. Botón de agregar: borde punteado en color acento.
- Íconos de línea (trazo 2 px), sin emojis. Texto de la interfaz en español.

## Accesibilidad
- Texto con contraste suficiente; botones reales (`<button>`), campos con su `<label>`.
- Botones de solo ícono con `aria-label`.
- Foco visible: contorno de 2 px en color acento.
