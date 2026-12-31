# Aprendizaje

Preguntas de entrevista sobre este proyecto, con respuestas que Uriel pueda decir sin leer.

## Pendientes

Paso 0:

1. ¿Por qué cada renglón de venta guarda el precio de compra y el de venta, si ya están en el producto?
2. ¿Por qué eliminar una venta no borra la fila de la base?
3. ¿Por qué el webhook corre en un servicio separado del resto de la API?

Paso 2:

1. ¿Por qué hicimos una ejecución que falla a propósito, si las pruebas ya daban verde?
2. ¿Por qué el flujo genera sus propias claves en vez de usar las de tu `.env`?
3. ¿Por qué las pruebas corren contra PostgreSQL y no contra SQLite, que es más rápido?

## Respondidas

Paso 1:

**¿Por qué la ruta de salud consulta la base en vez de responder siempre "ok"?**

Para verificar que la aplicación realmente puede procesar peticiones, y no solo ver si el servidor está encendido. Si la base no responde, devuelve 503 en vez de 200, así quien consulta la ruta detecta la falla por el código de estado.

**¿Por qué PostgreSQL no publica ningún puerto y la API publica solo en `127.0.0.1`?**

PostgreSQL no publica ningún puerto porque solo mi backend necesita leer y escribir en la base, y las comunicaciones internas no salen al host: van por la red de Docker. La API publica en `127.0.0.1` para que solo respondan pedidos hechos desde esta misma computadora, no desde otros equipos de la red. Eso limita desde dónde se entra, no qué se puede hacer: quién puede consultar o editar lo deciden el inicio de sesión y los permisos.

**¿Por qué todavía no se corrieron las migraciones de usuarios de Django?**

Porque se debe definir y registrar el modelo de usuario propio (`AUTH_USER_MODEL`) antes de ejecutar la primera migración, que crea las tablas de autenticación, el historial de administración y las relaciones con usuarios. Si se cambia después, esas claves foráneas ya apuntan a la tabla `auth_user` original y hay que corregir la base y las migraciones a mano.
