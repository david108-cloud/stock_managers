from decimal import Decimal

from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from apps.core.models import TimeStampedModel
from apps.core.utils import money


class Category(TimeStampedModel):
    name = models.CharField("nom", max_length=100, unique=True)
    description = models.TextField("description", blank=True)
    is_active = models.BooleanField("actif", default=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "catégorie"

    def __str__(self):
        return self.name


class Supplier(TimeStampedModel):
    name = models.CharField("nom", max_length=150, unique=True)
    email = models.EmailField("e-mail", blank=True)
    phone = models.CharField("téléphone", max_length=30, blank=True)
    address = models.TextField("adresse", blank=True)
    is_active = models.BooleanField("actif", default=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "fournisseur"

    def __str__(self):
        return self.name


class TaxRate(TimeStampedModel):
    name = models.CharField("libellé", max_length=50, unique=True)
    rate = models.DecimalField(
        "taux (%)", max_digits=5, decimal_places=2,
        validators=[MinValueValidator(Decimal("0")), MaxValueValidator(Decimal("100"))],
    )
    is_active = models.BooleanField("actif", default=True)

    class Meta:
        ordering = ["rate"]
        verbose_name = "taux de taxe"
        constraints = [
            models.CheckConstraint(condition=models.Q(rate__gte=0, rate__lte=100), name="taxrate_0_100")
        ]

    def __str__(self):
        return f"{self.name} ({self.rate} %)"


class Product(TimeStampedModel):
    sku = models.CharField("référence", max_length=40, unique=True)
    name = models.CharField("nom", max_length=200)
    description = models.TextField("description", blank=True)
    category = models.ForeignKey(Category, verbose_name="catégorie", on_delete=models.PROTECT,
                                 related_name="products")
    supplier = models.ForeignKey(Supplier, verbose_name="fournisseur", on_delete=models.SET_NULL,
                                 null=True, blank=True, related_name="products")
    tax_rate = models.ForeignKey(TaxRate, verbose_name="taxe", on_delete=models.PROTECT,
                                 related_name="products")
    unit_price = models.DecimalField("prix unitaire HT", max_digits=12, decimal_places=2,
                                     validators=[MinValueValidator(Decimal("0"))])
    low_stock_threshold = models.PositiveIntegerField("seuil de stock faible", default=5)
    is_active = models.BooleanField("actif", default=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "article"
        indexes = [models.Index(fields=["name"])]
        constraints = [models.CheckConstraint(condition=models.Q(unit_price__gte=0), name="product_price_gte0")]

    def __str__(self):
        return f"{self.sku} — {self.name}"

    @property
    def price_incl_tax(self):
        return money(self.unit_price * (1 + self.tax_rate.rate / 100))

    @property
    def stock_quantity(self):
        level = getattr(self, "stock_level", None)
        return level.quantity if level else 0

    @property
    def stock_status(self):
        qty = self.stock_quantity
        if qty == 0:
            return "Épuisé"
        return "Faible" if qty <= self.low_stock_threshold else "OK"
