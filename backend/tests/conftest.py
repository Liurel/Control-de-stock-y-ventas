import pytest

from accounts.models import User

PASSWORD = "clave-ficticia-2026"


@pytest.fixture(autouse=True)
def fast_password_hasher(settings):
    """El hash real es lento a propósito; en las pruebas solo demora."""
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]


@pytest.fixture
def owner(db):
    return User.objects.create_superuser("duena@example.com", "Dueña", PASSWORD)


@pytest.fixture
def seller(db):
    return User.objects.create_user("vendedor@example.com", "Vendedor", PASSWORD, "seller")
