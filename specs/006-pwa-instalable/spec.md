# Spec 006 · PWA instalable

> Estado: APROBADA. Describe el qué y el porqué; no nombra tecnología de implementación (eso va en `plan.md`), salvo los nombres pedidos: manifest, service worker, íconos, Cache Storage/`caches`, PNG y Lighthouse. Las decisiones cerradas con el usuario están en «Decisiones tomadas» y no quedan dudas abiertas.

## Contexto y objetivo

La app del taller ya funciona en el navegador con todas las funcionalidades de las specs 001 a 005, incluido el acceso con contraseña. Las dos personas del taller la usan desde sus celulares Android y quieren poder **instalarla como app** en la pantalla de inicio, con su propio ícono y nombre «Taller», para abrirla directamente sin pasar por la barra del navegador.

Esta spec agrega lo mínimo para que la app sea **instalable como PWA**:

- Un **manifest** con el nombre «Taller», sus íconos con propósito `any`, colores y modo de visualización independiente (`standalone`), que arranca en la raíz (`/`), declara idioma español y alcance en la raíz (`/`).
- **Dos íconos** simples, en los tamaños que pide el navegador (192 × 192 y 512 × 512 píxeles), con fondo del color de tema `#9A3B5A` y una «T» blanca simple, livianos (hasta 20 KB por PNG) y con propósito `any`.
- Un **service worker mínimo**, el necesario para que el navegador considere la app instalable. No usa Cache Storage ni `caches` ni almacenamiento en caché, no guarda la app para uso sin conexión y su manejador de fetch explícito deja pasar todo a la red sin alterar la petición ni la respuesta (no responde por su cuenta). Sigue valiendo la protección de la spec 005: sin sesión, la API protegida (fuera del estado público de acceso y de la operación de ingreso ya públicos de la spec 005) y las fotos siguen respondiendo 401.

No se agrega un botón «Instalar» propio: la instalación usa el flujo del propio navegador (Chrome en Android). No hay notificaciones push, tienda de apps, uso sin conexión ni cambios en los datos o en las reglas de negocio de las specs 001 a 005.

La app ya está desplegada en una dirección con HTTPS válido, que se usa para la prueba manual de instalación en un Android real después de subir o copiar los archivos nuevos a PythonAnywhere y recargar la app; el plan y la tarea correspondiente lo detallan. En este entorno, la instalabilidad se verifica en localhost con Chrome DevTools (Application → Manifest y Service Workers); Lighthouse se usa solo como complemento, porque ya no tiene una categoría PWA.

## Usuarios / actores

- **Usuaria del taller:** cualquiera de las dos personas del taller, desde un celular Android. Instala la app con el flujo de Chrome y la abre como una app más.
- **Quien no conoce la contraseña:** sin sesión solo puede cargar los archivos públicos de la PWA (manifest, íconos y service worker), el estado público de acceso y la operación de ingreso de la spec 005; no accede a datos, al resto de la API ni a las fotos (spec 005).
- **Quien administra la app:** actualiza el servidor con los archivos nuevos (en producción, los sube o copia a PythonAnywhere y recarga la app); no hay configuración nueva de la PWA ni dependencias que instalar.
- No hay usuarios, roles, permisos por persona, notificaciones ni autoría.

## Historias de usuario

- Como usuaria del taller, quiero instalar la app en mi celular con su ícono y el nombre «Taller», para abrirla como una app y no tener que buscar la dirección en el navegador.
- Como usuaria, quiero que al abrir la app instalada se vea sin la barra del navegador (visualización `standalone`), para aprovechar mejor la pantalla del celular.
- Como usuaria, quiero que la app instalada respete la contraseña de la spec 005, para que quien tome el celular sin ingresar no vea mis fichas, fotos, stock, insumos ni notas.
- Como administradora, quiero que el service worker no guarde datos ni fotos en el celular, para que la protección de la contraseña no se pierda por una copia en caché.
- Como administradora, quiero que los íconos se puedan reemplazar después sin tocar el manifest, para cambiar la imagen cuando quiera conservando la instalación.

