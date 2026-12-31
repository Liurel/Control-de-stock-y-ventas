# control-stock

Aplicación web local para que el dueño de un comercio chico administre productos, stock, clientes y ventas, vea métricas y consulte su stock por WhatsApp.

Repositorio público: https://github.com/Liurel/Control-de-stock-y-ventas

## Estado y plan

@docs/ESTADO.md

El plan completo está en `docs/PLAN.md`: leelo antes de empezar un paso.

## Tecnologías

- Backend: Python, Django, Django REST Framework, PostgreSQL, pytest.
- Frontend: React con TypeScript estricto y Vite.
- Infraestructura: Docker Compose para usar y desarrollar en `localhost`, y GitHub Actions para las pruebas.
- WhatsApp: Cloud API oficial de Meta y Cloudflare Tunnel. No usar bibliotecas que automatizan WhatsApp Web.

## Estructura prevista

- `backend/`: `accounts` (usuarios y roles), `catalog` (productos, etiquetas, ingresos y movimientos), `sales` (clientes y ventas), `reports` (métricas), `chatbot` (motor, cola, webhook y cliente de WhatsApp).
- `frontend/`: `src/api`, `src/features/<tema>`, `src/components`.
- `docs/`: plan con modelo de datos, estado, decisiones y aprendizaje.

## Reglas del dominio

- El stock nunca queda negativo. Se garantiza con transacción, bloqueo de filas (`select_for_update`) y una restricción `CHECK` en la base.
- Al vender varios productos, bloquearlos siempre ordenados por `id` para evitar interbloqueos.
- Todo cambio de stock genera un movimiento. No se edita el stock a mano: se corrige con un ajuste con motivo (rotura, pérdida o conteo), solo `owner`.
- Se vende por unidades enteras. El precio de compra de un producto es el del último ingreso.
- Un producto puede tener varias etiquetas. Las crea el dueño dentro de tres tipos fijos: tipo de producto, características y color.
- Eliminar un producto o un cliente lo oculta; nunca borra ventas ni movimientos.
- Cada renglón guarda el precio de venta y el de compra del momento. Cambiar un producto no altera ventas ni métricas viejas.
- Un precio de venta menor que el de compra genera un aviso, no un error.
- El dinero se maneja con `Decimal`, nunca con `float`.
- Una venta puede no tener cliente, y un cliente puede no tener ventas. Al crear la venta se puede asignar uno.
- "Eliminar venta" es para cancelaciones y reembolsos: pide confirmación, la quita de listas y métricas y devuelve el stock una sola vez. En la base queda marcada como `voided`, no se borra la fila.
- El porcentaje de ganancia es ganancia ÷ precio de compra: comprar a 200 y vender a 250 da "50 - 25 %".
- El servidor calcula el total y valida permisos. Lo que manda el navegador no es confiable.
- Roles: `owner` hace todo; `seller` ve productos y registra ventas. `seller` puede elegir o crear un cliente al vender. Solo `owner` elimina ventas, carga mercadería, ve el historial de clientes, las métricas y las opciones.
- `seller` nunca recibe precio de compra, margen ni ganancia, tampoco en las respuestas de la API.
- Métricas: las ventas eliminadas no suman, la zona horaria es `America/Argentina/Buenos_Aires` y la semana empieza el lunes. Las fórmulas están en `docs/PLAN.md`.

## Reglas del chatbot

- Es solo para el dueño: responde a los números autorizados, que se agregan o quitan desde Opciones. Al resto no le responde.
- Consulta stock, productos por reponer y métricas en la misma base que la aplicación. Por WhatsApp no se modifican datos.
- Menú y palabras clave, sin IA. Si no entiende, muestra el menú; si no hay datos, lo dice. Nunca inventa precios ni stock.
- El motor no conoce WhatsApp. Todo se puede probar con el cliente falso, sin cuenta de Meta.
- El túnel expone solo el webhook. Una prueba comprueba que el panel, la API y el administrador no respondan por ahí.
- El webhook valida `X-Hub-Signature-256` sobre el cuerpo original, guarda, responde y deja el trabajo al proceso aparte.
- Ignorar repetidos, no responder mensajes más viejos que el máximo configurado, limitar por número y frenar al llegar al tope mensual de respuestas.
- Los teléfonos se enmascaran en los registros. Los tokens van solo en `.env`.
- Antes de programar la integración, leer la documentación actual de Meta. No guiarse por la memoria.

## Interfaz

- Tres vistas: Productos, Clientes y Métricas. "Nueva venta" es un botón siempre visible y "Opciones" va aparte.
- Limpia, prolija y con modo claro y oscuro. Antes de programar las pantallas, mostrar un boceto y esperar aprobación.
- Arranca con Windows y se abre desde un ícono del escritorio, sin usar la terminal.

## Convenciones

- Los clientes y teléfonos de pruebas, capturas y video son siempre ficticios.
- La lógica de negocio va en `services.py`; las vistas solo validan y responden.
- Las pruebas de concurrencia corren contra PostgreSQL con transacciones reales. SQLite no sirve para eso.
- Los errores de la API tienen siempre la misma forma: `code`, `message` y `fields`.

## Materias que respalda

Gestión de Datos, Desarrollo de Software, Programación Avanzada y Metodologías Ágiles.
