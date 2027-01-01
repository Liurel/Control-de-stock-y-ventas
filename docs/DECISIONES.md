# Decisiones técnicas

Una entrada por decisión. Las más interesantes pasan al README.

## Formato

**AAAA-MM-DD: título**
- Problema:
- Opciones:
- Elegimos, y por qué:
- Qué perdemos con esta elección:

## Decisiones

**2026-12-31: la aplicación corre en la computadora del comercio**
- Problema: dónde funciona el sistema y dónde quedan los datos.
- Opciones: publicarlo en un servicio en la nube o correrlo local con Docker Compose.
- Elegimos, y por qué: local. Escucha en `localhost`, arranca con Docker Desktop y no depende de un servicio pago.
- Qué perdemos con esta elección: no hay un enlace público para probarlo (lo reemplaza el video), el chatbot no responde con la computadora apagada y las copias de seguridad son responsabilidad nuestra.

**2026-12-31: guardar precio de compra y de venta en cada renglón**
- Problema: si las métricas usan el precio actual del producto, cambian las ganancias de meses anteriores.
- Opciones: leer el precio del producto, guardar un historial de precios o copiar los dos precios en el renglón.
- Elegimos, y por qué: copiarlos. La venta queda completa por sí sola y la consulta es simple.
- Qué perdemos con esta elección: se repiten datos a propósito.

**2026-12-31: API oficial de WhatsApp**
- Problema: conectar el chatbot con WhatsApp.
- Opciones: Cloud API de Meta o bibliotecas que automatizan WhatsApp Web.
- Elegimos, y por qué: Cloud API con número de prueba. Automatizar WhatsApp Web puede hacer que bloqueen el número.
- Qué perdemos con esta elección: hay que crear una cuenta de desarrollador, tener una dirección HTTPS y controlar costos. Versión, precios y límites se leen en la documentación de Meta en el paso 10.

**2026-12-31: servicio separado para el webhook**
- Problema: Meta necesita una dirección pública, pero el panel y la API no pueden quedar expuestos.
- Opciones: filtrar rutas en el túnel, filtrarlas en un proxy o levantar otro proceso de Django con una sola ruta.
- Elegimos, y por qué: otro proceso con el mismo código y su propio archivo de rutas. El túnel comparte red solo con ese servicio, así que un filtro mal escrito no puede exponer el resto. También funciona igual con túnel temporal o con nombre.
- Qué perdemos con esta elección: un contenedor más.

**2026-12-31: PostgreSQL como cola de mensajes**
- Problema: el webhook tiene que responder rápido y no perder mensajes si se reinicia.
- Opciones: procesar en el momento, Celery con Redis o una tabla con un proceso que la recorre.
- Elegimos, y por qué: la tabla `message`. El volumen es bajo, no suma servicios y el identificador único evita procesar repetidos.
- Qué perdemos con esta elección: el proceso consulta la base cada tanto, y los reintentos los escribimos nosotros.

**2026-12-31: motor del chatbot separado de WhatsApp**
- Problema: probar sin cuenta de Meta y poder sumar IA más adelante.
- Opciones: responder dentro del webhook o separar el motor, que recibe texto y rol y devuelve texto.
- Elegimos, y por qué: separarlo. El simulador, las pruebas y WhatsApp usan el mismo motor.
- Qué perdemos con esta elección: una capa más para explicar.

**2026-12-31: usar el último precio de compra**
- Problema: qué costo tiene un producto cuando entra mercadería a otro precio.
- Opciones: último precio, promedio ponderado o costo por lote.
- Elegimos, y por qué: el último. Es simple y muestra cuánto cuesta reponer hoy.
- Qué perdemos con esta elección: si queda stock comprado a otro precio, la ganancia no es exacta. Se retoma después del paso 12.

