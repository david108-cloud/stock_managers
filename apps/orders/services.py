from decimal import Decimal
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.db import transaction

from apps.inventory.services import check_availability

from .models import TRANSITIONS, Order, OrderLine, OrderStatus, OrderStatusHistory


def orders_for_user(user):
    qs = Order.objects.select_related("customer", "created_by")
    return qs if user.role == "admin" else qs.filter(created_by=user)


@transaction.atomic
def create_order(*, customer, user, notes=""):
    if not customer.is_active:
        raise ValidationError("Ce client est inactif.")
    order = Order.objects.create(reference=f"TMP-{uuid4().hex}", customer=customer,
                                 notes=notes, created_by=user)
    order.reference = f"CMD-{order.pk:06d}"
    order.save(update_fields=["reference"])
    OrderStatusHistory.objects.create(order=order, to_status=order.status, changed_by=user,
                                      comment="Création")
    return order


def _assert_editable(order):
    if not order.can_edit_lines:
        raise ValidationError("Seule une commande en brouillon peut être modifiée.")


@transaction.atomic
def add_line(order, product, quantity, discount_percent=Decimal("0")):
    _assert_editable(order)
    if not product.is_active:
        raise ValidationError("Cet article est inactif.")
    if quantity <= 0:
        raise ValidationError("La quantité doit être strictement positive.")
    line = order.lines.filter(product=product).first()
    total_qty = quantity + (line.quantity if line else 0)
    check_availability(product, total_qty)
    if line:
        line.quantity = total_qty
        line.discount_percent = discount_percent
        line.save()
        return line
    return OrderLine.objects.create(
        order=order, product=product, quantity=quantity, unit_price=product.unit_price,
        tax_rate=product.tax_rate.rate, discount_percent=discount_percent)


@transaction.atomic
def update_line(line, quantity, discount_percent):
    _assert_editable(line.order)
    if quantity <= 0:
        raise ValidationError("La quantité doit être strictement positive.")
    check_availability(line.product, quantity)
    line.quantity, line.discount_percent = quantity, discount_percent
    line.save()
    return line


def remove_line(line):
    _assert_editable(line.order)
    line.delete()


@transaction.atomic
def change_status(order, new_status, user, comment=""):
    instance = order
    order = Order.objects.select_for_update().get(pk=instance.pk)
    if new_status not in {s.value for s in TRANSITIONS[OrderStatus(order.status)]}:
        raise ValidationError(f"Transition impossible : {order.get_status_display()} → {new_status}.")
    if new_status == OrderStatus.CONFIRMED:
        lines = list(order.lines.select_related("product"))
        if not lines:
            raise ValidationError("Impossible de confirmer une commande vide.")
        for line in lines:
            check_availability(line.product, line.quantity)
    old = order.status
    order.status = new_status
    order.save(update_fields=["status", "updated_at"])
    OrderStatusHistory.objects.create(order=order, from_status=old, to_status=new_status,
                                      changed_by=user, comment=comment)
    instance.status = new_status  # garde l'instance de l'appelant à jour
    return order
