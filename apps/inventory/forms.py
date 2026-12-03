from django import forms

from apps.catalog.models import Product
from apps.core.forms import BootstrapMixin

from .models import StockMovement


class MovementForm(BootstrapMixin, forms.Form):
    product = forms.ModelChoiceField(Product.objects.none(), label="Article")
    movement_type = forms.ChoiceField(choices=StockMovement.TYPES, label="Type")
    quantity = forms.IntegerField(min_value=1, label="Quantité")
    reason = forms.CharField(max_length=200, label="Motif")
    reference = forms.CharField(max_length=60, required=False, label="Référence (bon, facture…)")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["product"].queryset = Product.objects.filter(is_active=True)