**2026-12-31: chatbot solo para el dueño**
- Problema: quién puede usarlo y dónde se administra ese permiso.
- Opciones: atender también a clientes, números fijos en `.env` o números administrados desde la aplicación.
- Elegimos, y por qué: solo números autorizados desde Opciones. Se cambian sin reiniciar, y un desconocido no recibe ninguna respuesta.
- Qué perdemos con esta elección: los clientes no pueden consultar por WhatsApp. Con el número de prueba, Meta también exige verificar cada destinatario en su panel y admite hasta cinco.

**2026-12-31: eliminar oculta, no borra**
- Problema: hay que poder eliminar ventas canceladas, productos y clientes, pero borrar filas dejaría movimientos de stock sin explicación y rompería métricas viejas.
- Opciones: borrar todo, impedir el borrado u ocultarlo.
- Elegimos, y por qué: pedir confirmación y ocultarlo. Desaparece del uso diario y la historia queda intacta. Al eliminar una venta, además, vuelve el stock y deja de sumar en las métricas.
- Qué perdemos con esta elección: los datos siguen en la base.

**2026-12-31: ícono que abre el navegador en modo aplicación**
- Problema: abrir el sistema desde el escritorio, sin terminal.
- Opciones: Electron o un acceso directo que abre Edge o Chrome en una ventana propia.
- Elegimos, y por qué: el acceso directo. Se ve como un programa y no agrega otra aplicación para mantener.
- Qué perdemos con esta elección: depende de tener uno de esos navegadores, y Docker tarda en arrancar después de iniciar sesión.

**2026-12-31: túnel temporal que se registra solo**
- Problema: el chatbot tiene que volver después de cada reinicio, pero el túnel gratuito cambia de dirección cada vez.
- Opciones: comprar un dominio y usar un túnel con nombre, o registrar la dirección nueva en Meta por API en cada arranque.
- Elegimos, y por qué: registrarla en cada arranque, porque no tiene costo. Se comprueba en el paso 10; si falla, se pasa al dominio.
- Qué perdemos con esta elección: Cloudflare ofrece el túnel temporal para pruebas y desarrollo, sin garantía de funcionamiento.

**2026-12-31: porcentaje de ganancia sobre el precio de compra**
- Problema: la misma ganancia da porcentajes distintos según contra qué se compare.
- Opciones: dividir por el precio de venta (margen) o por el de compra (recargo).
- Elegimos, y por qué: por el de compra, que es como lo piensa el dueño: de 200 a 250 se gana 50, un 25 %.
- Qué perdemos con esta elección: no es el margen que usan otros informes, así que en pantalla se aclara "sobre el costo".

**2026-12-31: gunicorn también para desarrollar**
- Problema: al reabrir Docker Desktop, la aplicación puede arrancar antes que la base.
- Opciones: `runserver`, que consulta la base al iniciar, o gunicorn, que no la consulta.
- Elegimos, y por qué: gunicorn con `--reload`. Arranca aunque la base tarde y se usa lo mismo para desarrollar que a diario.
- Qué perdemos con esta elección: no sirve solo los archivos estáticos del administrador; se resuelve cuando se agregue.

**2026-12-31: Docker Compose también en las pruebas automáticas**
- Problema: que GitHub Actions pruebe lo mismo que se usa en la computadora.
- Opciones: instalar Python en el ejecutor y declarar PostgreSQL como servicio del flujo, o usar `compose.yaml`.
- Elegimos, y por qué: `compose.yaml`. Las versiones de Python y PostgreSQL se escriben una sola vez y también se prueba que la imagen se construya desde cero.
- Qué perdemos con esta elección: construir la imagen en cada ejecución es más lento.

**2026-12-31: imagen de Python basada en Alpine**
- Problema: el análisis de la imagen de la API marcaba 250 avisos en paquetes del sistema que no usamos.
- Opciones: seguir con `slim` (Debian) o pasar a `alpine`.
- Elegimos, y por qué: Alpine con `apk upgrade`. Trae menos paquetes: quedaron 30 avisos, ninguno crítico, y la imagen pasó de 315 a 214 MB.
- Qué perdemos con esta elección: usa otra biblioteca de C (musl), así que una dependencia sin versión compilada para Alpine habría que compilarla.