## Requisitos funcionales (EARS)

Cada requisito indica su tipo: **ubicuo** (vale siempre), **evento** (se dispara cuando pasa algo), **estado** (vale mientras dura una condición), **error** (situación no deseada) u **opcional** (función que puede no estar).

### Manifest e íconos

- RF-1 (ubicuo): EL SISTEMA dispondrá de un manifest con nombre «Taller», nombre corto «Taller», idioma español (`es` o prefijo `es-*`), `id` estable `/` (opcional), inicio en la raíz (`/`), alcance en la raíz (`/`), visualización `standalone`, color de tema `#9A3B5A` y color de fondo `#FBF7F2`.
- RF-2 (ubicuo): EL SISTEMA declarará en el manifest un ícono de 192 × 192 píxeles y otro de 512 × 512 píxeles, cada uno con su tamaño, su tipo de imagen y propósito `any`, en direcciones propias de la app; no se exigirá propósito `maskable`.
- RF-3 (evento): CUANDO se cargue la página principal de la app, EL SISTEMA enlazará el manifest y declarará el color de tema `#9A3B5A` para el navegador.
- RF-4 (ubicuo): EL SISTEMA tendrá dos íconos en formato PNG, uno de 192 × 192 píxeles y otro de 512 × 512 píxeles, simples, con fondo del color de tema `#9A3B5A` y una «T» blanca simple que forma parte del ícono generado, de hasta 20 KB cada uno; se podrán reemplazar por otras imágenes del mismo tamaño y nombre sin tocar el manifest.
- RF-5 (ubicuo): EL SISTEMA mostrará la app instalada con el nombre «Taller» y su ícono, y el manifest y los íconos serán válidos para que el navegador ofrezca instalarla.

### Service worker

- RF-6 (evento): CUANDO la app se abra en un navegador compatible con service worker, EL SISTEMA registrará un service worker con alcance en la raíz (`/`), que quedará activo y controlando la página tras la carga o una recarga (o con control inmediato si el plan lo indica); si el registro falla o el navegador no lo soporta, la app seguirá funcionando normalmente en el navegador sin mostrar errores ni romper ninguna pantalla.
- RF-7 (ubicuo): EL SISTEMA usará un service worker mínimo con un manejador de fetch explícito que no cachea: no usará Cache Storage ni `caches` ni almacenamiento en caché, no guardará respuestas de la API, ni fotos, ni archivos de la app, y dejará pasar toda petición a la red sin alterar la petición ni la respuesta (no responde por su cuenta).
- RF-8 (ubicuo): EL SISTEMA tendrá un service worker con instalación y activación mínimas, sin pasos de caché; cuando se actualice el service worker, la versión nueva reemplazará a la anterior sin tocar datos, sesiones ni el funcionamiento de la app.
- RF-9 (ubicuo): EL SISTEMA no permitirá que el service worker interfiera con la autenticación ni con las rutas protegidas: su manejador de fetch no altera ni responde por su cuenta; las peticiones a la API, fotos y pantallas pasan a la red con sus cookies y respuestas intactas (la renovación de sesión de la spec 005 sigue igual), no abrirá acceso a datos, fotos ni rutas privadas y, como archivo público, la carga del archivo del service worker no renovará la sesión de la spec 005.

### Públicos y protección

- RF-10 (ubicuo): EL SISTEMA dejará públicos sin sesión el manifest, los íconos y el service worker, además de los archivos estáticos del frontend, el estado público de acceso (`password_required`) y la operación de ingreso ya públicos en la spec 005; el resto de la API (incluidos datos de la app), las fotos de uploads y cualquier dato o archivo de datos seguirán exigiendo sesión y responderán 401 con «No autorizado» sin sesión válida.
- RF-11 (evento): CUANDO alguien abra la app instalada en la raíz (`/`), EL SISTEMA se comportará igual que en el navegador según la spec 005: con contraseña configurada mostrará primero la pantalla de ingreso y no mostrará datos hasta ingresar; sin contraseña configurada abrirá directamente en Inicio.

