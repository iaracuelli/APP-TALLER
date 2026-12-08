# Guía de diseño — App del Taller
Referencia visual aprobada (mockup navegable). La interfaz debe seguirla. Si algo choca con una spec, manda la spec y se avisa.

## Pantallas (390 px de ancho, una sola página con barra inferior)
1. **Inicio:** buscador, chips de filtro de stock (Todas, Con stock, Poco, Sin stock), contador de prendas y lista de prendas (miniatura, nombre, ruta y etiqueta de estado).
2. **Marcas:** lista con etiqueta Propia o Terceros y botón «+ Nueva marca». Aclaración: el nombre se puede cambiar.
3. **Carpeta:** migas de pan (Marca › Carpeta › Subcarpeta) tocables, subcarpetas con cantidad de prendas, prendas, estado vacío y botones «+ Carpeta» y «+ Prenda».
4. **Ficha de prenda:** tira de fotos con botón «Cámara o galería», nombre, etiqueta de estado, ruta, «Forma parte de» (si es pieza de un conjunto), tarjeta con tela, descripción y talles, variantes, tabla de stock (solo marca propia), piezas (solo conjuntos) y botones «Archivar» y «Eliminar».
5. **Insumos** y 6. **Notas:** listas con botón de agregar; las notas pueden llevar fotos.
- Barra superior con botón volver y título. Barra inferior con 4 secciones: Inicio, Marcas, Insumos y Notas.
- Crear (marca, carpeta, prenda, insumo, nota) se hace en una hoja que sube desde abajo. Confirmar eliminar o archivar, en un diálogo centrado.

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
