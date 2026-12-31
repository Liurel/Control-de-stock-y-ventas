import pytest
from django.core.cache import cache
from django.db import IntegrityError
from django.test import Client

from accounts.models import User

PASSWORD = "clave-ficticia-2026"
pytestmark = pytest.mark.django_db


@pytest.fixture(autouse=True)
def reset_throttle():
    cache.clear()


@pytest.fixture
def owner():
    return User.objects.create_superuser("duena@example.com", "Dueña", PASSWORD)


@pytest.fixture
def seller():
    return User.objects.create_user("vendedor@example.com", "Vendedor", PASSWORD, "seller")


def post(client, url, data=None, **extra):
    return client.post(url, data or {}, content_type="application/json", **extra)


def log_in(client, email, password=PASSWORD, **extra):
    return post(client, "/api/auth/login/", {"email": email, "password": password}, **extra)


def new_seller(**changes):
    return {"email": "nuevo@example.com", "name": "Nuevo", "password": PASSWORD} | changes


def test_login_me_and_logout(client, owner):
    response = log_in(client, "DUENA@example.com")
    assert response.status_code == 200
    assert response.json() == {
        "id": owner.id,
        "email": "duena@example.com",
        "name": "Dueña",
        "role": "owner",
        "is_active": True,
    }
    assert client.get("/api/auth/me/").json()["email"] == "duena@example.com"

    assert post(client, "/api/auth/logout/").status_code == 204
    assert client.get("/api/auth/me/").status_code == 401


def test_failed_logins_do_not_reveal_which_emails_exist(client, owner, seller):
    seller.is_active = False
    seller.save()
    responses = [
        log_in(client, owner.email, "otra-clave"),
        log_in(client, "nadie@example.com"),
        log_in(client, seller.email),
    ]
    assert [r.status_code for r in responses] == [400, 400, 400]
    assert responses[0].json() == responses[1].json() == responses[2].json()
    assert responses[0].json()["code"] == "login_failed"


def test_login_is_blocked_after_too_many_attempts(client, owner):
    for number in range(10):
        # Cambiar X-Forwarded-For no sirve para esquivar el límite.
        log_in(client, owner.email, "otra-clave", HTTP_X_FORWARDED_FOR=f"10.0.0.{number}")
    response = log_in(client, owner.email)
    assert response.status_code == 429
    assert response.json()["code"] == "throttled"


def test_login_requires_csrf_token(owner):
    client = Client(enforce_csrf_checks=True)
    response = log_in(client, owner.email)
    assert response.status_code == 403
    assert response.json()["code"] == "csrf_failed"

    client.get("/api/auth/csrf/")
    token = client.cookies["csrftoken"].value
    assert log_in(client, owner.email, HTTP_X_CSRFTOKEN=token).status_code == 200


def test_session_of_deactivated_user_stops_working(client, seller):
    client.force_login(seller)
    assert client.get("/api/auth/me/").status_code == 200
    User.objects.filter(pk=seller.pk).update(is_active=False)
    assert client.get("/api/auth/me/").status_code == 401


def test_owner_route_rejects_anonymous(client):
    for response in (client.get("/api/users/"), post(client, "/api/users/", new_seller())):
        assert response.status_code == 401
        assert response.json()["code"] == "not_authenticated"
    assert User.objects.count() == 0


def test_owner_route_rejects_seller(client, seller):
    client.force_login(seller)
    for response in (client.get("/api/users/"), post(client, "/api/users/", new_seller())):
        assert response.status_code == 403
        assert response.json()["code"] == "permission_denied"
    assert User.objects.count() == 1


def test_owner_creates_seller_who_can_log_in(client, owner):
    client.force_login(owner)
    # El rol que mande el navegador se ignora.
    response = post(client, "/api/users/", new_seller(role="owner"))
    assert response.status_code == 201
    assert response.json()["role"] == "seller"
    assert "password" not in response.json()
    assert len(client.get("/api/users/").json()) == 2
    assert log_in(Client(), "nuevo@example.com").status_code == 200


@pytest.mark.parametrize(
    ("changes", "field"),
    [
        ({"email": "DUENA@example.com"}, "email"),
        ({"password": "1234567890"}, "password"),
        ({"password": "corta"}, "password"),
        ({"name": ""}, "name"),
    ],
)
def test_invalid_seller_reports_the_field(client, owner, changes, field):
    client.force_login(owner)
    response = post(client, "/api/users/", new_seller(**changes))
    assert response.status_code == 400
    body = response.json()
    assert set(body) == {"code", "message", "fields"}
    assert body["code"] == "validation_error"
    assert list(body["fields"]) == [field]


def test_database_rejects_unknown_role():
    with pytest.raises(IntegrityError):
        User.objects.create_user("x@example.com", "X", PASSWORD, "admin")


def test_unknown_route_uses_the_common_error_shape(client):
    response = client.get("/api/no-existe/")
    assert response.status_code == 404
    assert response.json() == {"code": "not_found", "message": "No encontrado.", "fields": {}}
