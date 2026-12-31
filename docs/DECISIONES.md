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
- Elegimos, y por qué: separarlo. El simulador, las pruebas y WhatsApp usan el mismo motor. Las consultas de cliente no leen costos ni cantidades, en lugar de ocultarlos al final.
- Qué perdemos con esta elección: una capa más para explicar.
