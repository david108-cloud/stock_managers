from apps.accounts.models import Role

from .models import Sale


def sales_for_user(user):
    """Admin : tout ; vendeur : ses ventes ; client : ses achats."""
    qs = Sale.objects.select_related("customer", "seller", "order")
    if user.role == Role.ADMIN:
        return qs
    if user.role == Role.SELLER:
        return qs.filter(seller=user)
    return qs.filter(customer__user=user)
