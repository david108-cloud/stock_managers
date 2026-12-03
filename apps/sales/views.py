from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from apps.accounts.models import Role
from apps.core.permissions import role_required
from apps.core.views import BaseListView
from apps.orders.services import orders_for_user

from .models import Sale
from .selectors import sales_for_user
from .services import cancel_sale, create_sale_from_order, validate_sale

STAFF = (Role.ADMIN, Role.SELLER)


class SaleListView(BaseListView):
    title = "Ventes"
    detail_url_name = "sales:sale_detail"
    search_fields = ("reference", "customer__name")
    columns = (("Référence", "reference", "reference"), ("Client", "customer", "customer__name"),
               ("Vendeur", "seller"), ("Statut", "get_status_display", "status"),
               ("Paiement", "payment_status_label"), ("Net TTC", "net_amount", "net_amount"),
               ("Date", "created_at", "created_at"))
    filters = (("status", "Statut", "status", Sale.STATUSES),)

    def get_queryset(self):
        self.queryset = sales_for_user(self.request.user)
        return super().get_queryset()


@role_required(Role.ADMIN, Role.SELLER, Role.CUSTOMER)
def sale_detail(request, pk):
    sale = get_object_or_404(sales_for_user(request.user), pk=pk)
    return render(request, "sales/sale_detail.html", {
        "sale": sale, "lines": sale.order.lines.select_related("product"),
        "payments": sale.payments.select_related("user"),
        "invoice": getattr(sale, "invoice", None), "is_staff": request.user.role in STAFF,
    })


@role_required(*STAFF)
@require_POST
def sale_create(request, order_pk):
    order = get_object_or_404(orders_for_user(request.user), pk=order_pk)
    try:
        sale = create_sale_from_order(order, request.user)
    except ValidationError as exc:
        for m in exc.messages:
            messages.error(request, m)
        return redirect("orders:order_detail", pk=order_pk)
    messages.success(request, f"Vente {sale.reference} créée. Validez-la pour sortir le stock.")
    return redirect("sales:sale_detail", pk=sale.pk)


def _action(service, ok_message):
    @role_required(*STAFF)
    @require_POST
    def view(request, pk):
        sale = get_object_or_404(sales_for_user(request.user), pk=pk)
        try:
            service(sale, request.user)
            messages.success(request, ok_message)
        except ValidationError as exc:
            for m in exc.messages:
                messages.error(request, m)
        return redirect("sales:sale_detail", pk=pk)

    return view


sale_validate = _action(validate_sale, "Vente validée : le stock a été mis à jour.")
sale_cancel = _action(cancel_sale, "Vente annulée.")
