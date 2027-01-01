# Aprendizaje

Preguntas de entrevista sobre este proyecto, con respuestas que Uriel pueda decir sin leer.

## Pendientes

Paso 0:

1. ¿Por qué cada renglón de venta guarda el precio de compra y el de venta, si ya están en el producto?
2. ¿Por qué eliminar una venta no borra la fila de la base?
3. ¿Por qué el webhook corre en un servicio separado del resto de la API?

Paso 2:

1. ¿Por qué el flujo genera sus propias claves en vez de usar las de tu `.env`?
2. ¿Por qué las pruebas corren contra PostgreSQL y no contra SQLite, que es más rápido?

Paso 4:

1. ¿Por qué `seller` tiene su propio serializador en vez de ocultar el costo en la pantalla?

Paso 5:

1. ¿Cómo garantizamos que eliminar dos veces la misma venta devuelva el stock una sola vez?

Paso 6:

1. ¿Por qué el dinero no se maneja con `float`?

## Respondidas

Paso 1:

**¿Por qué la ruta de salud consulta la base en vez de responder siempre "ok"?**

Para verificar que la aplicación realmente puede procesar peticiones, y no solo ver si el servidor está encendido. Si la base no responde, devuelve 503 en vez de 200, así quien consulta la ruta detecta la falla por el código de estado.

**¿Por qué PostgreSQL no publica ningún puerto y la API publica solo en `127.0.0.1`?**

PostgreSQL no publica ningún puerto porque solo mi backend necesita leer y escribir en la base, y las comunicaciones internas no salen al host: van por la red de Docker. La API publica en `127.0.0.1` para que solo respondan pedidos hechos desde esta misma computadora, no desde otros equipos de la red. Eso limita desde dónde se entra, no qué se puede hacer: quién puede consultar o editar lo deciden el inicio de sesión y los permisos.

**¿Por qué todavía no se corrieron las migraciones de usuarios de Django?**

Porque se debe definir y registrar el modelo de usuario propio (`AUTH_USER_MODEL`) antes de ejecutar la primera migración, que crea las tablas de autenticación, el historial de administración y las relaciones con usuarios. Si se cambia después, esas claves foráneas ya apuntan a la tabla `auth_user` original y hay que corregir la base y las migraciones a mano.

Paso 2:

**¿Por qué hicimos una ejecución que falla a propósito, si las pruebas ya daban verde?**

Para verificar que el verde no sea un falso negativo, es decir, que el flujo no apruebe cuando hay un error. También permite comprobar que, si algo falla en el futuro, el informe muestre información clara y útil para diagnosticar el problema rápido.

Paso 3:

**¿Qué diferencia hay entre responder 401 y 403, y cuándo devuelve cada uno esta API?**

401 indica que no estás autenticado y 403 significa que estás autenticado pero no tenés permisos para esa acción. En esta API, pedir la lista de usuarios sin sesión da 401 y pedirla como `seller` da 403. También da 403 un pedido sin el token CSRF, aunque ahí el problema no es el rol: se distingue por `code`.

**¿Por qué usamos una sesión con cookie en vez de guardar un JWT en el navegador?**

Porque da revocación inmediata, menos exposición ante XSS y simplicidad operativa. Con una sesión en el servidor, si borrás el registro se corta el acceso en el momento; con un JWT, el token sigue siendo válido hasta que vence, salvo que se agregue una lista de tokens anulados. La cookie es `HttpOnly`: un script malicioso no puede leerla ni llevársela, aunque sí podría hacer pedidos mientras la página está abierta. El costo es que hay que protegerse de CSRF y consultar la sesión en la base en cada pedido.

**¿Por qué el inicio de sesión fallido responde siempre lo mismo, sin decir si el email existe?**

Para evitar la enumeración de usuarios: que un atacante descubra qué correos están registrados en mi aplicación. Con esa lista podría probar contraseñas filtradas de otros sitios o mandar correos engañosos. Por eso responden igual un email inexistente, una contraseña incorrecta y un usuario desactivado, y además hay un límite de intentos por minuto.

Paso 4:

**¿Qué puede pasar si dos ingresos del mismo producto se cargan a la vez y no bloqueamos la fila?**

Se genera una condición de carrera que suele terminar en una actualización perdida: el stock final puede quedar menor que el real porque una escritura pisa a la otra. Por ejemplo, con stock 10, dos ingresos de 5 leen 10 y los dos guardan 15, cuando tendría que quedar 20. Con `select_for_update`, el segundo espera a que termine el primero, lee 15 y guarda 20.

**Si `services.py` ya controla que el stock no quede negativo, ¿para qué sirve la restricción `CHECK` en la base?**

Sirve como última línea de defensa para que el dato nunca quede inválido. El control del código da un mensaje claro al usuario, pero solo actúa si se pasa por ahí; la base lo impide siempre, aunque haya un error en el código, un script o alguien que entre directo con SQL.

Paso 5:

**Dos personas venden a la vez la última unidad. ¿Qué hace el sistema, paso a paso?**

El sistema serializa las dos transacciones sobre la misma fila del producto: una completa la venta y deja el stock en 0, y la otra se rechaza sin descontar ni dejar registros a medias. Paso a paso: la primera bloquea la fila con `select_for_update`; la segunda espera; la primera guarda y libera el bloqueo; la segunda lee stock 0, recibe el error `insufficient_stock` (409) y su transacción se deshace.

**¿Por qué bloqueamos los productos siempre ordenados por `id`?**

Para evitar interbloqueos cuando varias transacciones modifican varios de los mismos productos al mismo tiempo en distinto orden. Por ejemplo, una venta bloquea A y espera B mientras otra bloqueó B y espera A: ninguna puede terminar. Si las dos piden siempre primero A, la segunda espera al principio y no se cruzan.

Paso 6:

**Una venta se hizo el 30/11 a las 23:59 en Argentina y la base la guarda como 1/12. ¿En qué mes cuenta y cómo lo resolvemos?**

Cuenta en noviembre, aunque en la base esté guardada como 1/12 02:59 en UTC. Guardar en UTC es correcto porque representa el instante exacto; el error aparece cuando agrupás o filtrás por mes usando la fecha UTC cruda en vez del día calendario local. Lo resolvemos convirtiendo la medianoche argentina a UTC para filtrar (noviembre termina el 1/12 a las 03:00 UTC) y agrupando con la zona horaria de Argentina.

**¿Por qué el porcentaje de ganancia del mes no es el promedio de los porcentajes de cada venta?**

Porque cada venta mueve un monto distinto de dinero. Promediar porcentajes le da el mismo peso a una venta chica que a una grande y distorsiona cuánto se ganó en realidad. Por eso se divide la ganancia total por el costo total. Por ejemplo, una venta con costo 10 y ganancia 10 (100 %) y otra con costo 1000 y ganancia 100 (10 %) promedian 55 %, pero en realidad se ganaron 110 sobre 1010: 10,9 %.
