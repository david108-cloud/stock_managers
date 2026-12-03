from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("comptes/", include("apps.accounts.urls")),
    path("catalogue/", include("apps.catalog.urls")),
    path("clients/", include("apps.customers.urls")),
    path("stock/", include("apps.inventory.urls")),
    path("commandes/", include("apps.orders.urls")),
    path("ventes/", include("apps.sales.urls")),
    path("paiements/", include("apps.payments.urls")),
    path("factures/", include("apps.invoices.urls")),
    path("", include("apps.dashboard.urls")),
]
