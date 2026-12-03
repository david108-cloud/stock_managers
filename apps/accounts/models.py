from django.contrib.auth.models import AbstractUser
from django.db import models


class Role(models.TextChoices):
    ADMIN = "admin", "Administrateur"
    SELLER = "seller", "Vendeur"
    CUSTOMER = "customer", "Client"


class User(AbstractUser):
    role = models.CharField("rôle", max_length=10, choices=Role.choices, default=Role.CUSTOMER)
    phone = models.CharField("téléphone", max_length=30, blank=True)

    def save(self, *args, **kwargs):
        if self.is_superuser:
            self.role = Role.ADMIN
        super().save(*args, **kwargs)

    class Meta:
        ordering = ["username"]
        verbose_name = "utilisateur"
        verbose_name_plural = "utilisateurs"
