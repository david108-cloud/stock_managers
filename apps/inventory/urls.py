from django.urls import path

from . import views

app_name = "inventory"

urlpatterns = [
    path("", views.StockListView.as_view(), name="stock_list"),
    path("mouvements/", views.MovementListView.as_view(), name="movement_list"),
    path("mouvements/nouveau/", views.MovementCreateView.as_view(), name="movement_create"),
    path("alertes/", views.AlertListView.as_view(), name="alert_list"),
]
