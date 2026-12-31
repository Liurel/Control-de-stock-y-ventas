# Estado de control-stock

Última actualización: 31/12/2026

- **Paso actual:** 0, conexión con GitHub y documentos.
- **Hecho:** carpeta conectada a `Liurel/Control-de-stock-y-ventas` sin reescribir la historia; plan, reglas, decisiones y modelo de datos actualizados.
- **A medias:** los documentos están en la rama `docs/plan-inicial`. Falta unirlos a `main` con un pull request.
- **Próximo paso:** responder las preguntas abiertas y abrir el pull request. Después, instalar WSL y Docker Desktop para el paso 1.
- **Problemas abiertos:** WSL y Docker no están instalados. `gh` tampoco, pero no hace falta: el pull request se abre desde la web.

## Preguntas abiertas

1. ¿Qué precio de compra usa el producto después de un ingreso: el último o el promedio ponderado? Propuesta: el último.
2. ¿Se vende solo por unidad o también por peso o medida? Propuesta: solo unidades enteras.
3. ¿Se agregan ajustes de stock con motivo (rotura, pérdida, conteo)? Propuesta: sí, solo para `owner`.
