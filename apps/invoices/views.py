import logging

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect

from apps.accounts.models import Role
from apps.core.permissions import role_required
from apps.sales.selectors import sales_for_user

from .services import build_invoice_pdf, get_or_create_invoice

logger = logging.getLogger(__name__)


@role_required(Role.ADMIN, Role.SELLER, Role.CUSTOMER)
def invoice_pdf(request, sale_pk):
    """Accès limité aux ventes visibles par l'utilisateur (sinon 404)."""
    sale = get_object_or_404(sales_for_user(request.user), pk=sale_pk)
    try:
        invoice = get_or_create_invoice(sale)
        pdf = build_invoice_pdf(invoice)
    except ValidationError as exc:
        messages.error(request, exc.messages[0])
        return redirect("sales:sale_detail", pk=sale.pk)
    except Exception:  # noqa: BLE001
        logger.exception("Échec de génération de la facture pour la vente %s", sale.pk)
        messages.error(request, "La facture n'a pas pu être générée. Réessayez ou contactez l'administrateur.")
        return redirect("sales:sale_detail", pk=sale.pk)
    response = HttpResponse(pdf, content_type="application/pdf")
    response["Content-Disposition"] = f'attachment; filename="{invoice.number}.pdf"'
    return response
