from django.urls import path

from reports import views

urlpatterns = [
    path("reports/summary/", views.SummaryView.as_view(), name="report-summary"),
    path("reports/breakdown/", views.BreakdownView.as_view(), name="report-breakdown"),
]