### Instalación

- RF-12 (estado): MIENTRAS la app se sirva por HTTPS válido o en localhost, EL SISTEMA será instalable en Chrome (en Android con HTTPS válido y en escritorio local con localhost): el manifest será válido (nombre, íconos de 192 y 512 con propósito `any`, colores, visualización `standalone`, inicio y alcance en `/`, idioma español), el service worker estará activo y controlando la página tras la carga o recarga (o con control inmediato si el plan lo indica), los íconos serán accesibles y no habrá errores de instalabilidad.
- RF-13 (estado): MIENTRAS la app esté instalada, EL SISTEMA se abrirá en modo `standalone` en la raíz (`/`), con el nombre «Taller» y su ícono, sin la barra del navegador.
- RF-14 (ubicuo): EL SISTEMA no tendrá botón «Instalar» propio ni notificaciones push, no se publicará en ninguna tienda de apps y no ofrecerá uso sin conexión ni caché de la app; la instalación usa solo el flujo del navegador.
- RF-15 (error): SI la app se abre en un Android por una dirección HTTP común (sin HTTPS válido), ENTONCES Chrome no ofrecerá la instalación; la app cargará igual en el navegador y el ingreso y la sesión dependerán de la spec 005 (en producción la cookie Secure exige HTTPS); la falta de instalación no se considerará un fallo de la app.

## Requisitos no funcionales

- RNF-1: Lo que se muestre en la app (incluida la pantalla de ingreso al abrir la app instalada) seguirá pensado para un celular Android de 390 píxeles de ancho, sin desplazamiento de costado, y todos los textos de la interfaz estarán en español.
- RNF-2: La app será instalable de forma verificable: manifest válido con nombre «Taller», idioma español (`es` o prefijo `es-*`), íconos de 192 y 512 accesibles con propósito `any`, colores `#9A3B5A` y `#FBF7F2`, visualización `standalone`, inicio y alcance en `/`, service worker activo y controlando la página tras la carga o recarga (o con control inmediato si el plan lo indica) y sin errores de instalabilidad en Chrome.
- RNF-3: El service worker no usará Cache Storage ni `caches` ni guardará en caché respuestas de la API, fotos ni archivos de la app; su manejador de fetch no cachea y deja pasar toda petición a la red sin alterar la petición ni la respuesta (no responde por su cuenta); después de usarla y recargar, no habrá respuestas de la API ni fotos en caché y Cache Storage estará vacío.
- RNF-4: La PWA no romperá ninguna funcionalidad de las specs 001 a 005 ni cambiará datos, reglas de negocio, sesiones, contraseña ni rutas protegidas; no se agregarán dependencias nuevas de frontend ni un paso de build.
- RNF-5: Los íconos serán livianos (hasta 20 KB por PNG), simples y reemplazables por otros del mismo tamaño y nombre sin tocar el manifest; el manifest, los íconos y el service worker serán accesibles sin sesión.
- RNF-6: La protección de la spec 005 se mantendrá: sin sesión solo serán públicos los archivos estáticos del frontend, el estado público de acceso (`password_required`), la operación de ingreso y los archivos de la PWA (manifest, íconos y service worker); el resto de la API, las fotos de uploads y los datos seguirán devolviendo 401 «No autorizado».

## Casos límite

