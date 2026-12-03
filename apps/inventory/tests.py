from django.core.exceptions import ValidationError
from django.test import TestCase

from apps.core.testing import make_product, make_user
from apps.inventory.models import StockAlert, StockMovement
from apps.inventory.services import record_movement


class StockTests(TestCase):
    def setUp(self):
        self.user = make_user()
        self.p = make_product(stock=10, threshold=3)

    def test_entry_and_exit_update_stock_and_history(self):
        record_movement(product=self.p, movement_type=StockMovement.IN, quantity=5, reason="Achat", user=self.user)
        record_movement(product=self.p, movement_type=StockMovement.OUT, quantity=3, reason="Casse", user=self.user)
        self.p.refresh_from_db()
        self.assertEqual(self.p.stock_quantity, 12)
        last = StockMovement.objects.first()
        self.assertEqual((last.quantity, last.stock_after, last.user), (3, 12, self.user))
        self.assertEqual(StockMovement.objects.count(), 3)

    def test_exit_above_stock_is_blocked_and_leaves_stock_unchanged(self):
        with self.assertRaises(ValidationError):
            record_movement(product=self.p, movement_type=StockMovement.OUT, quantity=11, reason="x")
        self.p.stock_level.refresh_from_db()
        self.assertEqual(self.p.stock_level.quantity, 10)

    def test_invalid_quantity(self):
        for q in (0, -1):
            with self.assertRaises(ValidationError):
                record_movement(product=self.p, movement_type=StockMovement.IN, quantity=q, reason="x")

    def test_low_and_out_alerts_then_resolution(self):
        record_movement(product=self.p, movement_type=StockMovement.OUT, quantity=8, reason="Vente")
        self.assertEqual(StockAlert.objects.get(is_resolved=False).alert_type, StockAlert.LOW)
        record_movement(product=self.p, movement_type=StockMovement.OUT, quantity=2, reason="Vente")
        self.assertEqual(StockAlert.objects.get(is_resolved=False).alert_type, StockAlert.OUT)
        record_movement(product=self.p, movement_type=StockMovement.IN, quantity=50, reason="Réappro")
        self.assertFalse(StockAlert.objects.filter(is_resolved=False).exists())

    def test_movements_are_immutable(self):
        m = StockMovement.objects.first()
        with self.assertRaises(ValueError):
            m.delete()
        with self.assertRaises(ValueError):
            m.save()
