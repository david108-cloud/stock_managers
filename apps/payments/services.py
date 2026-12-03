from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction

from apps.core.utils import money
from apps.sales.models import Sale

from .models import Payment


@transaction.atomic
def register_payment(*, sale, amount, method, user, reference=""):
    sale = Sale.objects.select_for_update().get(pk=sale.pk)
    if sale.status != Sale.VALIDATED:
        raise ValidationError("Seule une vente validée peut recevoir un paiement.")
    amount = money(amount)
    if amount <= Decimal("0"):
        raise ValidationError("Le montant doit être strictement positif.")
    if method not in dict(Payment.METHODS):
        raise ValidationError("Moyen de paiement invalide.")
    due = sale.amount_due
    if amount > due:
        raise ValidationError(f"Le montant dépasse le reste à payer ({due}).")
    return Payment.objects.create(sale=sale, amount=amount, method=method, user=user, reference=reference)
