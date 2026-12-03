from django.conf import settings
from django.db import models
from django.utils import timezone


class Payment(models.Model):
    CASH, CARD, TRANSFER, ONLINE = "cash", "card", "transfer", "online"
    METHODS = [(CASH, "Espèces"), (CARD, "Carte bancaire"), (TRANSFER, "Virement"), (ONLINE, "En ligne")]

    sale = models.ForeignKey("sales.Sale", verbose_name="vente", on_delete=models.PROTECT,
                             related_name="payments")
    amount = models.DecimalField("montant", max_digits=14, decimal_places=2)
    method = models.CharField("moyen de paiement", max_length=10, choices=METHODS)
    reference = models.CharField("référence", max_length=60, blank=True)
    paid_at = models.DateTimeField("date", default=timezone.now)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, verbose_name="enregistré par",
                             on_delete=models.SET_NULL, null=True)

    class Meta:
        ordering = ["-paid_at", "-id"]
        verbose_name = "paiement"
        indexes = [models.Index(fields=["method"])]
        constraints = [models.CheckConstraint(condition=models.Q(amount__gt=0), name="payment_amount_gt0")]

    def __str__(self):
        return f"{self.amount} ({self.get_method_display()})"
