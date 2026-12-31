# Estado de control-stock

Última actualización: 31/12/2026

- **Paso actual:** 1, entorno local. Código escrito en `feat/entorno-local`, falta probarlo con Docker.
- **Hecho:** paso 0. Repositorio conectado a `Liurel/Control-de-stock-y-ventas`, con plan, reglas, decisiones y modelo de datos definidos con Uriel.
- **A medias:** paso 1. Pasan el estilo, `manage.py check`, la validación de `compose.yaml` y la prueba con la base caída. La prueba con base real no se pudo correr.
- **Próximo paso:** instalar WSL, reiniciar, abrir Docker Desktop y comprobar que el motor responde. Después, crear `.env`, levantar con `docker compose up -d --build`, correr las pruebas y comprobar que los contenedores vuelven solos al reabrir Docker Desktop.
- **Problemas abiertos:** Docker Desktop está instalado, pero su motor no responde y falta instalar WSL. Las preguntas de entrevista del paso 0 están pendientes en `docs/APRENDIZAJE.md`. En el paso 10 hay que comprobar que la dirección del túnel gratuito se pueda registrar sola en Meta.
