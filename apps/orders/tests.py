from decimal import Decimal

from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.core.testing import make_customer, make_product, make_user
from apps.orders.models import OrderStatus
from apps.orders.services import add_line, change_status, create_order, remove_line, update_line


class OrderTests(TestCase):
    def setUp(self):
        self.user = make_user()
        self.customer = make_customer()
        self.p1 = make_product("A", price="100.00", tax="18.00", stock=10)
        self.p2 = make_product("B", price="50.00", tax="0.00", stock=5)
        self.order = create_order(customer=self.customer, user=self.user)

    def test_totals_with_discount_and_tax(self):
        add_line(self.order, self.p1, 2, Decimal("10"))   # 200 - 20 = 180 HT, taxe 32.40
        add_line(self.order, self.p2, 1)                  # 50 HT, taxe 0
        t = self.order.totals()
        self.assertEqual(t["gross"], Decimal("250.00"))
        self.assertEqual(t["discount"], Decimal("20.00"))
        self.assertEqual(t["tax"], Decimal("32.40"))
        self.assertEqual(t["total"], Decimal("262.40"))

    def test_totals_recomputed_after_update_and_remove(self):
        line = add_line(self.order, self.p1, 2)
        update_line(line, 3, Decimal("0"))
        self.assertEqual(self.order.totals()["total"], Decimal("354.00"))
        remove_line(line)
        self.assertEqual(self.order.totals()["total"], Decimal("0"))

    def test_price_snapshot_is_kept(self):
        add_line(self.order, self.p1, 1)
        self.p1.unit_price = Decimal("999.00")
        self.p1.save()
        self.assertEqual(self.order.lines.get().unit_price, Decimal("100.00"))

    def test_empty_order_cannot_be_confirmed(self):
        with self.assertRaises(ValidationError):
            change_status(self.order, OrderStatus.CONFIRMED, self.user)

    def test_invalid_quantity_and_stock_shortage(self):
        with self.assertRaises(ValidationError):
            add_line(self.order, self.p1, 0)
        with self.assertRaises(ValidationError):
            add_line(self.order, self.p2, 6)

    def test_status_transitions(self):
        add_line(self.order, self.p1, 1)
        with self.assertRaises(ValidationError):
            change_status(self.order, OrderStatus.SHIPPED, self.user)
        for s in (OrderStatus.CONFIRMED, OrderStatus.PREPARING, OrderStatus.SHIPPED, OrderStatus.COMPLETED):
            change_status(self.order, s, self.user)
        self.assertEqual(self.order.history.count(), 5)
        with self.assertRaises(ValidationError):
            change_status(self.order, OrderStatus.CANCELLED, self.user)

    def test_confirmed_order_is_locked(self):
        add_line(self.order, self.p1, 1)
        change_status(self.order, OrderStatus.CONFIRMED, self.user)
        with self.assertRaises(ValidationError):
            add_line(self.order, self.p2, 1)
