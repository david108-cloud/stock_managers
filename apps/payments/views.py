from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from apps.accounts.models import Role
from apps.core.permissions import role_required
from apps.core.views import BaseListView
from apps.sales.selectors import sales_for_user

from .forms import PaymentForm
from .models import Payment
from .services import register_payment

STAFF = (Role.ADMIN, Role.SELLER)


class PaymentListView(BaseListView):
    title = "Paiements"
    allowed_roles = STAFF
    search_fields = ("sale__reference", "reference", "sale__customer__name")
    columns = (("Date", "paid_at", "paid_at"), ("Vente", "sale"), ("Client", "sale.customer"),
               ("Montant", "amount", "amount"), ("Moyen", "get_method_display", "method"),
               ("Référence", "reference"), ("Enregistré par", "user"))
    filters = (("method", "Moyen", "method", Payment.METHODS),)

    def get_queryset(self):
        sales = sales_for_user(self.request.user)
        self.queryset = Payment.objects.filter(sale__in=sales).select_related(
            "sale", "sale__customer", "user")
        return super().get_queryset()


@role_required(*STAFF)
def payment_create(request, sale_pk):
    sale = get_object_or_404(sales_for_user(request.user), pk=sale_pk)
    back = reverse("sales:sale_detail", args=[sale.pk])
    if request.method == "POST":
        form = PaymentForm(request.POST)
        if form.is_valid():
            try:
                register_payment(sale=sale, user=request.user, **form.cleaned_data)
            except ValidationError as exc:
                form.add_error(None, exc)
            else:
                messages.success(request, "Paiement enregistré.")
                return redirect(back)
    else:
        form = PaymentForm(initial={"amount": sale.amount_due})
    return render(request, "core/form.html", {
        "form": form, "title": f"Paiement — {sale.reference}", "cancel_url": back,
        "intro": f"Net à payer : {sale.net_amount} · Déjà payé : {sale.amount_paid} · "
                 f"Reste : {sale.amount_due}"})
