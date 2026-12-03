from django.urls import path

from . import views

app_name = "dashboard"

urlpatterns = [
    path("", views.DashboardView.as_view(), name="index"),
    path("tableau-de-bord/donnees/", views.DashboardDataView.as_view(), name="data"),
]
