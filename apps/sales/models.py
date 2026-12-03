from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import Sum

from apps.core.models import TimeStampedModel


class Sale(TimeStampedModel):
    PENDING, VALIDATED, CANCELLED = "pending", "validated", "cancelled"
    STATUSES = [(PENDING, "En attente"), (VALIDATED, "Validée"), (CANCELLED, "Annulée")]

    reference = models.CharField("référence", max_length=30, unique=True, editable=False)
    order = models.OneToOneField("orders.Order", verbose_name="commande", on_delete=models.PROTECT,
                                 related_name="sale")
    customer = models.ForeignKey("customers.Customer", verbose_name="client", on_delete=models.PROTECT,
                                 related_name="sales")
    seller = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name="vendeur", on_delete=models.PROTECT,
                               related_name="sales")
    status = models.CharField("statut", max_length=10, choices=STATUSES, default=PENDING, db_index=True)
    gross_amount = models.DecimalField("montant brut HT", max_digits=14, decimal_places=2)
    discount_amount = models.DecimalField("remises", max_digits=14, decimal_places=2)
    tax_amount = models.DecimalField("taxes", max_digits=14, decimal_places=2)
    net_amount = models.DecimalField("montant net TTC", max_digits=14, decimal_places=2)
    validated_at = models.DateTimeField("validée le", null=True, blank=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "vente"
        constraints = [models.CheckConstraint(condition=models.Q(net_amount__gte=0), name="sale_net_gte0")]

    def __str__(self):
        return self.reference

    @property
    def amount_paid(self):
        return self.payments.aggregate(t=Sum("amount"))["t"] or Decimal("0.00")

    @property
    def amount_due(self):
        return self.net_amount - self.amount_paid

    @property
    def payment_status(self):
        paid = self.amount_paid
        if paid <= 0:
            return "unpaid"
        return "paid" if paid >= self.net_amount else "partial"

    @property
    def payment_status_label(self):
        return {"unpaid": "Impayée", "partial": "Partiellement payée", "paid": "Payée"}[self.payment_status]