**2026-12-31: sesión con cookie en vez de JWT**
- Problema: cómo recuerda la API quién inició sesión.
- Opciones: sesión guardada en la base con una cookie, o un token JWT guardado en el navegador.
- Elegimos, y por qué: la sesión. JavaScript no puede leer la cookie, y al salir o desactivar a alguien el acceso se corta en el momento.
- Qué perdemos con esta elección: hay que proteger los formularios con CSRF, y cada pedido consulta la sesión en la base.

**2026-12-31: usuario propio sin el administrador de Django**
- Problema: hacen falta email y dos roles, no los grupos ni permisos finos de Django.
- Opciones: `AbstractUser`, que trae campos y grupos que no usamos, o `AbstractBaseUser` con los campos justos.
- Elegimos, y por qué: `AbstractBaseUser`. La tabla queda como en el plan y no hay un panel extra para proteger.
- Qué perdemos con esta elección: si más adelante se quiere el administrador, hay que agregar esos campos con una migración.

**2026-12-31: el stock se guarda y además tiene historial**
- Problema: saber cuánto hay ahora y por qué.
- Opciones: calcular el stock sumando movimientos cada vez, guardar solo el número o guardar las dos cosas.
- Elegimos, y por qué: las dos, en la misma transacción. Leer el stock es rápido, la base impide que sea negativo y el historial explica cada cambio.
- Qué perdemos con esta elección: el dato está repetido. Por eso el stock solo cambia en `catalog/services.py`, y las pruebas comprueban que la suma coincida.

**2026-12-31: una respuesta distinta para cada rol**
- Problema: `seller` nunca puede recibir costos ni ganancias.
- Opciones: ocultarlos en la pantalla, borrar campos de la respuesta o tener dos serializadores.
- Elegimos, y por qué: dos serializadores. El de `seller` enumera lo permitido, así que un campo nuevo queda oculto salvo que alguien lo agregue ahí.
- Qué perdemos con esta elección: hay dos clases para mantener.

**2026-12-31: bloquear las filas en vez de reintentar**
- Problema: dos ventas a la vez de la última unidad.
- Opciones: bloquear el producto mientras dura la venta, o guardar una versión y reintentar si cambió.
- Elegimos, y por qué: bloquear con `select_for_update`, siempre ordenando por `id` para evitar interbloqueos. La segunda venta espera un instante y recibe un error claro.
- Qué perdemos con esta elección: las ventas del mismo producto pasan de a una. En un comercio chico no se nota.

**2026-12-31: `seller` ve solo nombre y teléfono del cliente**
- Problema: para vender hay que elegir un cliente, pero sus datos y compras son del dueño.
- Opciones: mostrarle la ficha completa, solo el nombre o nombre y teléfono.
- Elegimos, y por qué: nombre y teléfono, que alcanza para distinguir a dos personas con el mismo nombre.
- Qué perdemos con esta elección: si `seller` se equivoca al cargar un cliente, lo tiene que corregir el dueño.

**2026-12-31: las métricas se calculan en el momento**
- Problema: mostrar totales por período y por grupo.
- Opciones: guardar totales ya calculados o sumar los renglones en cada consulta.
- Elegimos, y por qué: sumar en PostgreSQL en cada consulta. No hay totales que se desactualicen al eliminar una venta, y el volumen de un comercio chico lo permite.
- Qué perdemos con esta elección: con muchísimas ventas sería más lento; ahí convendría agregar un índice por fecha o totales guardados.

**2026-12-31: el dinero viaja como texto en el JSON**
- Problema: Django REST Framework convierte los `Decimal` sueltos en `float`.
- Opciones: aceptarlo, convertir cada respuesta a mano o cambiar el conversor de toda la API.
- Elegimos, y por qué: cambiar el conversor. Una respuesta nueva no puede perder exactitud por un olvido.
- Qué perdemos con esta elección: el frontend tiene que convertir el texto para mostrarlo o graficarlo.
