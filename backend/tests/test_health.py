from unittest.mock import patch

import pytest
from django.db import OperationalError


@pytest.mark.django_db
def test_health_ok_with_database(client):
    response = client.get("/api/health/")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert response["X-Frame-Options"] == "DENY"


def test_health_reports_database_down_without_details(client):
    error = OperationalError("connection to db failed for user secret_user")
    with patch("config.views.connection.cursor", side_effect=error):
        response = client.get("/api/health/")

    assert response.status_code == 503
    assert response.json()["code"] == "database_unavailable"
    assert "secret_user" not in response.content.decode()
