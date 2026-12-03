from django.urls import path

from . import views

app_name = "orders"

urlpatterns = [
    path("", views.OrderListView.as_view(), name="order_list"),
    path("nouvelle/", views.OrderCreateView.as_view(), name="order_create"),
    path("<int:pk>/", views.order_detail, name="order_detail"),
    path("<int:pk>/lignes/ajouter/", views.order_add_line, name="order_add_line"),
    path("<int:pk>/lignes/<int:line_pk>/modifier/", views.order_line_update, name="order_line_update"),
    path("<int:pk>/lignes/<int:line_pk>/supprimer/", views.order_line_delete, name="order_line_delete"),
    path("<int:pk>/statut/", views.order_status, name="order_status"),
]
