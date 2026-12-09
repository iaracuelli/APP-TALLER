# Guía de diseño — App del Taller
Referencia visual aprobada (mockup navegable). La interfaz debe seguirla. Si algo choca con una spec, manda la spec y se avisa.

## Pantallas (390 px de ancho, una sola página con barra inferior)
1. **Inicio:** buscador global visible al abrir, botón de filtros con la cantidad de activos y su hoja, chips de resumen de los filtros activos, «Limpiar todo», contador de prendas y lista de prendas y conjuntos (miniatura, nombre, ruta y etiqueta de estado). El antiguo chip «Todas» se reemplaza por «Limpiar todo»: harían lo mismo y dos controles para la misma acción confunden.
2. **Marcas:** lista con etiqueta Propia o Terceros y botón «+ Nueva marca». Aclaración: el nombre se puede cambiar.
3. **Carpeta:** migas de pan (Marca › Carpeta › Subcarpeta) tocables, subcarpetas con cantidad de prendas, prendas, estado vacío y botones «+ Carpeta» y «+ Prenda».
4. **Ficha de prenda:** tira de fotos con botones «Sacar foto» y «Elegir de la galería», nombre, etiqueta de estado, ruta, «Forma parte de» (si es pieza de un conjunto), tarjeta con tela, descripción y talles, variantes, tabla de stock (solo marca propia), piezas (solo conjuntos) y botones «Archivar» y «Eliminar».
5. **Insumos:** lista única del taller con los pendientes primero y los comprados después, en el orden en que se agregaron; cada fila muestra el nombre, la cantidad tal como se escribió y una tilde de «comprado» de al menos 44 px. Tildar y destildar no pide confirmación y mueve la fila de grupo. «+ Agregar insumo» abre una hoja con nombre (80) y cantidad (40), ambos obligatorios, con los errores de la API en la hoja. «Limpiar comprados» aparece solo con al menos un comprado, pide confirmación e informa cuántos borra; borrar un insumo también pide confirmación desde el menú de la fila. El mismo menú ofrece «Editar», que abre una hoja con el nombre y la cantidad **ya escritos**, los mismos límites (80 y 40) y los mismos mensajes del alta; al guardar no se pide confirmación y la fila conserva su tilde de «comprado» y su lugar en el orden. Cerrar esa hoja sin guardar no cambia nada. Sin insumos: «Todavía no hay insumos» y la acción de agregar; no se muestra un grupo de comprados vacío. No hay autor, fecha de modificación ni historial.
6. **Notas:** lista con la última creada primero, cada una con su título y, si tiene fotos, la miniatura de la primera; una nota sin fotos se ve solo con su título. «+ Nueva nota» abre una hoja con título (obligatorio, 80), texto opcional (2000, con saltos de línea) y hasta cinco fotos con «Sacar foto» y «Elegir de la galería». El detalle muestra el título, el texto completo con sus saltos y la tira de fotos: sin texto no se ve la sección, sin fotos no hay tira ni placeholder pero sí «Sacar foto» y «Elegir de la galería» mientras haya menos de cinco. Tocar una foto abre el visor compartido con la versión comprimida de hasta 1600 px, «Cerrar», anterior y siguiente y zoom de dos dedos; quitar una foto pide confirmación y libera un lugar. «Eliminar nota» informa cuántas fotos se pierden y vuelve a la lista. «Editar» abre una hoja con el título y el texto **ya escritos** (mismos límites y mensajes que el alta); al guardar no pide confirmación, no cambia la fecha de alta y no toca las fotos, su orden, la miniatura ni el lugar de la nota en la lista; cerrar sin guardar no cambia nada y la hoja no ofrece fotos ni reemplazo de foto. Sin notas: «Todavía no hay notas» y «Crear la primera nota». No hay autor, fecha de modificación ni historial.
- Barra superior con botón volver y título. La barra inferior tiene cuatro secciones —**Inicio**, **Marcas**, **Insumos** y **Notas**— con ícono de línea y texto; la activa se marca con color de acento y `aria-current="page"`. Marcas, una marca, una carpeta, la ficha de una prenda o conjunto y Archivadas marcan Marcas; una nota marca Notas. La barra se ve en todas las pantallas principales y se oculta al abrir una hoja de alta o de edición, un diálogo de confirmación o el visor de fotos.
- Crear (marca, carpeta, prenda, insumo, nota) se hace en una hoja que sube desde abajo. Editar un insumo o una nota también se hace en una hoja que sube desde abajo; cerrarla sin guardar no cambia nada. Confirmar eliminar o archivar, en un diálogo centrado.

## Buscador y filtros de Inicio
- **Buscador global:** busca en el nombre, la descripción y la tela (los conjuntos no tienen tela) de todas las marcas y carpetas a la vez. No distingue mayúsculas, tildes, ñ ni diéresis, y cada palabra vale por fragmento y en cualquier orden: todas las palabras escritas tienen que aparecer, cada una en al menos uno de esos campos. No busca el nombre de la marca, de la carpeta ni de la variante; esos datos se eligen con los filtros. Una búsqueda vacía o con solo espacios es como no tener texto.
- **Seis filtros de selección múltiple:** Marca, Tipo de marca (propia o de terceros), Carpeta, Variante, Talle y Estado de stock. Se puede elegir más de un valor de cada filtro y se suman (basta que coincida uno); los filtros distintos se exigen a la vez. La carpeta incluye todas sus subcarpetas, y una misma prenda no se repite si cae en dos carpetas solapadas. La hoja de filtros muestra cada opción con su texto en español y casillas de 44 px; la carpeta muestra su ruta («Taller > Vestidos») y avisa «Incluye sus subcarpetas».
- **Chips y «Limpiar todo»:** debajo del buscador se listan los valores activos como resumen («Marca: Taller», «Talle: 90», «Estado: Poco stock»). Limpiar todo borra el texto y los seis filtros y vuelve a la lista completa; aparece solo con texto o algún filtro.
- **Resultados:** cada prenda o conjunto aparece una vez, con miniatura o placeholder, nombre, ruta separada por «>» y, cuando corresponde, la etiqueta de estado («Sin stock», «Poco stock», «Con stock» o «Ficha técnica») y «Conjunto». No se muestra el tipo de marca: no aparecen «Propia» ni «Terceros», porque «Ficha técnica» ya distingue a las prendas de terceros.
- **Estados vacíos:** con texto o filtros y sin coincidencias se ve «Ningún resultado» con «Limpiar todo», sin borrar lo escrito ni los filtros. Sin texto ni filtros y sin datos se ve «Todavía no hay marcas» + «Crear la primera marca», o «Todavía no hay prendas» + «Ir a Marcas» si ya hay marcas.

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
