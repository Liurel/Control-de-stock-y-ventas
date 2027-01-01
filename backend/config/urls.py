from django.urls import include, path

from config.views import health

urlpatterns = [
    path("api/health/", health, name="health"),
    path("api/", include("accounts.urls")),
    path("api/", include("catalog.urls")),
    path("api/", include("sales.urls")),
    path("api/", include("reports.urls")),
]

handler404 = "config.errors.not_found"
handler500 = "config.errors.server_error"
