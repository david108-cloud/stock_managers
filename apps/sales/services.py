from uuid import uuid4

from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from apps.inventory.models import StockMovement
from apps.inventory.services import record_movement
from apps.orders.models import OrderStatus

from .models import Sale

SELLABLE = {OrderStatus.CONFIRMED, OrderStatus.PREPARING, OrderStatus.SHIPPED, OrderStatus.COMPLETED}


@transaction.atomic
def create_sale_from_order(order, seller):
    if order.status not in SELLABLE:
        raise ValidationError("La commande doit être confirmée pour créer une vente.")
    if Sale.objects.filter(order=order).exists():
        raise ValidationError("Une vente existe déjà pour cette commande.")
    totals = order.totals()
    if not order.lines.exists():
        raise ValidationError("La commande est vide.")
    sale = Sale.objects.create(
        reference=f"TMP-{uuid4().hex}", order=order, customer=order.customer, seller=seller,
        gross_amount=totals["gross"], discount_amount=totals["discount"],
        tax_amount=totals["tax"], net_amount=totals["total"])
    sale.reference = f"VTE-{sale.pk:06d}"
    sale.save(update_fields=["reference"])
    return sale


@transaction.atomic
def validate_sale(sale, user):
    """Valide la vente et sort le stock. Tout ou rien ; impossible deux fois."""
    instance, sale = sale, Sale.objects.select_for_update().get(pk=sale.pk)
    if sale.status != Sale.PENDING:
        raise ValidationError("Cette vente a déjà été validée ou annulée.")
    for line in sale.order.lines.select_related("product"):
        record_movement(product=line.product, movement_type=StockMovement.OUT,
                        quantity=line.quantity, reason=f"Vente {sale.reference}",
                        reference=sale.reference, user=user)
    sale.status = Sale.VALIDATED
    sale.validated_at = timezone.now()
    sale.save(update_fields=["status", "validated_at", "updated_at"])
    instance.status, instance.validated_at = sale.status, sale.validated_at
    return sale


@transaction.atomic
def cancel_sale(sale, user):
    instance, sale = sale, Sale.objects.select_for_update().get(pk=sale.pk)
    if sale.status == Sale.CANCELLED:
        raise ValidationError("Vente déjà annulée.")
    if sale.payments.exists():
        raise ValidationError("Impossible d'annuler une vente ayant des paiements.")
    if sale.status == Sale.VALIDATED:
        for line in sale.order.lines.select_related("product"):
            record_movement(product=line.product, movement_type=StockMovement.IN,
                            quantity=line.quantity, reason=f"Annulation {sale.reference}",
                            reference=sale.reference, user=user)
    sale.status = Sale.CANCELLED
    sale.save(update_fields=["status", "updated_at"])
    instance.status = sale.status
    return sale