- Sin sesión: el manifest, los íconos y el service worker cargan igual, y la API protegida (fuera del estado público de acceso y de la operación de ingreso ya públicos de la spec 005) y las fotos siguen respondiendo 401 «No autorizado»; el service worker no abre ninguna ruta de datos.
- Navegador que no soporta service worker: la app sigue funcionando en el navegador sin errores ni pantallas rotas; no se ofrece instalación.
- Service worker que no se puede registrar (por ejemplo, por un fallo de red al pedirlo): la app sigue funcionando normalmente y no muestra errores a la usuaria.
- Íconos reemplazados por otros del mismo tamaño y nombre: la instalación sigue funcionando sin tocar el manifest; si el reemplazo no existe o tiene otro tamaño, el navegador puede marcar error de instalabilidad.
- Manifest con nombre corto «Taller» y nombre «Taller»: en la pantalla de inicio y en el arranque se ve «Taller».
- Instalación con contraseña configurada: al abrir la app instalada se muestra primero el ingreso de la spec 005; recién al ingresar se ven las pantallas y los datos; el ingreso y la sesión funcionan igual que en el navegador.
- Instalación sin contraseña configurada: al abrir la app instalada se entra directo a Inicio, sin pantalla de ingreso.
- Actualización del service worker: la versión nueva se instala y activa sola; no se borran datos, fotos ni sesiones y la app sigue igual.
- Borrar los datos del sitio en el navegador: se pierden la sesión y el registro del service worker del lado del navegador, y puede perderse la instalación; al volver a abrir la app en el navegador se registra de nuevo y, con contraseña configurada, se pide ingresar (spec 005); los datos del servidor no se tocan.
- Android sin HTTPS válido: Chrome no ofrece instalar la app; abierta en el navegador la app carga normalmente, pero el ingreso y la sesión dependen de la spec 005 (en producción la cookie Secure exige HTTPS); la falta de instalación no es un fallo de la app.
- Prueba manual en Android real contra la dirección HTTPS ya desplegada, después de subir o copiar los archivos nuevos a PythonAnywhere y recargar la app (el plan y la tarea lo detallan): instalar desde Chrome, ver el ícono y el nombre «Taller», abrir en `standalone` desde la raíz, comprobar que el ingreso de la spec 005 funciona y que no hay datos ni fotos en caché.
- Sin botón «Instalar» propio: la única forma de instalar es el flujo de Chrome; si el navegador no lo ofrece, la app no agrega controles propios.
- App instalada y luego se quita la contraseña (modo sin contraseña, spec 005): al abrir la app instalada se entra directo a Inicio.
- Dos celulares con la app instalada: cada uno mantiene su propia sesión según la spec 005; instalar la app no crea usuarios, datos ni autoría.

## Relación con las specs 001 a 005

- **Cumple y cierra RF-21 de la spec 005:** el service worker existe, es mínimo, no usa Cache Storage ni caché y no guarda respuestas de la API ni fotos; su manejador de fetch no altera ni responde por su cuenta; sus rutas públicas (manifest, íconos y service worker) no dan acceso a datos de la app. RF-21 deja de estar diferido: su verificación pasa a esta spec (RF-7, RF-9 y RNF-3).
- **Rutas públicas preparadas en la spec 005:** se confirman las rutas públicas de RF-20 de la spec 005 (archivos estáticos del frontend, estado público de acceso y operación de ingreso y, ahora que existen, manifest, íconos y service worker); el resto de la API, las fotos y cualquier dato siguen en 401 sin sesión (RF-10).
- **No cambia datos ni reglas de negocio:** marcas, carpetas, prendas, conjuntos, stock, búsqueda, filtros, insumos y notas funcionan igual que en las specs 001 a 004, y la contraseña, la sesión y «Cerrar sesión» funcionan igual que en la spec 005. No se agregan tablas, campos ni datos nuevos.
- **Instalación sin cambios en las pantallas:** la app instalada abre las mismas pantallas, en la misma raíz y con los mismos textos en español y medidas a 390 píxeles; no se agrega un botón de instalación propio.
- **Referencias en la spec 005:** se actualiza la referencia a RF-21 para indicar que se verifica en esta spec 006 (RF-7, RF-9 y RNF-3), sin cambiar el requisito ni romper ningún otro requisito de 005. El README se actualiza para nombrar esta spec como «PWA instalable».
- **Sigue fuera de esta spec**, como fuera de alcance / spec posterior, lo que la spec 005 dejaba pendiente y no es instalación: HTTPS y publicación en internet (se usa el despliegue existente), uso sin conexión, uso compartido entre dos celulares y edición simultánea.

## Fuera de alcance

