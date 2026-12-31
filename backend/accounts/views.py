import logging

from django.contrib.auth import authenticate, login, logout
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

from accounts.models import User
from accounts.permissions import IsOwner
from accounts.serializers import LoginSerializer, SellerCreateSerializer, UserSerializer
from accounts.services import create_seller

logger = logging.getLogger(__name__)


class LoginThrottle(AnonRateThrottle):
    scope = "login"


@method_decorator(ensure_csrf_cookie, name="dispatch")
class CsrfView(APIView):
    """Entrega la cookie CSRF que el navegador necesita antes de iniciar sesión."""

    authentication_classes = []
    permission_classes = [AllowAny]

    def get(self, request):
        return Response(status=status.HTTP_204_NO_CONTENT)


# DRF solo comprueba CSRF cuando ya hay sesión: al entrar hay que pedirlo.
@method_decorator(csrf_protect, name="dispatch")
class LoginView(APIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    throttle_classes = [LoginThrottle]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate(request, **serializer.validated_data)
        if user is None:
            logger.warning("Inicio de sesión fallido")
            # El mismo mensaje en todos los casos: no revela qué emails existen.
            raise ValidationError("El email o la contraseña no son correctos.", "login_failed")
        login(request, user)
        return Response(UserSerializer(user).data)


class LogoutView(APIView):
    def post(self, request):
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(APIView):
    def get(self, request):
        return Response(UserSerializer(request.user).data)


class UserListView(APIView):
    permission_classes = [IsOwner]

    def get(self, request):
        return Response(UserSerializer(User.objects.order_by("name", "id"), many=True).data)

    def post(self, request):
        serializer = SellerCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = create_seller(**serializer.validated_data)
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)
