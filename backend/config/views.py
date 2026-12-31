import logging

from django.db import DatabaseError, connection
from django.http import JsonResponse
from django.views.decorators.http import require_GET

logger = logging.getLogger(__name__)


@require_GET
def health(request):
    """Comprueba que la aplicación puede consultar la base."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        # El detalle queda en el registro: puede incluir servidor y usuario.
        logger.exception("La base de datos no responde")
        return JsonResponse(
            {
                "code": "database_unavailable",
                "message": "La base de datos no responde.",
                "fields": {},
            },
            status=503,
        )
    return JsonResponse({"status": "ok"})
