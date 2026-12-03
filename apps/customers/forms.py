from django import forms

from apps.accounts.models import Role, User
from apps.core.forms import BootstrapMixin

from .models import Customer


class CustomerForm(BootstrapMixin, forms.ModelForm):
    class Meta:
        model = Customer
        fields = ("name", "email", "phone", "address", "user", "is_active")
        widgets = {"address": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["user"].queryset = User.objects.filter(role=Role.CUSTOMER)
