from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from apps.core.models import TimeStampedModel
from apps.core.utils import money


class OrderStatus(models.TextChoices):
    DRAFT = "draft", "Brouillon"
    CONFIRMED = "confirmed", "Confirmée"
    PREPARING = "preparing", "En préparation"
    SHIPPED = "shipped", "Expédiée"
    COMPLETED = "completed", "Terminée"
    CANCELLED = "cancelled", "Annulée"


TRANSITIONS = {
    OrderStatus.DRAFT: {OrderStatus.CONFIRMED, OrderStatus.CANCELLED},
    OrderStatus.CONFIRMED: {OrderStatus.PREPARING, OrderStatus.CANCELLED},
    OrderStatus.PREPARING: {OrderStatus.SHIPPED, OrderStatus.CANCELLED},
    OrderStatus.SHIPPED: {OrderStatus.COMPLETED},
    OrderStatus.COMPLETED: set(),
    OrderStatus.CANCELLED: set(),
}


class Order(TimeStampedModel):
    reference = models.CharField("référence", max_length=30, unique=True, editable=False)
    customer = models.ForeignKey("customers.Customer", verbose_name="client",
                                 on_delete=models.PROTECT, related_name="orders")
    status = models.CharField("statut", max_length=12, choices=OrderStatus.choices,
                              default=OrderStatus.DRAFT, db_index=True)
    notes = models.TextField("notes", blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name="créée par",
                                   on_delete=models.SET_NULL, null=True, related_name="orders")

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "commande"

    def __str__(self):
        return self.reference

    def totals(self, lines=None):
        lines = list(self.lines.select_related("product") if lines is None else lines)
        gross = sum((l.gross for l in lines), Decimal("0"))
        discount = sum((l.discount_amount for l in lines), Decimal("0"))
        tax = sum((l.tax_amount for l in lines), Decimal("0"))
        return {"gross": gross, "discount": discount, "net_ht": gross - discount,
                "tax": tax, "total": gross - discount + tax}

    @property
    def total(self):
        return self.totals()["total"]

    @property
    def can_edit_lines(self):
        return self.status == OrderStatus.DRAFT

    @property
    def allowed_transitions(self):
        return [(s.value, s.label) for s in TRANSITIONS[OrderStatus(self.status)]]


class OrderLine(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="lines")
    product = models.ForeignKey("catalog.Product", verbose_name="article", on_delete=models.PROTECT,
                                related_name="order_lines")
    quantity = models.PositiveIntegerField("quantité")
    # Snapshots : l'historique ne change pas si le catalogue évolue.
    unit_price = models.DecimalField("prix unitaire HT", max_digits=12, decimal_places=2)
    tax_rate = models.DecimalField("taxe (%)", max_digits=5, decimal_places=2)
    discount_percent = models.DecimalField(
        "remise (%)", max_digits=5, decimal_places=2, default=Decimal("0"),
        validators=[MinValueValidator(Decimal("0")), MaxValueValidator(Decimal("100"))])

    class Meta:
        ordering = ["id"]
        constraints = [
            models.CheckConstraint(condition=models.Q(quantity__gt=0), name="orderline_qty_gt0"),
            models.CheckConstraint(condition=models.Q(discount_percent__gte=0, discount_percent__lte=100),
                                   name="orderline_discount_0_100"),
            models.UniqueConstraint(fields=["order", "product"], name="orderline_unique_product"),
        ]

    @property
    def gross(self):
        return money(self.quantity * self.unit_price)

    @property
    def discount_amount(self):
        return money(self.gross * self.discount_percent / 100)

    @property
    def net_ht(self):
        return self.gross - self.discount_amount

    @property
    def tax_amount(self):
        return money(self.net_ht * self.tax_rate / 100)

    @property
    def total(self):
        return self.net_ht + self.tax_amount


class OrderStatusHistory(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="history")
    from_status = models.CharField(max_length=12, blank=True)
    to_status = models.CharField(max_length=12)
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    comment = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at", "id"]
