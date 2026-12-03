from django.urls import path

from . import views

app_name = "invoices"

urlpatterns = [path("vente/<int:sale_pk>/pdf/", views.invoice_pdf, name="invoice_pdf")]
