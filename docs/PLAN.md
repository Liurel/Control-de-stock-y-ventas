# Plan de control-stock

Cada paso es una rama y un pull request. Se da por terminado cuando se cumple lo que dice "Listo cuando".
La aplicación tiene que servir completa desde el paso 8, aunque WhatsApp todavía no esté conectado.

## Pasos

- [ ] **0. GitHub y documentos.** Conectar la carpeta con el repositorio y actualizar plan, reglas, decisiones y modelo de datos.
  Listo cuando: los documentos están en `main` mediante un pull request, sin reescribir la historia ni subir ningún `.env`.
- [ ] **1. Entorno local.** Docker Compose con PostgreSQL, proyecto Django, `.env.example` y la ruta `/api/health/`.
  Listo cuando: `docker compose up -d` responde en `localhost`, la ruta comprueba la conexión con la base, pasa una prueba y los contenedores vuelven solos al reabrir Docker Desktop.
- [ ] **2. Pruebas automáticas.** GitHub Actions corre estilo y pruebas con PostgreSQL en cada pull request y en `main`.
  Listo cuando: hay una ejecución en verde y una rota a propósito que falla.
- [ ] **3. Usuarios y roles.** Modelo de usuario propio, inicio y cierre de sesión, permisos `owner` y `seller`.
  Listo cuando: las pruebas muestran que una ruta de dueño rechaza a `seller` y a quien no inició sesión.
- [ ] **4. Productos, precios e ingresos.** Alta, edición, búsqueda, desactivación, margen, productos por reponer e ingresos de mercadería.
  Listo cuando: cada cambio de stock deja un movimiento, vender por debajo del costo avisa sin bloquear y una prueba comprueba que `seller` no recibe precio de compra ni margen en ninguna respuesta.
- [ ] **5. Ventas.** Venta con varios productos, anulación y prueba de venta simultánea.
  Listo cuando: si un producto no alcanza no se guarda nada; anular dos veces devuelve el stock una sola vez; y con dos ventas a la vez de la última unidad una se registra, la otra recibe un error claro y la prueba falla si se quita el bloqueo.
- [ ] **6. Métricas.** Día, semana, mes, año y rango de fechas, con comparación y evolución.
  Listo cuando: los totales coinciden con un caso calculado a mano que incluye una venta anulada, un cambio de precio y ventas cerca de la medianoche argentina.
- [ ] **7. Pantallas de productos y stock.** React con TypeScript, ingreso, rutas protegidas, productos, ingresos y reposición.
  Listo cuando: se puede cargar un producto y su mercadería con teclado y en una pantalla de celular, con estados de carga y error.
- [ ] **8. Pantallas de ventas y métricas.** Carrito, anulación, indicadores y gráfico.
  Listo cuando: se completa una jornada entera (ingreso, venta, anulación y métricas) sin tocar la API a mano.
- [ ] **9. Motor del chatbot.** Menú y palabras clave, cola en PostgreSQL, cliente falso y simulador de conversación.
  Listo cuando: el simulador recorre los casos de cliente y dueño sin cuenta de Meta, y las pruebas muestran que un cliente nunca recibe costos, ganancias, métricas ni cantidades exactas.
- [ ] **10. WhatsApp real y túnel.** Leer la documentación vigente de Meta, webhook, cliente real y Cloudflare Tunnel.
  Listo cuando: un teléfono de prueba recibe respuesta, y las pruebas cubren firma inválida, mensaje repetido, varios mensajes en un envío, mensaje viejo, límite por número, tope mensual y que por el túnel solo responda el webhook.
- [ ] **11. Uso diario.** Arranque, copia de seguridad, restauración y guía.
  Listo cuando: una copia se restaura en una base vacía y los datos coinciden, siguiendo solo la guía.
- [ ] **12. README final.** Capturas, diagrama de la base y video corto con datos ficticios.
  Listo cuando: se levanta el proyecto en una carpeta nueva siguiendo solo el README.

## Definiciones de las métricas

- **Facturación:** suma de cantidad × precio de venta de los renglones no anulados.
- **Ganancia bruta:** facturación menos cantidad × precio de compra guardado en cada renglón.
- **Margen %:** ganancia ÷ precio de venta, tanto por producto como por período. Si el divisor es cero, no se muestra porcentaje.
- **Ticket promedio:** facturación ÷ cantidad de ventas.
- **Fecha:** cuenta la fecha de la venta en `America/Argentina/Buenos_Aires`. Anular una venta la quita del período en que se hizo.
- **Período anterior:** si el actual está en curso, se compara con el mismo tramo del anterior (del 1 al 10 contra del 1 al 10). Un rango libre se compara con la misma cantidad de días inmediatamente anteriores.

## Modelo de datos

Propuesta sujeta a las preguntas abiertas de `docs/ESTADO.md`. Las migraciones se escriben en cada paso.

| Tabla | Campos principales | Reglas |
| --- | --- | --- |
| `user` | email, name, role, is_active | `email` único; rol `owner` o `seller` |
| `category` | name | `name` único |
| `product` | sku, name, category, purchase_price, sale_price, stock, min_stock, is_active | `sku` único; precios, stock y mínimo no negativos (`CHECK`) |
| `stock_entry` (ingreso) | product, quantity, purchase_price, user, created_at | cantidad mayor que cero; un producto por ingreso |
| `sale` (venta) | seller, status, total, created_at, voided_at, voided_by | estado `completed` o `voided`; no se borra |
| `sale_item` (renglón) | sale, product, quantity, sale_price, purchase_price | copia los dos precios del momento |
| `stock_movement` (movimiento) | product, quantity, reason, entry, sale, user, created_at | cantidad con signo; motivo `initial`, `entry`, `sale` o `void`; no se edita |
| `conversation` | phone, state, needs_human, last_message_at | `phone` único |
| `message` | conversation, direction, whatsapp_id, text, status, attempts, sent_at, received_at, processed_at | `whatsapp_id` único; vacío hasta que Meta acepta una respuesta |

- El stock con el que se crea un producto genera un movimiento `initial`. Después no se edita: la suma de los movimientos siempre tiene que dar `product.stock`.
- `message` es también la cola: el proceso aparte toma los mensajes `pending` con `select_for_update(skip_locked=True)`.
- Las respuestas enviadas en el mes se cuentan desde `message`, sin otra tabla.
- El teléfono se guarda completo porque hace falta para responder, y se enmascara en los registros. El texto de los mensajes se vacía después de un plazo configurable.
- Los números del dueño van en `.env`. Se comprueban en cada mensaje; no se guarda "es dueño" en la conversación.

## Ideas para después

Importar productos por CSV, comprobante en PDF, varios depósitos, IA en el chatbot limitada a temas del comercio. No empezar antes del paso 12.
