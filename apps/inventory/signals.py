from django.db.models.signals import post_save
from django.dispatch import receiver


@receiver(post_save, sender="catalog.Product")
def create_stock_level(sender, instance, created, **kwargs):
    if created:
        from .models import StockLevel

        StockLevel.objects.get_or_create(product=instance)
