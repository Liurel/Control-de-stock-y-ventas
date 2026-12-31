# Estado de control-stock

Última actualización: 31/12/2026

- **Paso actual:** 2, pruebas automáticas, terminado en `feat/ci`. Falta fusionar el pull request 3.
- **Hecho:** pasos 0, 1 y 2. GitHub Actions corre estilo y pruebas con PostgreSQL en cada pull request: la ejecución del 3 dio verde y la del 4, rota a propósito, falló y se cerró sin fusionar.
- **A medias:** nada.
- **Próximo paso:** responder las preguntas del paso 2, fusionar el pull request 3 y empezar el paso 3, usuarios y roles.
- **Problemas abiertos:** quedan pendientes las preguntas de entrevista de los pasos 0 y 2 en `docs/APRENDIZAJE.md`. Para construir la imagen en esta computadora hace falta el `compose.override.yaml` local, que Git ignora; su versión de Python tiene que coincidir con la del `Dockerfile`. Antes del paso 10, repetir el análisis de vulnerabilidades y comprobar que la dirección del túnel gratuito se pueda registrar sola en Meta.
