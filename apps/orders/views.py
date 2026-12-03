from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse, reverse_lazy
from django.views.decorators.http import require_POST
from django.views.generic import FormView

from apps.accounts.models import Role
from apps.core.permissions import RoleRequiredMixin, role_required
from apps.core.views import BaseListView

from .forms import AddLineForm, LineUpdateForm, OrderForm
from .models import OrderLine, OrderStatus
from .services import (add_line, change_status, create_order, orders_for_user, remove_line,
                       update_line)

STAFF = (Role.ADMIN, Role.SELLER)


def _errors(request, exc):
    for msg in exc.messages:
        messages.error(request, msg)


class OrderListView(BaseListView):
    title = "Commandes"
    allowed_roles = STAFF
    write_roles = STAFF
    create_url_name = "orders:order_create"
    create_label = "Nouvelle commande"
    detail_url_name = "orders:order_detail"
    search_fields = ("reference", "customer__name")
    columns = (("Référence", "reference", "reference"), ("Client", "customer", "customer__name"),
               ("Statut", "get_status_display", "status"), ("Total TTC", "total"),
               ("Date", "created_at", "created_at"))
    filters = (("status", "Statut", "status", OrderStatus.choices),)

    def get_queryset(self):
        self.queryset = orders_for_user(self.request.user)
        return super().get_queryset()


class OrderCreateView(RoleRequiredMixin, FormView):
    allowed_roles = STAFF
    form_class = OrderForm
    template_name = "core/form.html"
    extra_context = {"title": "Nouvelle commande", "cancel_url": reverse_lazy("orders:order_list")}

    def form_valid(self, form):
        try:
            order = create_order(customer=form.cleaned_data["customer"], user=self.request.user,
                                 notes=form.cleaned_data["notes"])
        except ValidationError as exc:
            form.add_error(None, exc)
            return self.form_invalid(form)
        messages.success(self.request, f"Commande {order.reference} créée.")
        return redirect("orders:order_detail", pk=order.pk)


@role_required(*STAFF)
def order_detail(request, pk):
    order = get_object_or_404(orders_for_user(request.user), pk=pk)
    lines = list(order.lines.select_related("product"))
    return render(request, "orders/order_detail.html", {
        "order": order, "lines": lines, "totals": order.totals(lines),
        "add_form": AddLineForm(), "history": order.history.select_related("changed_by"),
        "sale": getattr(order, "sale", None),
    })


@role_required(*STAFF)
@require_POST
def order_add_line(request, pk):
    order = get_object_or_404(orders_for_user(request.user), pk=pk)
    form = AddLineForm(request.POST)
    if form.is_valid():
        try:
            add_line(order, **form.cleaned_data)
        except ValidationError as exc:
            _errors(request, exc)
    else:
        messages.error(request, "Ligne invalide : vérifiez l'article, la quantité et la remise.")
    return redirect("orders:order_detail", pk=pk)


@role_required(*STAFF)
@require_POST
def order_line_update(request, pk, line_pk):
    order = get_object_or_404(orders_for_user(request.user), pk=pk)
    line = get_object_or_404(OrderLine, pk=line_pk, order=order)
    form = LineUpdateForm(request.POST)
    if form.is_valid():
        try:
            update_line(line, **form.cleaned_data)
        except ValidationError as exc:
            _errors(request, exc)
    else:
        messages.error(request, "Quantité ou remise invalide.")
    return redirect("orders:order_detail", pk=pk)


@role_required(*STAFF)
@require_POST
def order_line_delete(request, pk, line_pk):
    order = get_object_or_404(orders_for_user(request.user), pk=pk)
    line = get_object_or_404(OrderLine, pk=line_pk, order=order)
    try:
        remove_line(line)
    except ValidationError as exc:
        _errors(request, exc)
    return redirect("orders:order_detail", pk=pk)


@role_required(*STAFF)
@require_POST
def order_status(request, pk):
    order = get_object_or_404(orders_for_user(request.user), pk=pk)
    try:
        change_status(order, request.POST.get("status", ""), request.user)
        messages.success(request, "Statut mis à jour.")
    except ValidationError as exc:
        _errors(request, exc)
    return redirect("orders:order_detail", pk=pk)
