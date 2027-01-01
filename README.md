# Control de stock y ventas

Aplicación para que el dueño de un comercio chico administre productos, stock, clientes y ventas, vea sus métricas y consulte el stock por WhatsApp. Corre en su computadora, arranca con Windows y se abre desde un ícono del escritorio.

> En desarrollo: por ahora están el entorno local, las pruebas automáticas y los usuarios con sus roles y la API de productos, stock, clientes y ventas; todavía no hay métricas ni pantallas. El avance está en [docs/PLAN.md](docs/PLAN.md).

## Qué va a hacer

- Productos con etiquetas de tipo, características y color, precio de compra, precio de venta, ganancia en pesos y en porcentaje, stock, ingresos de mercadería y ajustes con motivo.
- Clientes con sus datos, cantidad de compras y productos que llevaron.
- Ventas con varios productos y cliente opcional, que se pueden eliminar por cancelación o reembolso, sin stock negativo aunque haya dos ventas simultáneas.
- Métricas por día, semana, mes, año o rango de fechas, con gráficos por cliente, etiqueta y producto.
- Modo claro y oscuro.
- Chatbot de WhatsApp para el dueño: consulta stock y métricas desde números autorizados en la aplicación.

## Arquitectura prevista

```mermaid
flowchart LR
    subgraph internet[Internet]
        phone[WhatsApp del dueño]
        meta[Cloud API de Meta]
        edge[Cloudflare]
    end

    subgraph pc[Computadora del comercio]
        browser[Ícono del escritorio: ventana de la aplicación]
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

## Levantar el entorno de desarrollo

Hace falta Docker Desktop. En PowerShell, desde la carpeta del proyecto:

```powershell
Copy-Item .env.example .env
notepad .env   # completar DJANGO_SECRET_KEY y POSTGRES_PASSWORD
docker compose up -d --build
docker compose exec api python manage.py migrate
docker compose exec api python manage.py createsuperuser   # crea al dueño
curl.exe http://localhost:8000/api/health/
```

Para generar cada clave (solo letras y números, sin caracteres que Compose interprete):

```powershell
[guid]::NewGuid().ToString("N") + [guid]::NewGuid().ToString("N")
```

Pruebas y estilo:

```powershell
docker compose exec api pytest -p no:cacheprovider
docker compose exec api ruff check --no-cache .
docker compose exec api ruff format --check --no-cache .
```

## Tecnologías

Django REST Framework, PostgreSQL, React con TypeScript, Docker, GitHub Actions, Cloud API de WhatsApp y Cloudflare Tunnel.

## Materias aplicadas

Gestión de Datos, Desarrollo de Software, Programación Avanzada y Metodologías Ágiles (Tecnicatura Universitaria en Programación, UNaB).
