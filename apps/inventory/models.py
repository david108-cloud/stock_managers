from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


class StockLevel(TimeStampedModel):
    product = models.OneToOneField("catalog.Product", on_delete=models.CASCADE,
                                   related_name="stock_level")
    quantity = models.PositiveIntegerField("quantité", default=0)

    class Meta:
        verbose_name = "niveau de stock"
        constraints = [models.CheckConstraint(condition=models.Q(quantity__gte=0), name="stock_qty_gte0")]

    def __str__(self):
        return f"{self.product} : {self.quantity}"


class StockMovement(models.Model):
    IN, OUT = "in", "out"
    TYPES = [(IN, "Entrée"), (OUT, "Sortie")]

    product = models.ForeignKey("catalog.Product", verbose_name="article", on_delete=models.PROTECT,
                                related_name="movements")
    movement_type = models.CharField("type", max_length=3, choices=TYPES)
    quantity = models.PositiveIntegerField("quantité")
    stock_after = models.PositiveIntegerField("stock après")
    reason = models.CharField("motif", max_length=200)
    reference = models.CharField("référence", max_length=60, blank=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name="utilisateur",
                             on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField("date", auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]
        verbose_name = "mouvement de stock"
        indexes = [models.Index(fields=["product", "-created_at"])]
        constraints = [models.CheckConstraint(condition=models.Q(quantity__gt=0), name="movement_qty_gt0")]

    def save(self, *args, **kwargs):
        if self.pk:
            raise ValueError("Un mouvement de stock est immuable.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValueError("Un mouvement de stock ne peut pas être supprimé.")

    def __str__(self):
        return f"{self.get_movement_type_display()} {self.quantity} × {self.product.sku}"


class StockAlert(models.Model):
    LOW, OUT = "low", "out"
    TYPES = [(LOW, "Stock faible"), (OUT, "Stock épuisé")]

    product = models.ForeignKey("catalog.Product", verbose_name="article", on_delete=models.CASCADE,
                                related_name="alerts")
    alert_type = models.CharField("type", max_length=3, choices=TYPES)
    quantity = models.PositiveIntegerField("quantité restante")
    is_resolved = models.BooleanField("résolue", default=False)
    created_at = models.DateTimeField("créée le", auto_now_add=True)
    resolved_at = models.DateTimeField("résolue le", null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "alerte de stock"
