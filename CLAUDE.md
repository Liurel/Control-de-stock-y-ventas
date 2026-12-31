# control-stock

Aplicación web local para que un comercio chico administre productos, stock y ventas, vea métricas y responda consultas por WhatsApp.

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

- `backend/`: `accounts` (usuarios y roles), `catalog` (productos, ingresos y movimientos), `sales` (ventas), `reports` (métricas), `chatbot` (motor, cola, webhook y cliente de WhatsApp).
- `frontend/`: `src/api`, `src/features/<tema>`, `src/components`.
- `docs/`: plan con modelo de datos, estado, decisiones y aprendizaje.

## Reglas del dominio

- El stock nunca queda negativo. Se garantiza con transacción, bloqueo de filas (`select_for_update`) y una restricción `CHECK` en la base.
- Al vender varios productos, bloquearlos siempre ordenados por `id` para evitar interbloqueos.
- Todo cambio de stock genera un movimiento. No se edita el stock a mano.
- Cada renglón guarda el precio de venta y el de compra del momento. Cambiar un producto no altera ventas ni métricas viejas.
- Un precio de venta menor que el de compra genera un aviso, no un error.
- El dinero se maneja con `Decimal`, nunca con `float`.
- Una venta no se borra: se anula, y la anulación devuelve el stock una sola vez.
- El servidor calcula el total y valida permisos. Lo que manda el navegador no es confiable.
- Roles: `owner` hace todo; `seller` ve productos y registra ventas. Solo `owner` anula ventas, carga mercadería y ve métricas.
- `seller` nunca recibe precio de compra, margen ni ganancia, tampoco en las respuestas de la API.
- Métricas: las ventas anuladas no suman, la zona horaria es `America/Argentina/Buenos_Aires` y la semana empieza el lunes. Las fórmulas están en `docs/PLAN.md`.

## Reglas del chatbot

- Los clientes ven productos, precio de venta y si hay disponibilidad. Nunca costos, ganancia, métricas ni cantidades exactas.
- El dueño se reconoce por número autorizado y solo consulta: por WhatsApp no se modifican datos.
- Menú y palabras clave, sin IA. Si no entiende, muestra el menú; si no hay datos, lo dice. Nunca inventa precios ni stock.
- El motor no conoce WhatsApp. Todo se puede probar con el cliente falso, sin cuenta de Meta.
- El túnel expone solo el webhook. Una prueba comprueba que el panel, la API y el administrador no respondan por ahí.
- El webhook valida `X-Hub-Signature-256` sobre el cuerpo original, guarda, responde y deja el trabajo al proceso aparte.
- Ignorar repetidos, no responder mensajes más viejos que el máximo configurado, limitar por número y frenar al llegar al tope mensual de respuestas.
- Los teléfonos se enmascaran en los registros. Los tokens van solo en `.env`.
- Antes de programar la integración, leer la documentación actual de Meta. No guiarse por la memoria.

## Convenciones

- La lógica de negocio va en `services.py`; las vistas solo validan y responden.
- Las pruebas de concurrencia corren contra PostgreSQL con transacciones reales. SQLite no sirve para eso.
- Los errores de la API tienen siempre la misma forma: `code`, `message` y `fields`.

## Materias que respalda

Gestión de Datos, Desarrollo de Software, Programación Avanzada y Metodologías Ágiles.
