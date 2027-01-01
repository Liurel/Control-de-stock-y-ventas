from django.urls import path

from sales import views

urlpatterns = [
    path("customers/", views.CustomerListView.as_view(), name="customers"),
    path("customers/<int:pk>/", views.CustomerDetailView.as_view(), name="customer"),
    path("customers/<int:pk>/restore/", views.CustomerRestoreView.as_view()),
    path("customers/<int:pk>/products/", views.CustomerProductsView.as_view()),
    path("sales/", views.SaleListView.as_view(), name="sales"),
    path("sales/<int:pk>/", views.SaleDetailView.as_view(), name="sale"),
]
