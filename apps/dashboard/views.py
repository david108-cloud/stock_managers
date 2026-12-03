from django.http import JsonResponse
from django.views.generic import TemplateView

from apps.accounts.models import Role, User
from apps.core.permissions import RoleRequiredMixin

from .selectors import build_dashboard

PERIODS = [(7, "7 jours"), (30, "30 jours"), (90, "90 jours"), (365, "12 mois")]


def _params(request):
    try:
        days = int(request.GET.get("days", 30))
    except ValueError:
        days = 30
    days = days if days in dict(PERIODS) else 30
    seller = request.GET.get("seller")
    return days, int(seller) if seller and seller.isdigit() else None


class DashboardView(RoleRequiredMixin, TemplateView):
    template_name = "dashboard/index.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        user = self.request.user
        ctx.update(periods=PERIODS, is_admin=user.role == Role.ADMIN,
                   is_staff=user.role in (Role.ADMIN, Role.SELLER),
                   sellers=User.objects.filter(role__in=[Role.ADMIN, Role.SELLER], is_active=True))
        return ctx


class DashboardDataView(RoleRequiredMixin, TemplateView):
    def get(self, request, *args, **kwargs):
        days, seller = _params(request)
        return JsonResponse(build_dashboard(request.user, days, seller))
