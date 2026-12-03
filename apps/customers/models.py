from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel


class Customer(TimeStampedModel):
    name = models.CharField("nom", max_length=150)
    email = models.EmailField("e-mail", blank=True)
    phone = models.CharField("téléphone", max_length=30, blank=True)
    address = models.TextField("adresse", blank=True)
    user = models.OneToOneField(settings.AUTH_USER_MODEL, verbose_name="compte utilisateur",
                                on_delete=models.SET_NULL, null=True, blank=True,
                                related_name="customer_profile")
    is_active = models.BooleanField("actif", default=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "client"
        indexes = [models.Index(fields=["name"])]

    def __str__(self):
        return self.name
