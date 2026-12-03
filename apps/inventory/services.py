"""Toute modification de stock passe par record_movement (transactionnel)."""
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from .models import StockAlert, StockLevel, StockMovement


@transaction.atomic
def record_movement(*, product, movement_type, quantity, reason, user=None, reference=""):
    if quantity is None or quantity <= 0:
        raise ValidationError("La quantité doit être strictement positive.")
    level, _ = StockLevel.objects.select_for_update().get_or_create(product=product)
    if movement_type == StockMovement.IN:
        new_qty = level.quantity + quantity
    elif movement_type == StockMovement.OUT:
        if quantity > level.quantity:
            raise ValidationError(
                f"Stock insuffisant pour « {product.name} » : {level.quantity} disponible(s), "
                f"{quantity} demandé(s)."
            )
        new_qty = level.quantity - quantity
    else:
        raise ValidationError("Type de mouvement invalide.")
    level.quantity = new_qty
    level.save(update_fields=["quantity", "updated_at"])
    product.stock_level = level  # évite un cache périmé sur l'instance passée
    movement = StockMovement.objects.create(
        product=product, movement_type=movement_type, quantity=quantity, stock_after=new_qty,
        reason=reason, reference=reference, user=user,
    )
    sync_alerts(product, new_qty)
    return movement


def sync_alerts(product, qty):
    wanted = None
    if qty == 0:
        wanted = StockAlert.OUT
    elif qty <= product.low_stock_threshold:
        wanted = StockAlert.LOW
    open_alerts = StockAlert.objects.filter(product=product, is_resolved=False)
    stale = open_alerts.exclude(alert_type=wanted) if wanted else open_alerts
    stale.update(is_resolved=True, resolved_at=timezone.now())
    if wanted and not open_alerts.filter(alert_type=wanted).exists():
        StockAlert.objects.create(product=product, alert_type=wanted, quantity=qty)


def check_availability(product, quantity):
    available = StockLevel.objects.filter(product=product).values_list("quantity", flat=True).first() or 0
    if quantity > available:
        raise ValidationError(
            f"Stock insuffisant pour « {product.name} » : {available} disponible(s), {quantity} demandé(s)."
        )
