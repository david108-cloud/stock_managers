from django import forms

from apps.catalog.models import Product
from apps.core.forms import BootstrapMixin
from apps.customers.models import Customer


class OrderForm(BootstrapMixin, forms.Form):
    customer = forms.ModelChoiceField(Customer.objects.none(), label="Client")
    notes = forms.CharField(required=False, label="Notes", widget=forms.Textarea(attrs={"rows": 3}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["customer"].queryset = Customer.objects.filter(is_active=True)


class AddLineForm(BootstrapMixin, forms.Form):
    product = forms.ModelChoiceField(Product.objects.none(), label="Article")
    quantity = forms.IntegerField(min_value=1, initial=1, label="Quantité")
    discount_percent = forms.DecimalField(min_value=0, max_value=100, initial=0, decimal_places=2,
                                          max_digits=5, label="Remise (%)")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["product"].queryset = Product.objects.filter(is_active=True)


class LineUpdateForm(forms.Form):
    quantity = forms.IntegerField(min_value=1)
    discount_percent = forms.DecimalField(min_value=0, max_value=100, decimal_places=2, max_digits=5)
