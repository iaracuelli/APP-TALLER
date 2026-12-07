# Spec 001 · Fichas de prendas y carpetas

> Estado: BORRADOR. Describe el qué y el porqué; no nombra tecnología (eso va en `plan.md`).

## Contexto y objetivo
En el taller se trabaja con una marca propia y con marcas de terceros. Hoy los modelos, sus detalles y sus fotos están anotados en papeles, y encontrar cómo va una prenda lleva tiempo. Esta spec cubre la base de la app: organizar las prendas en marcas y carpetas, y guardar de cada una una **ficha técnica** con fotos, para consultarla cuando haga falta.

## Usuarios / actores
- **Usuaria del taller:** quien carga y consulta fichas, desde un celular Android, dentro del taller.
- Son dos personas (Iara y su mamá), con el mismo nivel de acceso.

## Historias de usuario
- Como usuaria, quiero ordenar las prendas en carpetas por marca y por tipo, para encontrarlas sin buscar a mano.
- Como usuaria, quiero sacar una foto de una prenda y guardarla con su nombre y detalles, para consultarla después.
- Como usuaria, quiero anotar los colores o estampas de un mismo modelo, para no repetir la ficha completa.
- Como usuaria, quiero que la app me avise antes de borrar algo, para no perder trabajo por error.

## Requisitos funcionales (EARS)
**Marcas**
- RF-1: EL SISTEMA permitirá registrar una marca con nombre y tipo (propia o de terceros).
- RF-2: SI el usuario intenta crear una marca con un nombre que ya existe, ENTONCES EL SISTEMA rechazará la operación e informará que ya existe.

**Carpetas**
- RF-3: CUANDO el usuario cree una carpeta, EL SISTEMA la ubicará dentro de la marca o de la carpeta que elija.
- RF-4: EL SISTEMA permitirá anidar carpetas sin límite de profundidad.
- RF-5: CUANDO el usuario abra una carpeta, EL SISTEMA mostrará sus subcarpetas, sus prendas y la ruta completa (marca > carpeta > subcarpeta).
- RF-6: SI el usuario crea una carpeta con el mismo nombre que otra dentro del mismo lugar, ENTONCES EL SISTEMA rechazará la operación.
- RF-7: CUANDO el usuario renombre una carpeta, EL SISTEMA conservará todo su contenido.
- RF-8: CUANDO el usuario mueva una carpeta a otro lugar, EL SISTEMA moverá también sus subcarpetas y prendas.
- RF-9: SI el usuario intenta mover una carpeta dentro de sí misma o de una de sus subcarpetas, ENTONCES EL SISTEMA rechazará la operación.
- RF-10: SI el usuario intenta eliminar una carpeta que tiene contenido, ENTONCES EL SISTEMA pedirá confirmación e informará cuántas subcarpetas y prendas se eliminarán.

**Prendas y fichas**
- RF-11: CUANDO el usuario cree una prenda, EL SISTEMA exigirá nombre y carpeta, y permitirá completar descripción, tela y talles.
- RF-12: EL SISTEMA permitirá escribir la descripción como texto libre, sin campos obligatorios para medidas, breteles, elásticos u otros detalles.
- RF-13: EL SISTEMA permitirá asociar una o más fotos a una prenda.
- RF-14: CUANDO el usuario agregue una foto desde un celular, EL SISTEMA le permitirá tomarla en ese momento con la cámara o elegirla de la galería.
- RF-15: SI el archivo elegido no es una imagen, ENTONCES EL SISTEMA lo rechazará e informará el motivo.
- RF-16: EL SISTEMA permitirá registrar variantes de una prenda (color o estampa), cada una con nombre y foto opcional.
- RF-17: CUANDO el usuario abra una prenda, EL SISTEMA mostrará su ficha completa: fotos, descripción, tela, talles y variantes.
- RF-18: CUANDO el usuario edite una ficha, EL SISTEMA guardará los cambios y conservará los datos que no modificó.
- RF-19: CUANDO el usuario mueva una prenda a otra carpeta, EL SISTEMA la mostrará en la nueva carpeta y dejará de mostrarla en la anterior.
- RF-20: CUANDO el usuario elimine una prenda, EL SISTEMA pedirá confirmación y, al confirmar, eliminará su ficha, sus variantes y sus fotos.

**Conjuntos, archivo y nombres**
- RF-21: EL SISTEMA permitirá crear un conjunto como una ficha propia que enlaza a otras prendas (sus piezas), sin copiarlas.
- RF-22: CUANDO el usuario abra una prenda que forma parte de un conjunto, EL SISTEMA mostrará a qué conjuntos pertenece; y al abrir un conjunto, mostrará sus piezas.
- RF-23: CUANDO el usuario archive una prenda, EL SISTEMA la ocultará de las listas y la conservará, y permitirá verla y desarchivarla después.
- RF-24: EL SISTEMA permitirá cambiar el nombre de una marca o de una carpeta en cualquier momento.
- RF-25: EL SISTEMA registrará los talles como números enteros positivos y los mostrará de menor a mayor.

## Requisitos no funcionales
- RNF-1: EL SISTEMA se podrá usar con comodidad en la pantalla de un celular Android, sin necesidad de ampliar ni desplazarse de costado.
- RNF-2: EL SISTEMA mostrará el contenido de una carpeta en menos de 3 segundos con 500 prendas y conexión normal (valor propuesto, a validar).
- RNF-3: EL SISTEMA no perderá datos ya guardados cuando se actualice la aplicación.
- RNF-4: Todos los textos de la interfaz estarán en español.

## Casos límite
- Nombre vacío o con solo espacios (marca, carpeta, prenda, variante).
- Nombres muy largos, con tildes, ñ o símbolos.
- Carpeta vacía y marca sin carpetas.
- Mover una carpeta a su propia subcarpeta (ciclo).
- Eliminar una carpeta con muchas subcarpetas y prendas.
- Foto muy pesada o que falla a mitad de la subida por mala conexión.
- Dos personas editando la misma ficha a la vez.
- Prenda sin ninguna foto.

## Fuera de alcance
- Cantidades de stock por talle y variante (spec 002).
- Búsqueda y filtros (spec 003).
- Lista de insumos y notas con fotos (spec 004).
- Instalación como app, uso compartido entre dos celulares y publicación en internet (spec 005).
- Uso sin conexión a internet, historial de cambios y exportación a PDF.

## Criterios de finalización
- [ ] Cada RF se puede probar con al menos un test o una prueba manual descripta.
- [ ] Se puede crear una marca, tres niveles de carpetas y una prenda con dos fotos y dos variantes.
- [ ] Mover o eliminar una carpeta con contenido nunca deja prendas huérfanas ni pierde datos sin confirmación.
- [ ] Todos los casos límite listados tienen un comportamiento definido.
- [ ] Probado en un celular Android real.
- [ ] No hay dudas abiertas sin resolver.

## Dudas abiertas
- [NECESITA ACLARACIÓN] ¿Cuántas fotos como máximo por prenda y de qué tamaño?
- [NECESITA ACLARACIÓN] ¿Se puede eliminar una marca que tiene carpetas y prendas?
- [NECESITA ACLARACIÓN] ¿Hace falta saber quién hizo cada cambio?

## Decisiones tomadas
- Una prenda está en una sola carpeta; los conjuntos enlazan a sus piezas (RF-21, RF-22).
- Archivar (recuperable) y eliminar (definitivo) son acciones separadas; no hay papelera (RF-23, RF-20).
