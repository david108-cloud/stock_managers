"""Charge des données de démonstration : python manage.py seed_demo"""
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.accounts.models import Role, User
from apps.catalog.models import Category, Product, Supplier, TaxRate
from apps.customers.models import Customer
from apps.inventory.models import StockMovement
from apps.inventory.services import record_movement
from apps.orders.models import OrderStatus
from apps.orders.services import add_line, change_status, create_order
from apps.payments.models import Payment
from apps.payments.services import register_payment
from apps.sales.services import create_sale_from_order, validate_sale


class Command(BaseCommand):
    help = "Crée utilisateurs, catalogue, clients, stock et quelques ventes de démonstration."

    @transaction.atomic
    def handle(self, *args, **options):
        if Product.objects.exists():
            self.stdout.write("Données déjà présentes : rien à faire.")
            return
        admin = User.objects.create_superuser("admin", "admin@example.com", "Admin12345!")
        seller = User.objects.create_user("vendeur", "vendeur@example.com", "Vendeur12345!",
                                          role=Role.SELLER, first_name="Vanessa", last_name="Ndayi")
        cli_user = User.objects.create_user("client", "client@example.com", "Client12345!",
                                            role=Role.CUSTOMER, first_name="Claude", last_name="Niyonzima")
        tva = TaxRate.objects.create(name="TVA standard", rate=Decimal("18.00"))
        TaxRate.objects.create(name="Exonéré", rate=Decimal("0.00"))
        sup = Supplier.objects.create(name="Grossiste Central", email="contact@grossiste.example")
        data = {
            "Boissons": [("BOI-001", "Eau minérale 1,5 L", "1200", 200), ("BOI-002", "Jus d'ananas 1 L", "3500", 60)],
            "Épicerie": [("EPI-001", "Riz 5 kg", "14000", 40), ("EPI-002", "Huile de palme 1 L", "5200", 8),
                         ("EPI-003", "Sucre 1 kg", "3200", 0)],
            "Hygiène": [("HYG-001", "Savon (lot de 3)", "4500", 25)],
        }
        products = []
        for cat_name, items in data.items():
            cat = Category.objects.create(name=cat_name)
            for sku, name, price, qty in items:
                p = Product.objects.create(sku=sku, name=name, category=cat, supplier=sup,
                                           tax_rate=tva, unit_price=Decimal(price), low_stock_threshold=10)
                if qty:
                    record_movement(product=p, movement_type=StockMovement.IN, quantity=qty,
                                    reason="Stock initial", user=admin)
                products.append(p)
        c1 = Customer.objects.create(name="Claude Niyonzima", email="client@example.com", user=cli_user)
        c2 = Customer.objects.create(name="Boutique Umuco", phone="+257 79 00 00 00")
        for customer, picks, pay in [(c1, [(0, 24, 0), (2, 2, 5)], "full"), (c2, [(1, 6, 0), (5, 3, 10)], "partial")]:
            order = create_order(customer=customer, user=seller)
            for idx, qty, disc in picks:
                add_line(order, products[idx], qty, Decimal(disc))
            change_status(order, OrderStatus.CONFIRMED, seller)
            sale = create_sale_from_order(order, seller)
            validate_sale(sale, seller)
            amount = sale.net_amount if pay == "full" else (sale.net_amount / 2).quantize(Decimal("0.01"))
            register_payment(sale=sale, amount=amount, method=Payment.CASH, user=seller)
        self.stdout.write(self.style.SUCCESS(
            "Données de démonstration créées.\n  admin / Admin12345!\n  vendeur / Vendeur12345!\n  client / Client12345!"))
