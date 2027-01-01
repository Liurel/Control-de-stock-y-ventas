# Plan de control-stock

Cada paso es una rama y un pull request. Se da por terminado cuando se cumple lo que dice "Listo cuando".
La aplicación tiene que servir completa desde el paso 8, aunque WhatsApp todavía no esté conectado.

## Cómo se usa

1. Al iniciar sesión en Windows arrancan solos Docker Desktop, la aplicación y el chatbot.
2. El ícono del escritorio abre la aplicación en su propia ventana. Cerrar la ventana no apaga el chatbot.
3. Con la computadora apagada o suspendida, el chatbot no responde.

### Vistas

- **Productos:** tabla con nombre, etiquetas, precio de compra, precio de venta, ganancia en pesos y en porcentaje, y stock. Permite agregar, editar, eliminar, buscar, filtrar por etiqueta, cargar mercadería y ajustar stock.
- **Clientes:** nombre, teléfono, dirección y cantidad de compras. Al abrir uno se ven sus compras y los productos que llevó.
- **Métricas:** selector de día, semana, mes, año o rango. Muestra ventas, ganancias, evolución y gráficos por cliente, etiqueta y producto, y la lista de ventas del período, desde donde se eliminan.

"Nueva venta" es un botón siempre visible, no una cuarta vista. Al crearla se puede elegir un cliente, cargar uno nuevo o dejarla sin cliente. "Opciones" tiene modo claro u oscuro, etiquetas y números autorizados del chatbot.

"Eliminar venta" sirve para cancelaciones y reembolsos. Pide confirmación; al aceptar, la venta sale de las listas, del cliente y de las métricas, y el stock vuelve.

### Etiquetas

El dueño crea las etiquetas dentro de tres tipos fijos: **A, tipo de producto** (Sábanas), **B, características** (180 hilos) y **C, color** (Azul).

## Pasos

- [x] **0. GitHub y documentos.** Conectar la carpeta con el repositorio y actualizar plan, reglas, decisiones y modelo de datos.
  Listo cuando: los documentos están en `main`, sin reescribir la historia ni subir ningún `.env`.
- [x] **1. Entorno local.** Docker Compose con PostgreSQL, proyecto Django, `.env.example` y la ruta `/api/health/`.
  Listo cuando: `docker compose up -d` responde en `localhost`, la ruta comprueba la conexión con la base, pasa una prueba y los contenedores vuelven solos al reabrir Docker Desktop.
- [x] **2. Pruebas automáticas.** GitHub Actions corre estilo y pruebas con PostgreSQL en cada pull request y en `main`.
  Listo cuando: hay una ejecución en verde y una rota a propósito que falla.
- [x] **3. Usuarios y roles.** Modelo de usuario propio, inicio y cierre de sesión, permisos `owner` y `seller`.
  Listo cuando: las pruebas muestran que una ruta de dueño rechaza a `seller` y a quien no inició sesión.
- [x] **4. Productos y stock.** Productos, etiquetas de tres tipos, ganancia, productos por reponer, ingresos de mercadería y ajustes con motivo.
  Listo cuando: cada cambio de stock deja un movimiento; un ingreso actualiza el precio de compra; solo `owner` ajusta stock; vender por debajo del costo avisa sin bloquear; y una prueba comprueba que `seller` no recibe precio de compra ni ganancia en ninguna respuesta.
- [x] **5. Clientes y ventas.** Clientes, venta con varios productos y cliente opcional, eliminación de ventas y prueba de venta simultánea.
  Listo cuando: si un producto no alcanza no se guarda nada; eliminar dos veces la misma venta devuelve el stock una sola vez; las compras de un cliente no cuentan las eliminadas; y con dos ventas a la vez de la última unidad una se registra, la otra recibe un error claro y la prueba falla si se quita el bloqueo.
- [x] **6. Métricas.** Día, semana, mes, año y rango, con comparación, evolución y agrupación por cliente, etiqueta y producto.
  Listo cuando: los totales coinciden con un caso calculado a mano que incluye una venta eliminada, un cambio de precio, un producto con dos etiquetas y ventas cerca de la medianoche argentina.
- [ ] **7. Base visual, productos y opciones.** React con TypeScript, ingreso, rutas protegidas, modo claro y oscuro, vista Productos y etiquetas.
  Listo cuando: Uriel aprobó un boceto antes de programar, y se puede cargar un producto y su mercadería con teclado y en una pantalla de celular, en los dos modos y con estados de carga y error.
- [ ] **8. Ventas, clientes y métricas.** Botón de nueva venta, vista Clientes y vista Métricas con gráficos.
  Listo cuando: se completa una jornada entera (ingreso, venta a un cliente, eliminación y métricas) sin tocar la API a mano, y eliminar una venta pide confirmación.
- [ ] **9. Motor del chatbot.** Menú y palabras clave, números autorizados desde Opciones, cola en PostgreSQL, cliente falso y simulador de conversación.
  Listo cuando: el simulador recorre todas las consultas sin cuenta de Meta, y las pruebas muestran que un número no autorizado no recibe respuesta y que quitarlo de Opciones tiene efecto en el mensaje siguiente.
