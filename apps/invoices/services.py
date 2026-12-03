from io import BytesIO
from xml.sax.saxutils import escape

from django.conf import settings
from django.core.exceptions import ValidationError
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from apps.sales.models import Sale

from .models import Invoice


def get_or_create_invoice(sale):
    if sale.status != Sale.VALIDATED:
        raise ValidationError("Une facture ne peut être émise que pour une vente validée.")
    invoice, _ = Invoice.objects.get_or_create(
        sale=sale, defaults={"number": f"FAC-{timezone.now():%Y}-{sale.pk:06d}"})
    return invoice


def _fmt(value):
    cur = settings.COMPANY["currency"]
    return f"{value:,.2f}".replace(",", " ") + f" {cur}"


def build_invoice_pdf(invoice) -> bytes:
    """Génère le PDF à la volée : il reflète toujours les paiements enregistrés."""
    sale, company = invoice.sale, settings.COMPANY
    customer = sale.customer
    styles = getSampleStyleSheet()
    small = ParagraphStyle("small", parent=styles["Normal"], fontSize=9, leading=12)
    h1 = ParagraphStyle("h1", parent=styles["Title"], alignment=0, fontSize=20)
    p = lambda text, st=small: Paragraph(escape(str(text)).replace("\n", "<br/>"), st)  # noqa: E731

    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=18 * mm, bottomMargin=18 * mm, title=f"Facture {invoice.number}")
    story = [Paragraph(f"FACTURE {escape(invoice.number)}", h1)]
    head = Table([[
        [p(company["name"], styles["Heading4"]), p(f"{company['address']}\n{company['email']}\n{company['phone']}")],
        [p("Facturé à", styles["Heading4"]),
         p(f"{customer.name}\n{customer.address}\n{customer.email}\n{customer.phone}".strip())],
        [p(f"Date : {timezone.localtime(invoice.issued_at):%d/%m/%Y}\nVente : {sale.reference}\n"
           f"Commande : {sale.order.reference}\nVendeur : {sale.seller.get_full_name() or sale.seller.username}")],
    ]], colWidths=[60 * mm, 60 * mm, 54 * mm])
    head.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP")]))
    story += [head, Spacer(1, 8 * mm)]

    rows = [["Article", "Qté", "PU HT", "Remise", "Taxe", "Total TTC"]]
    for l in sale.order.lines.select_related("product"):
        rows.append([p(l.product.name), l.quantity, _fmt(l.unit_price), f"{l.discount_percent} %",
                     f"{l.tax_rate} %", _fmt(l.total)])
    table = Table(rows, colWidths=[62 * mm, 14 * mm, 28 * mm, 18 * mm, 16 * mm, 36 * mm], repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#12343b")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f5f5")]),
        ("LINEBELOW", (0, -1), (-1, -1), 0.5, colors.grey)]))
    story += [table, Spacer(1, 6 * mm)]

    net_ht = sale.gross_amount - sale.discount_amount
    totals = [["Montant brut HT", _fmt(sale.gross_amount)], ["Remises", "- " + _fmt(sale.discount_amount)],
              ["Total HT", _fmt(net_ht)], ["Taxes", _fmt(sale.tax_amount)],
              ["Total TTC", _fmt(sale.net_amount)], ["Déjà payé", _fmt(sale.amount_paid)],
              ["Reste à payer", _fmt(sale.amount_due)]]
    t2 = Table(totals, colWidths=[40 * mm, 40 * mm], hAlign="RIGHT")
    t2.setStyle(TableStyle([("ALIGN", (1, 0), (1, -1), "RIGHT"), ("FONTSIZE", (0, 0), (-1, -1), 9),
                            ("FONTNAME", (0, 4), (-1, 4), "Helvetica-Bold"),
                            ("FONTNAME", (0, 6), (-1, 6), "Helvetica-Bold")]))
    story.append(t2)

    payments = list(sale.payments.all().order_by("paid_at"))
    if payments:
        story += [Spacer(1, 6 * mm), p("Paiements reçus", styles["Heading4"])]
        prow = [["Date", "Moyen", "Référence", "Montant"]] + [
            [f"{timezone.localtime(x.paid_at):%d/%m/%Y}", x.get_method_display(), x.reference or "—",
             _fmt(x.amount)] for x in payments]
        pt = Table(prow, colWidths=[30 * mm, 40 * mm, 60 * mm, 40 * mm])
        pt.setStyle(TableStyle([("FONTSIZE", (0, 0), (-1, -1), 9), ("ALIGN", (3, 0), (3, -1), "RIGHT"),
                                ("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.grey)]))
        story.append(pt)
    doc.build(story)
    return buf.getvalue()
