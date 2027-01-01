from django.urls import path

from catalog import views

urlpatterns = [
    path("tags/", views.TagListView.as_view(), name="tags"),
    path("tags/<int:pk>/", views.TagDetailView.as_view(), name="tag"),
    path("products/", views.ProductListView.as_view(), name="products"),
    path("products/<int:pk>/", views.ProductDetailView.as_view(), name="product"),
    path("products/<int:pk>/restore/", views.ProductRestoreView.as_view(), name="restore"),
    path("products/<int:pk>/entries/", views.EntryView.as_view(), name="entries"),
    path("products/<int:pk>/adjustments/", views.AdjustmentView.as_view(), name="adjustments"),
    path("products/<int:pk>/movements/", views.MovementListView.as_view(), name="movements"),
]