- [ ] **10. WhatsApp real y túnel.** Leer la documentación vigente de Meta, webhook, cliente real y Cloudflare Tunnel.
  Listo cuando: un teléfono autorizado recibe respuesta también después de reiniciar la computadora, y las pruebas cubren firma inválida, mensaje repetido, varios mensajes en un envío, mensaje viejo, límite por número, tope mensual y que por el túnel solo responda el webhook.
- [ ] **11. Uso diario.** Arranque con Windows, ícono del escritorio, copia de seguridad, restauración y guía.
  Listo cuando: después de reiniciar, la aplicación abre desde el ícono sin usar la terminal, y una copia se restaura en una base vacía con los mismos datos, siguiendo solo la guía.
- [ ] **12. README final.** Capturas, diagrama de la base y video corto con datos ficticios.
  Listo cuando: se levanta el proyecto en una carpeta nueva siguiendo solo el README.

## Definiciones de las métricas

- **Facturación:** suma de cantidad × precio de venta de los renglones de ventas no eliminadas.
- **Ganancia bruta:** facturación menos cantidad × precio de compra guardado en cada renglón. No descuenta roturas ni pérdidas.
- **Porcentaje de ganancia:** ganancia ÷ precio de compra. Comprar a $200 y vender a $250 da "$50 - 25 %". Por período se divide la ganancia total por el costo total de lo vendido. Si el costo es cero, no se muestra.
- **Ticket promedio:** facturación ÷ cantidad de ventas.
- **Fecha:** cuenta la fecha de la venta en `America/Argentina/Buenos_Aires`. Eliminar una venta la quita del período en que se hizo.
- **Período anterior:** si el actual está en curso, se compara con el mismo tramo del anterior (del 1 al 10 contra del 1 al 10). El día de hoy se compara con ayer hasta la misma hora. Un rango libre se compara con la misma cantidad de días inmediatamente anteriores.
- **Por cliente:** las ventas sin cliente se agrupan como "Sin identificar".
- **Por etiqueta:** se elige un tipo (A, B o C) y se usan las etiquetas actuales del producto. Si tiene dos del mismo tipo, suma en ambas; por eso se muestra en barras y no como partes de un total.

## Modelo de datos

Las migraciones se escriben en cada paso.

| Tabla | Campos principales | Reglas |
| --- | --- | --- |
| `user` | email, name, role, is_active | `email` único; rol `owner` o `seller` |
| `tag` (etiqueta) | type, name | tipo `product_type`, `feature` o `color`; `name` único dentro de cada tipo; la crea el dueño |
| `product` | sku, name, tags, purchase_price, sale_price, stock, min_stock, is_active | `sku` opcional y único; varias etiquetas; stock en unidades enteras; precios, stock y mínimo no negativos (`CHECK`) |
| `stock_entry` (ingreso) | product, quantity, purchase_price, user, created_at | cantidad mayor que cero; un producto por ingreso; actualiza el precio de compra del producto |
| `customer` (cliente) | name, phone, address, is_active | solo `name` es obligatorio |
| `sale` (venta) | seller, customer, status, total, created_at, voided_at, voided_by | cliente opcional; estado `completed` o `voided` (eliminada); la fila se conserva |
| `sale_item` (renglón) | sale, product, quantity, sale_price, purchase_price | copia los dos precios del momento |
| `stock_movement` (movimiento) | product, quantity, reason, note, entry, sale, user, created_at | cantidad con signo; motivo `initial`, `entry`, `sale`, `void`, `damage`, `loss` o `count`; no se edita |
| `authorized_phone` | phone, name, is_active, last_message_at | `phone` único; se administra desde Opciones |
| `message` | authorized_phone, direction, whatsapp_id, text, status, attempts, sent_at, received_at, processed_at | `whatsapp_id` único; vacío hasta que Meta acepta una respuesta |

- El stock con el que se crea un producto genera un movimiento `initial`. Después solo cambia por ingreso, venta, eliminación de una venta o ajuste: la suma de los movimientos siempre tiene que dar `product.stock`.
- En un ajuste por conteo se escribe la cantidad contada y el sistema calcula la diferencia.
- Eliminar una venta la marca `voided` y devuelve el stock con un movimiento `void`. Deja de verse en la aplicación, pero la fila queda en la base para que los movimientos tengan explicación. Si lo devuelto está roto, se carga además un ajuste.
- Eliminar un producto o un cliente también pide confirmación. Lo oculta de las listas, las ventas y el chatbot, pero conserva el historial. Se puede recuperar.
- La cantidad de compras y los productos de un cliente se calculan desde las ventas; no se guardan aparte.
- `message` es también la cola: el proceso aparte toma los mensajes `pending` con `select_for_update(skip_locked=True)`. Las respuestas del mes se cuentan desde ahí.
- No hay tabla `conversation`: cada consulta se responde sola y los mensajes se agrupan por número autorizado.
- De un número no autorizado no se guarda el texto ni se responde. El teléfono se enmascara en los registros.
- El texto de los mensajes se vacía después de un plazo configurable.

## Ideas para después

- Costo promedio o por lote, para medir la ganancia que se distorsiona al usar el último precio de compra.
- Descontar roturas y pérdidas de la ganancia.
- Importar productos por CSV, comprobante en PDF, varios depósitos, consultas de clientes por WhatsApp e IA en el chatbot limitada a temas del comercio.

No empezar antes del paso 12.
