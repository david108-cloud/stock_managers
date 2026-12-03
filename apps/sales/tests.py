from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from apps.core.testing import make_customer, make_product, make_user
from apps.invoices.services import build_invoice_pdf, get_or_create_invoice
from apps.orders.models import OrderStatus
from apps.orders.services import add_line, change_status, create_order
from apps.payments.models import Payment
from apps.payments.services import register_payment
from apps.sales.models import Sale
from apps.sales.services import cancel_sale, create_sale_from_order, validate_sale


class SaleFlowTests(TestCase):
    def setUp(self):
        self.seller = make_user()
        self.customer = make_customer()
        self.p = make_product("A", price="100.00", tax="18.00", stock=10)
        self.order = create_order(customer=self.customer, user=self.seller)
        add_line(self.order, self.p, 4)
        change_status(self.order, OrderStatus.CONFIRMED, self.seller)
        self.sale = create_sale_from_order(self.order, self.seller)

    def test_sale_has_associations_and_amounts(self):
        s = self.sale
        self.assertEqual((s.customer, s.seller, s.order), (self.customer, self.seller, self.order))
        self.assertEqual((s.gross_amount, s.tax_amount, s.net_amount),
                         (Decimal("400.00"), Decimal("72.00"), Decimal("472.00")))

    def test_one_sale_per_order(self):
        with self.assertRaises(ValidationError):
            create_sale_from_order(self.order, self.seller)

    def test_validation_updates_stock_and_cannot_be_repeated(self):
        validate_sale(self.sale, self.seller)
        self.p.stock_level.refresh_from_db()
        self.assertEqual(self.p.stock_level.quantity, 6)
        with self.assertRaises(ValidationError):
            validate_sale(self.sale, self.seller)
        self.p.stock_level.refresh_from_db()
        self.assertEqual(self.p.stock_level.quantity, 6)

    def test_validation_rolls_back_when_stock_missing(self):
        from apps.inventory.models import StockMovement
        from apps.inventory.services import record_movement
        record_movement(product=self.p, movement_type=StockMovement.OUT, quantity=8, reason="Casse")
        with self.assertRaises(ValidationError):
            validate_sale(self.sale, self.seller)
        self.sale.refresh_from_db()
        self.assertEqual(self.sale.status, Sale.PENDING)

    def test_cancel_restores_stock(self):
        validate_sale(self.sale, self.seller)
        cancel_sale(self.sale, self.seller)
        self.p.stock_level.refresh_from_db()
        self.assertEqual(self.p.stock_level.quantity, 10)


class PaymentAndInvoiceTests(TestCase):
    def setUp(self):
        self.seller = make_user()
        self.customer_user = make_user("customer", "cli1")
        self.customer = make_customer(user=self.customer_user)
        self.p = make_product("A", price="100.00", tax="0.00", stock=10)
        order = create_order(customer=self.customer, user=self.seller)
        add_line(order, self.p, 3)  # 300
        change_status(order, OrderStatus.CONFIRMED, self.seller)
        self.sale = create_sale_from_order(order, self.seller)

    def pay(self, amount):
        return register_payment(sale=self.sale, amount=Decimal(amount), method=Payment.CARD, user=self.seller)

    def test_payment_requires_validated_sale(self):
        with self.assertRaises(ValidationError):
            self.pay("10")

    def test_partial_multiple_full_and_status(self):
        validate_sale(self.sale, self.seller)
        self.assertEqual(self.sale.payment_status, "unpaid")
        self.pay("100")
        self.assertEqual((self.sale.payment_status, self.sale.amount_due), ("partial", Decimal("200.00")))
        self.pay("200")
        self.assertEqual((self.sale.payment_status, self.sale.amount_due), ("paid", Decimal("0.00")))

    def test_invalid_payments_rejected(self):
        validate_sale(self.sale, self.seller)
        for bad in ("0", "-5", "300.01"):
            with self.assertRaises(ValidationError):
                self.pay(bad)
        self.assertEqual(self.sale.payments.count(), 0)

    def test_four_payment_methods_available(self):
        self.assertEqual({m for m, _ in Payment.METHODS}, {"cash", "card", "transfer", "online"})

    def test_invoice_requires_validated_sale(self):
        with self.assertRaises(ValidationError):
            get_or_create_invoice(self.sale)

    def test_invoice_pdf_unique_number_and_access(self):
        validate_sale(self.sale, self.seller)
        self.pay("100")
        inv = get_or_create_invoice(self.sale)
        self.assertEqual(get_or_create_invoice(self.sale).pk, inv.pk)
        self.assertTrue(inv.number.startswith("FAC-"))
        self.assertTrue(build_invoice_pdf(inv).startswith(b"%PDF"))
        url = reverse("invoices:invoice_pdf", args=[self.sale.pk])
        self.client.force_login(self.seller)
        r = self.client.get(url)
        self.assertEqual((r.status_code, r["Content-Type"]), (200, "application/pdf"))
        self.client.force_login(self.customer_user)
        self.assertEqual(self.client.get(url).status_code, 200)
        self.client.force_login(make_user("customer", "other"))
        self.assertEqual(self.client.get(url).status_code, 404)
        self.client.logout()
        self.assertEqual(self.client.get(url).status_code, 302)
