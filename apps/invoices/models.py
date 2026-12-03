from django.db import models


class Invoice(models.Model):
    sale = models.OneToOneField("sales.Sale", verbose_name="vente", on_delete=models.PROTECT,
                                related_name="invoice")
    number = models.CharField("numéro", max_length=30, unique=True)
    issued_at = models.DateTimeField("émise le", auto_now_add=True)

    class Meta:
        ordering = ["-issued_at"]
        verbose_name = "facture"

    def __str__(self):
        return self.number