- Uso sin conexión y caché de la app, de los archivos estáticos, de la API o de las fotos.
- Botón «Instalar» propio, avisos o banners de instalación dentro de la app.
- Notificaciones push, tienda de apps (Play Store u otra) y publicación como tarea de esta spec.
- iOS y otros sistemas fuera de Android/Chrome.
- HTTPS y despliegue: se usa la dirección HTTPS ya existente (`https://iaracuelli.pythonanywhere.com`); esta spec no configura certificados, dominio ni servidor.
- Publicar la app en internet como tarea de esta spec.
- Cambios en datos, reglas de negocio, pantallas, textos, colores, tipografía, medidas o en la funcionalidad de las specs 001 a 005.
- Sincronización entre dos celulares y edición simultánea.
- Dependencias nuevas de frontend, frameworks o paso de build.

## Criterios de finalización

- [x] El manifest existe con nombre «Taller», nombre corto «Taller», idioma español (`es` o prefijo `es-*`), `id` estable `/` opcional, inicio y alcance en `/`, visualización `standalone`, color de tema `#9A3B5A`, color de fondo `#FBF7F2` e íconos de 192 y 512 píxeles con su tamaño, tipo y propósito `any`; la página principal lo enlaza y declara el color de tema.
- [x] Existen dos íconos PNG de 192 × 192 y 512 × 512 píxeles, simples, con fondo `#9A3B5A` y una «T» blanca simple que forma parte del ícono generado, de hasta 20 KB cada uno y reemplazables sin tocar el manifest si conservan nombre y tamaño.
- [x] El service worker se registra con alcance en la raíz, queda activo y controlando la página tras la carga o recarga (o con control inmediato si el plan lo indica), tiene instalación y activación mínimas, no usa Cache Storage ni `caches` ni guarda respuestas de la API, fotos ni archivos de la app, y su manejador de fetch explícito no cachea y deja pasar todo a la red sin alterar la petición ni la respuesta (no responde por su cuenta); si el navegador no lo soporta o falla el registro, la app sigue funcionando.
- [x] El manifest, los íconos y el service worker son públicos sin sesión, junto con los archivos estáticos del frontend, el estado público de acceso (`password_required`) y la operación de ingreso de la spec 005; el resto de la API, las fotos de uploads y los datos siguen respondiendo 401 «No autorizado» sin sesión; el service worker no abre ninguna ruta de datos ni interfiere con la autenticación: las peticiones a la API, fotos y pantallas pasan con cookies y respuestas intactas (la renovación de 005 sigue) y solo la carga del archivo del service worker no renueva la sesión.
- [ ] En localhost con Chrome DevTools (Application → Manifest y Service Workers; Lighthouse solo como complemento) se comprueba que la app es instalable: manifest válido (nombre, idioma, íconos con propósito `any`, colores, visualización, inicio y alcance), service worker activo y controlando la página, sin errores de instalabilidad, íconos accesibles y sin respuestas de API ni fotos en caché (Cache Storage vacío). El nombre y el ícono instalados se verifican en un Android real. **(Local verificado en T2; nombre e ícono instalados pendientes en Android real, RF-13.)**
- [x] Queda documentada como prueba manual pendiente la instalación en un Android real contra la dirección HTTPS desplegada, después de subir o copiar los archivos nuevos a PythonAnywhere y recargar la app: instalar desde Chrome, ver el ícono y el nombre «Taller», abrir en `standalone` en la raíz, comprobar que el ingreso de la spec 005 funciona y que no hay datos ni fotos en caché. **(Documentado en README; pendiente de ejecutar.)**
- [x] Con contraseña configurada, la app instalada muestra primero el ingreso de la spec 005; sin contraseña configurada abre directo en Inicio. **(Verificado en local en el navegador, con y sin contraseña.)**
- [x] No hay botón «Instalar» propio, notificaciones push, tienda de apps ni uso sin conexión; la instalación usa solo el flujo del navegador y no se ofrece caché de la app.
- [ ] Los casos límite están cubiertos: sin sesión, navegador sin service worker, íconos reemplazados, nombre corto, contraseña configurada y modo sin contraseña, actualización del service worker, borrar datos del sitio y HTTPS ausente en Android. **(Local verificado en T2 salvo Android real; HTTP común sin service worker verificado en local; borrar datos del sitio documentado; HTTPS ausente en Android pendiente, RF-15.)**
- [x] No se agregaron dependencias de frontend ni paso de build, no se rompió ninguna funcionalidad de las specs 001 a 005 y no se cambiaron datos ni reglas de negocio.
- [x] La tabla de trazabilidad está completa: cada RF y RNF tiene su test o su prueba manual.
- [x] La referencia a RF-21 en la spec 005 y la mención a la spec 006 en el README quedaron actualizadas sin romper requisitos.

