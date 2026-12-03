"""Aides pour les tests."""
from decimal import Decimal

from apps.accounts.models import Role, User
from apps.catalog.models import Category, Product, TaxRate
from apps.customers.models import Customer
from apps.inventory.services import record_movement
from apps.inventory.models import StockMovement


def make_user(role=Role.SELLER, username=None):
    return User.objects.create_user(
        username=username or f"{role}_{User.objects.count()}", password="Passw0rd!x", role=role
    )


def make_product(sku="P1", price="100.00", tax="18.00", stock=10, threshold=3):
    cat, _ = Category.objects.get_or_create(name="Général")
    rate, _ = TaxRate.objects.get_or_create(name=f"TVA {tax}", defaults={"rate": Decimal(tax)})
    product = Product.objects.create(
        sku=sku, name=f"Article {sku}", category=cat, tax_rate=rate,
        unit_price=Decimal(price), low_stock_threshold=threshold,
    )
    if stock:
        record_movement(product=product, movement_type=StockMovement.IN, quantity=stock, reason="Initial")
    return product


def make_customer(name="Client Test", user=None):
    return Customer.objects.create(name=name, user=user)
