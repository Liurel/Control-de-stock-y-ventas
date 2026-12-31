# Estado de control-stock

Última actualización: 31/12/2026

- **Paso actual:** 2, pruebas automáticas. Flujo subido en `feat/ci`, falta una ejecución en verde y otra en rojo.
- **Hecho:** paso 0 (plan, reglas, decisiones y modelo de datos) y paso 1 (Docker Compose con PostgreSQL, Django y `/api/health/`), fusionados en `main`.
- **A medias:** paso 2. Los comandos de estilo y pruebas del flujo pasan en la computadora y `actionlint` no marca errores. La imagen se construye en la computadora con un `compose.override.yaml` local, que Git ignora, para confiar en el certificado del antivirus.
- **Próximo paso:** comprobar las ejecuciones de los pull requests 3 (verde) y 4 (rota a propósito, no se fusiona).
- **Problemas abiertos:** quedan pendientes las preguntas de entrevista del paso 0 en `docs/APRENDIZAJE.md`. En el paso 10 hay que comprobar que la dirección del túnel gratuito se pueda registrar sola en Meta.
