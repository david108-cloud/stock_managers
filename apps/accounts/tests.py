from django.test import TestCase
from django.urls import reverse

from apps.accounts.models import Role, User
from apps.core.testing import make_user


class AuthTests(TestCase):
    def test_login_valid_invalid_logout(self):
        make_user(Role.ADMIN, "boss")
        bad = self.client.post(reverse("accounts:login"), {"username": "boss", "password": "nope"})
        self.assertEqual(bad.status_code, 200)
        self.assertContains(bad, "alert-danger")
        ok = self.client.post(reverse("accounts:login"), {"username": "boss", "password": "Passw0rd!x"})
        self.assertRedirects(ok, reverse("dashboard:index"))
        self.client.post(reverse("accounts:logout"))
        self.assertEqual(self.client.get(reverse("dashboard:index")).status_code, 302)

    def test_superuser_is_admin_role(self):
        self.assertEqual(User.objects.create_superuser("su", "a@b.c", "x").role, Role.ADMIN)


class RoleAccessTests(TestCase):
    def setUp(self):
        self.admin, self.seller, self.customer = (make_user(Role.ADMIN, "a"), make_user(Role.SELLER, "s"),
                                                  make_user(Role.CUSTOMER, "c"))

    def status(self, user, name):
        self.client.force_login(user)
        return self.client.get(reverse(name)).status_code

    def test_anonymous_redirected_to_login(self):
        for name in ("dashboard:index", "catalog:product_list", "orders:order_list", "accounts:user_list"):
            r = self.client.get(reverse(name))
            self.assertEqual(r.status_code, 302)
            self.assertIn(reverse("accounts:login"), r["Location"])

    def test_admin_only_pages(self):
        self.assertEqual(self.status(self.admin, "accounts:user_list"), 200)
        self.assertEqual(self.status(self.seller, "accounts:user_list"), 403)
        self.assertEqual(self.status(self.customer, "accounts:user_list"), 403)

    def test_seller_reads_catalog_but_cannot_write(self):
        self.assertEqual(self.status(self.seller, "catalog:product_list"), 200)
        self.assertEqual(self.status(self.seller, "catalog:product_create"), 403)
        self.assertEqual(self.status(self.admin, "catalog:product_create"), 200)

    def test_customer_restrictions(self):
        for name in ("catalog:product_list", "orders:order_list", "inventory:stock_list", "payments:payment_list"):
            self.assertEqual(self.status(self.customer, name), 403, name)
        for name in ("sales:sale_list", "dashboard:index"):
            self.assertEqual(self.status(self.customer, name), 200, name)

    def test_all_main_pages_render_for_staff(self):
        self.client.force_login(self.admin)
        for name in ("dashboard:index", "catalog:product_list", "catalog:category_list", "catalog:supplier_list",
                     "catalog:taxrate_list", "customers:customer_list", "inventory:stock_list",
                     "inventory:movement_list", "inventory:movement_create", "inventory:alert_list",
                     "orders:order_list", "orders:order_create", "sales:sale_list", "payments:payment_list",
                     "accounts:user_create", "customers:customer_create"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 200, name)

    def test_password_reset_email_is_sent(self):
        from django.core import mail
        User.objects.filter(username="a").update(email="a@example.com")
        self.client.post(reverse("accounts:password_reset"), {"email": "a@example.com"})
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("/comptes/mot-de-passe/confirmer/", mail.outbox[0].body)
