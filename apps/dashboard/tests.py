from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from apps.core.testing import make_customer, make_product, make_user
from apps.orders.models import OrderStatus
from apps.orders.services import add_line, change_status, create_order
from apps.payments.models import Payment
from apps.payments.services import register_payment
from apps.sales.services import create_sale_from_order, validate_sale


class DashboardTests(TestCase):
    def setUp(self):
        self.s1, self.s2 = make_user("seller", "s1"), make_user("seller", "s2")
        self.cu = make_user("customer", "cu")
        self.customer = make_customer(user=self.cu)
        self.p = make_product("A", price="100.00", tax="0.00", stock=50)
        for seller, qty in ((self.s1, 2), (self.s2, 5)):
            o = create_order(customer=self.customer, user=seller)
            add_line(o, self.p, qty)
            change_status(o, OrderStatus.CONFIRMED, seller)
            sale = create_sale_from_order(o, seller)
            validate_sale(sale, seller)
            if seller == self.s1:
                register_payment(sale=sale, amount=Decimal("50"), method=Payment.CASH, user=seller)

    def data(self, user, **params):
        self.client.force_login(user)
        return self.client.get(reverse("dashboard:data"), params).json()

    def test_seller_sees_only_own_figures(self):
        d = self.data(self.s1)
        self.assertEqual((d["kpis"]["revenue"], d["kpis"]["paid"], d["kpis"]["outstanding"]), (200.0, 50.0, 150.0))
        self.assertEqual(d["kpis"]["unpaid_count"], 1)

    def test_admin_sees_all_and_can_filter_by_seller(self):
        admin = make_user("admin", "boss")
        self.assertEqual(self.data(admin)["kpis"]["revenue"], 700.0)
        self.assertEqual(self.data(admin, seller=self.s2.pk)["kpis"]["revenue"], 500.0)
        d = self.data(admin)
        self.assertEqual(d["by_category"][0]["value"], 700.0)
        self.assertEqual(d["top_products"][0]["value"], 7)
        self.assertEqual(d["by_method"][0]["label"], "Espèces")

    def test_customer_sees_own_purchases_without_stock(self):
        d = self.data(self.cu)
        self.assertEqual(d["kpis"]["revenue"], 700.0)
        self.assertIsNone(d["stock"])

    def test_empty_period_and_bad_params_do_not_fail(self):
        empty = make_user("seller", "nobody")
        d = self.data(empty, days="abc", seller="x")
        self.assertEqual((d["kpis"]["revenue"], d["daily"], d["by_category"]), (0.0, [], []))
