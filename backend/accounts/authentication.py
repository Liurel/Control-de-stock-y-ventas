from rest_framework import authentication


class SessionAuthentication(authentication.SessionAuthentication):
    def authenticate_header(self, request):
        # Sin este encabezado, DRF responde 403 en vez de 401 a quien no inició sesión.
        return "Session"
