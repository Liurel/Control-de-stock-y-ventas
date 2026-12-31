# Control de stock y ventas

Aplicación web para que un comercio chico administre productos, stock y ventas, vea sus métricas y responda consultas por WhatsApp. Corre en la computadora del comercio.

> En desarrollo: por ahora hay diseño y plan, todavía no hay código. El avance está en [docs/PLAN.md](docs/PLAN.md).

## Qué va a hacer

- Productos con precio de compra, precio de venta, margen, stock mínimo e ingresos de mercadería.
- Ventas con varios productos y anulación, sin stock negativo aunque haya dos ventas simultáneas.
- Métricas por día, semana, mes, año o rango de fechas, comparadas con el período anterior.
- Chatbot de WhatsApp: los clientes consultan precio y disponibilidad; el dueño, stock y métricas.

## Arquitectura prevista

```mermaid
flowchart LR
    subgraph internet[Internet]
        phone[WhatsApp del cliente o dueño]
        meta[Cloud API de Meta]
        edge[Cloudflare]
    end

    subgraph pc[Computadora del comercio]
        browser[Navegador]
        subgraph docker[Docker Compose]
            web[web: React y proxy]
            api[api: Django REST]
            tunnel[cloudflared]
            webhook[webhook: Django, una sola ruta]
            worker[worker: motor del chatbot]
            db[(PostgreSQL)]
        end
    end

    browser -->|solo localhost| web
    web --> api
    api --> db

    phone <--> meta
    meta -->|HTTPS| edge
    edge --> tunnel
    tunnel --> webhook
    webhook -->|guarda el mensaje| db
    worker -->|toma pendientes| db
    worker -->|envía la respuesta| meta
```

El túnel llega únicamente al servicio `webhook`, que no tiene cargadas las rutas del panel, del resto de la API ni del administrador. El porqué está en [docs/DECISIONES.md](docs/DECISIONES.md).

## Tecnologías

Django REST Framework, PostgreSQL, React con TypeScript, Docker, GitHub Actions, Cloud API de WhatsApp y Cloudflare Tunnel.

## Materias aplicadas

Gestión de Datos, Desarrollo de Software, Programación Avanzada y Metodologías Ágiles (Tecnicatura Universitaria en Programación, UNaB).
