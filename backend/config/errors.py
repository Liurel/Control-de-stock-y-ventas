"""Todos los errores de la API salen con la misma forma: code, message y fields."""

from django.http import JsonResponse
from rest_framework.exceptions import ValidationError
from rest_framework.views import exception_handler


def error_body(code, message, fields=None):
    return {"code": code, "message": message, "fields": fields or {}}


def api_exception_handler(exc, context):
    response = exception_handler(exc, context)
    if response is None:
        return None  # Error inesperado: lo registra Django y responde server_error.
    if isinstance(exc, ValidationError):
        if isinstance(response.data, dict):
            response.data = error_body("validation_error", "Revisá los datos.", response.data)
        else:
            detail = response.data[0]
            response.data = error_body(detail.code, detail)
    else:
        detail = response.data["detail"]
        response.data = error_body(detail.code, detail)
    return response


def csrf_failure(request, reason=""):
    message = "La página venció. Recargala y probá de nuevo."
    return JsonResponse(error_body("csrf_failed", message), status=403)


def not_found(request, exception):
    return JsonResponse(error_body("not_found", "No encontrado."), status=404)


def server_error(request):
    return JsonResponse(error_body("server_error", "Ocurrió un error inesperado."), status=500)
