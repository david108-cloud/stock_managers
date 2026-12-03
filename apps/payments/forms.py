from django import forms

from apps.core.forms import BootstrapMixin

from .models import Payment


class PaymentForm(BootstrapMixin, forms.Form):
    amount = forms.DecimalField(min_value=0.01, decimal_places=2, max_digits=14, label="Montant")
    method = forms.ChoiceField(choices=Payment.METHODS, label="Moyen de paiement")
    reference = forms.CharField(max_length=60, required=False, label="Référence (n° de transaction…)")