La tabla de trazabilidad es la cobertura completa de cada RF y RNF; esta lista es el resumen de aceptación.

### Trazabilidad RF → test o prueba manual

| RF | Verificación |
| --- | --- |
| RF-1 | Test de contrato del manifest: nombre «Taller», nombre corto «Taller», idioma español (`es` o prefijo `es-*`), `id` estable `/` opcional, inicio y alcance en `/`, visualización `standalone`, colores `#9A3B5A` y `#FBF7F2`. |
| RF-2 | Test de contrato del manifest: declara un ícono de 192 × 192 y otro de 512 × 512 con tamaño, tipo y propósito `any`, en direcciones propias de la app, sin exigir `maskable`. |
| RF-3 | Test de contrato de la página principal: enlaza el manifest y declara el color de tema `#9A3B5A`. |
| RF-4 | Test: existen los dos PNG de 192 × 192 y 512 × 512 píxeles, con fondo del color de tema, una «T» blanca simple y hasta 20 KB cada uno; Manual: se reemplazan por otras imágenes del mismo nombre y tamaño y la app sigue instalable sin tocar el manifest. Verificado en local (T2): reemplazo temporal de `icon-192.png` por otro PNG 192×192 y restauración. |
| RF-5 | Manual en Chrome DevTools (Application → Manifest) en localhost: no hay errores de instalabilidad y la app se ofrece como instalable; Manual en Android real después de subir o copiar los archivos nuevos a PythonAnywhere y recargar: muestra el nombre «Taller» y su ícono instalados. Verificado en local (T2); Android pendiente, no marcado. |
| RF-6 | Test de contrato: la app registra el service worker con alcance en la raíz; Manual: en localhost el service worker queda activo y controlando la página tras la carga o recarga (o con control inmediato si el plan lo indica); simular navegador sin soporte o registro fallido y comprobar que la app funciona igual y sin errores. Verificado en local (T2): activo y controlando con scope `/`; `delete Navigator.prototype.serviceWorker` y `register` rechazado no rompen Inicio. |
| RF-7 | Test de contrato del service worker: tiene manejador de fetch explícito que no cachea; no contiene Cache Storage ni `caches` ni guarda respuestas de la API, fotos o archivos de la app; su manejador deja pasar toda petición a la red sin alterar la petición ni la respuesta (no responde por su cuenta); Manual en Chrome DevTools: Cache Storage vacío y sin respuestas de API ni fotos en caché tras usar la app. Verificado en local (T2): `caches.keys()` vacío tras Inicio/Marcas/carpeta/ficha y recarga; API/uploads recibidas por red con `no-store`. |
| RF-8 | Test de contrato: instalación y activación mínimas sin pasos de caché; Manual: actualizar el service worker con una versión nueva y comprobar que se reemplaza sin tocar datos, sesiones ni pantallas. Verificado en local (T2): cambio trivial en `sw.js`, `reg.update()` reemplazó al anterior sin waiting/installing, sesión y ficha intactas; restaurado. |
| RF-9 | Test: el service worker no altera ni responde por su cuenta; las peticiones a API, fotos y pantallas pasan a la red con sus cookies y respuestas intactas (la renovación de sesión de la spec 005 sigue igual); la carga del archivo del service worker, al ser ruta pública, no renueva la sesión; sin sesión no da acceso a datos. Manual: navegar con y sin sesión y revisar que la API, las fotos y la renovación responden igual que antes. Verificado en local (T2): API/uploads 200 con cookie y `Set-Cookie` de renovación, 401 sin sesión, logout/login y sin caché. |
| RF-10 | Test de contrato de rutas: sin sesión responden 200 el manifest, los íconos, el service worker, el estado público de acceso y la operación de ingreso de la spec 005; el resto de la API, las fotos de uploads y las rutas de datos responden 401 con «No autorizado». Manual: repetir sin sesión. Verificado en local (T2): manifest/icons/SW 200 sin sesión; API, logout y uploads 401 «No autorizado». |
| RF-11 | Manual en localhost y Android real: con contraseña configurada, abrir la app instalada en `/` muestra el ingreso de la spec 005 y no muestra datos hasta ingresar; sin contraseña, abre directo en Inicio. Test: el comportamiento con y sin contraseña es el mismo que en el navegador. Verificado en local (T2) en localhost con y sin contraseña; comportamiento de la app instalada en Android pendiente. |
| RF-12 | Manual en localhost con Chrome DevTools (Application → Manifest y Service Workers; Lighthouse solo como complemento): manifest válido (nombre, idioma, íconos con propósito `any`, colores, visualización, inicio y alcance), service worker activo y controlando la página, íconos accesibles y sin errores de instalabilidad. Manual pendiente en Android real contra la dirección HTTPS, después de subir o copiar los archivos nuevos a PythonAnywhere y recargar. Verificado en local (T2); Android pendiente. |
| RF-13 | Manual en Android real (pendiente): app instalada en `standalone` abierta en la raíz, con ícono y nombre «Taller», sin barra del navegador. **Pendiente; no verificado en local.** |
| RF-14 | Test de contrato de la interfaz: no hay botón «Instalar», push ni flujos de tienda ni de uso sin conexión; Manual: la instalación solo aparece por el flujo de Chrome. Verificado en local (T2): sin botón «Instalar» en 390 px; sin push ni offline. |
| RF-15 | Manual: abrir la app por una dirección HTTP común en Android y comprobar que Chrome no ofrece instalar; la app carga en el navegador y el ingreso y la sesión dependen de la spec 005 (en producción la cookie Secure exige HTTPS); la falta de instalación no es un fallo de la app. En local (T2) por HTTP común sin localhost (`http://192.168.100.20:5000`): `isSecureContext=false`, sin service worker ni cachés, ingreso y app funcionan; Android pendiente, no marcado. |
| RNF-1 | Manual a 390 px en Chrome DevTools y en Android real: sin desplazamiento de costado y todos los textos en español, incluida la pantalla de ingreso de la app instalada. Verificado en local (T2) a 390 px (ingreso, Inicio, Marcas, carpeta, ficha, sin contraseña y HTTP común): sin scroll horizontal (`scrollWidth` 390) y textos en español; Android pendiente. |
| RNF-2 | Manual con Chrome DevTools (Application → Manifest y Service Workers; Lighthouse solo como complemento) en localhost: manifest válido (nombre, idioma, íconos con propósito `any`), íconos accesibles, colores, `standalone`, inicio y alcance `/`, service worker activo y controlando la página y sin errores de instalabilidad. Verificado en local (T2): manifest válido parseado, íconos 200 (`application/manifest+json`, `image/png`), SW activo/controlando. |
| RNF-3 | Test de contrato: el service worker no usa Cache Storage ni `caches`, su manejador de fetch no cachea y deja pasar todo a la red sin alterar peticiones ni respuestas, y no guarda respuestas de la API ni fotos; Manual en Chrome DevTools: revisar que Cache Storage esté vacío y que no haya respuestas de API ni fotos en caché tras usar la app y recargar. Verificado en local (T2): `caches.keys()` vacío y API/uploads con `Cache-Control: no-store`. |
| RNF-4 | Test de regresión de las specs 001 a 005 y revisión de que no se agregan dependencias de frontend ni paso de build; `pytest` en verde. Verificado en T2: `pytest` 863 en verde, `node --check` sin errores, sin dependencias nuevas ni build. |
| RNF-5 | Test: los íconos son PNG livianos (hasta 20 KB cada uno) de 192 y 512 accesibles sin sesión; Manual: reemplazarlos por otros del mismo nombre y tamaño sin tocar el manifest. Verificado en local (T2): 451 y 1530 bytes, reemplazo temporal mismo nombre/tamaño válido sin tocar el manifest; restaurado. |
| RNF-6 | Test de contrato de rutas: sin sesión solo son públicos los estáticos del frontend, el estado público de acceso (`password_required`), la operación de ingreso, el manifest, los íconos y el service worker; el resto de la API, uploads y datos responden 401 «No autorizado». Verificado en local (T2) sin sesión con contraseña. |

