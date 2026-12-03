from django.urls import path

from . import views

app_name = "sales"

urlpatterns = [
    path("", views.SaleListView.as_view(), name="sale_list"),
    path("<int:pk>/", views.sale_detail, name="sale_detail"),
    path("depuis-commande/<int:order_pk>/", views.sale_create, name="sale_create"),
    path("<int:pk>/valider/", views.sale_validate, name="sale_validate"),
    path("<int:pk>/annuler/", views.sale_cancel, name="sale_cancel"),
]
