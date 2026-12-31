import pytest


@pytest.fixture(autouse=True)
def fast_password_hasher(settings):
    """El hash real es lento a propósito; en las pruebas solo demora."""
    settings.PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
