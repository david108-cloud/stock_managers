from django import forms

from apps.core.forms import BootstrapMixin

from .models import Category, Product, Supplier, TaxRate


class CategoryForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Category
        fields = ("name", "description", "is_active")
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}


class SupplierForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Supplier
        fields = ("name", "email", "phone", "address", "is_active")
        widgets = {"address": forms.Textarea(attrs={"rows": 3})}


class TaxRateForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = TaxRate
        fields = ("name", "rate", "is_active")


class ProductForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Product
        fields = ("sku", "name", "description", "category", "supplier", "tax_rate",
                  "unit_price", "low_stock_threshold", "is_active")
        widgets = {"description": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].queryset = Category.objects.filter(is_active=True)
        self.fields["supplier"].queryset = Supplier.objects.filter(is_active=True)
        self.fields["tax_rate"].queryset = TaxRate.objects.filter(is_active=True)
