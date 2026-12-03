from django.urls import path

from . import views

app_name = "payments"

urlpatterns = [
    path("", views.PaymentListView.as_view(), name="payment_list"),
    path("vente/<int:sale_pk>/nouveau/", views.payment_create, name="payment_create"),
]