## Decisiones tomadas

- **PWA instalable llamada «Taller»:** el manifest usa nombre «Taller», nombre corto «Taller», idioma español (`es` o prefijo `es-*`), `id` estable `/` opcional, íconos de 192 y 512 píxeles con propósito `any`, color de tema `#9A3B5A`, color de fondo `#FBF7F2`, visualización `standalone`, inicio en la raíz (`/`) y alcance en la raíz. Es el nombre corto y claro que se ve en la pantalla de inicio del celular y coincide con el color de acento de la app (RF-1, RF-2, RF-13).
- **Service worker mínimo, sin caché:** el service worker existe solo para que Chrome considere la app instalable. Tiene un manejador de fetch explícito que no cachea y deja pasar toda petición a la red sin alterar la petición ni la respuesta (no responde por su cuenta); no usa Cache Storage ni `caches`, no cachea la API ni las fotos y no guarda la app. Las peticiones a la API, fotos y pantallas pasan con sus cookies y respuestas intactas (la renovación de la spec 005 sigue igual); solo la carga del archivo del service worker, al ser ruta pública, no renueva la sesión. No se pide uso sin conexión ni caché de la app; así se mantiene la protección de la spec 005 y se cumple RF-21 (RF-7, RF-9, RF-14; RNF-3).
- **Manifest, íconos y service worker públicos sin sesión:** el navegador los pide sin sesión para instalar la app; son públicos igual que los archivos estáticos del frontend, el estado público de acceso (`password_required`) y la operación de ingreso, y no dan acceso a datos. El resto de la API, las fotos de uploads y los datos siguen respondiendo 401 sin sesión (RF-10; RNF-6).
- **Íconos simples y reemplazables:** los genera el implementer como una imagen simple con fondo `#9A3B5A` y una «T» blanca simple que forma parte del ícono generado. Deben existir como PNG de 192 × 192 y 512 × 512 píxeles, de hasta 20 KB cada uno, con propósito `any` y se pueden reemplazar después sin tocar el manifest si se conservan nombres y tamaños (RF-2, RF-4; RNF-5).
- **Instalación por el flujo de Chrome, sin botón propio:** no se agrega un botón «Instalar» ni avisos propios; se usa el flujo del navegador. Chrome en Android instala una PWA cuando la app se sirve por HTTPS válido y en escritorio local con localhost. La app ya está desplegada en `https://iaracuelli.pythonanywhere.com` con HTTPS válido. En local se verifica el manifest, el service worker y la instalabilidad con Chrome DevTools (Application → Manifest y Service Workers); Lighthouse se usa solo como complemento porque ya no tiene categoría PWA. En local no se ven el nombre ni el ícono instalados: eso se verifica en un Android real, después de subir o copiar los archivos nuevos a PythonAnywhere y recargar la app (el plan y la tarea lo detallan). (RF-12, RF-15).
- **Sin botón, notificaciones ni tienda:** no hay notificaciones push, no se publica en tiendas de apps y no hay modo sin conexión; el alcance es solo la instalación desde Chrome (RF-14).
- **Referencias actualizadas:** en la spec 005 se actualiza la referencia a RF-21 (de diferido a esta spec 006, RF-7, RF-9 y RNF-3) y en el README se nombra la spec 006 como «PWA instalable», sin cambiar requisitos ni funcionalidades.
