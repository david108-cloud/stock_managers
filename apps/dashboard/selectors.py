from datetime import timedelta
from decimal import Decimal

from django.db.models import Count, DecimalField, ExpressionWrapper, F, Sum, Value
from django.db.models.functions import Coalesce, TruncDate
from django.utils import timezone

from apps.accounts.models import Role
from apps.inventory.models import StockAlert
from apps.orders.models import OrderLine
from apps.payments.models import Payment
from apps.sales.models import Sale
from apps.sales.selectors import sales_for_user

DEC = DecimalField(max_digits=16, decimal_places=2)
ZERO = Value(Decimal("0.00"), output_field=DEC)
LINE_NET = ExpressionWrapper(
    F("quantity") * F("unit_price") * (Value(Decimal("100")) - F("discount_percent")) / Value(Decimal("100")),
    output_field=DEC)


def _f(value):
    return float(value or 0)


def build_dashboard(user, days=30, seller_id=None):
    since = timezone.now() - timedelta(days=days)
    sales = sales_for_user(user).filter(status=Sale.VALIDATED, validated_at__gte=since)
    if user.role == Role.ADMIN and seller_id:
        sales = sales.filter(seller_id=seller_id)
    agg = sales.aggregate(revenue=Sum("net_amount"), count=Count("id"))
    payments = Payment.objects.filter(sale__in=sales)
    paid = payments.aggregate(t=Sum("amount"))["t"] or Decimal("0")
    revenue = agg["revenue"] or Decimal("0")
    unpaid_count = (sales.annotate(paid=Coalesce(Sum("payments__amount"), ZERO, output_field=DEC))
                    .filter(paid__lt=F("net_amount")).count())
    lines = OrderLine.objects.filter(order__sale__in=sales)

    data = {
        "kpis": {"revenue": _f(revenue), "sales_count": agg["count"], "paid": _f(paid),
                 "outstanding": _f(revenue - paid), "unpaid_count": unpaid_count},
        "daily": [{"label": r["day"].strftime("%d/%m"), "value": _f(r["total"])}
                  for r in sales.annotate(day=TruncDate("validated_at")).values("day")
                  .annotate(total=Sum("net_amount")).order_by("day")],
        "by_category": [{"label": r["name"], "value": _f(r["total"])}
                        for r in lines.values(name=F("product__category__name"))
                        .annotate(total=Sum(LINE_NET)).order_by("-total")],
        "top_products": [{"label": r["name"], "value": r["qty"]}
                         for r in lines.values(name=F("product__name"))
                         .annotate(qty=Sum("quantity")).order_by("-qty")[:5]],
        "by_method": [{"label": dict(Payment.METHODS)[r["method"]], "value": _f(r["total"])}
                      for r in payments.values("method").annotate(total=Sum("amount")).order_by("-total")],
        "stock": None,
    }
    if user.role in (Role.ADMIN, Role.SELLER):
        alerts = StockAlert.objects.filter(is_resolved=False)
        data["stock"] = {"low": alerts.filter(alert_type=StockAlert.LOW).count(),
                         "out": alerts.filter(alert_type=StockAlert.OUT).count()}
    return data
