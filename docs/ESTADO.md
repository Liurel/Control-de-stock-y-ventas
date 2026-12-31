# Estado de control-stock

Última actualización: 31/12/2026

- **Paso actual:** 2, pruebas automáticas. Flujo escrito en `feat/ci`, falta ejecutarlo en GitHub.
- **Hecho:** paso 0 (plan, reglas, decisiones y modelo de datos) y paso 1 (Docker Compose con PostgreSQL, Django y `/api/health/`), fusionados en `main`.
- **A medias:** paso 2. Los comandos de estilo y pruebas del flujo pasan en la computadora y `actionlint` no marca errores. La construcción de la imagen todavía no se comprobó.
- **Próximo paso:** subir `feat/ci`, abrir el pull request y conseguir una ejecución en verde y otra rota a propósito.
- **Problemas abiertos:** el antivirus intercepta las conexiones HTTPS y pip las rechaza dentro de Docker, así que hoy la imagen no se puede reconstruir en esta computadora; los contenedores ya creados funcionan. Además, quedan pendientes las preguntas de entrevista del paso 0 en `docs/APRENDIZAJE.md`. En el paso 10 hay que comprobar que la dirección del túnel gratuito se pueda registrar sola en Meta.
