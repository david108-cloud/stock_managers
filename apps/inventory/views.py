from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import F
from django.urls import reverse_lazy
from django.views.generic import FormView

from apps.accounts.models import Role
from apps.catalog.models import Category, Product
from apps.core.permissions import RoleRequiredMixin
from apps.core.views import BaseListView

from .forms import MovementForm
from .models import StockAlert, StockMovement
from .services import record_movement

STAFF = (Role.ADMIN, Role.SELLER)


class StockListView(BaseListView):
    queryset = Product.objects.filter(is_active=True).select_related("category", "stock_level")
    title = "Niveaux de stock"
    allowed_roles = STAFF
    write_roles = STAFF
    create_url_name = "inventory:movement_create"
    create_label = "Nouveau mouvement"
    search_fields = ("sku", "name")
    columns = (("Réf.", "sku", "sku"), ("Article", "name", "name"),
               ("Catégorie", "category.name", "category__name"),
               ("Stock", "stock_quantity"), ("Seuil", "low_stock_threshold", "low_stock_threshold"),
               ("État", "stock_status"))
    filters = (
        ("category", "Catégorie", "category_id", lambda: Category.objects.values_list("pk", "name")),
        ("status", "État", None, [("ok", "OK"), ("low", "Faible"), ("out", "Épuisé")]),
    )

    def get_queryset(self):
        qs = super().get_queryset()
        status = self.request.GET.get("status")
        if status == "out":
            qs = qs.filter(stock_level__quantity=0)
        elif status == "low":
            qs = qs.filter(stock_level__quantity__gt=0,
                           stock_level__quantity__lte=F("low_stock_threshold"))
        elif status == "ok":
            qs = qs.filter(stock_level__quantity__gt=F("low_stock_threshold"))
        return qs


class MovementListView(BaseListView):
    queryset = StockMovement.objects.select_related("product", "user")
    title = "Historique des mouvements"
    allowed_roles = STAFF
    write_roles = STAFF
    create_url_name = "inventory:movement_create"
    create_label = "Nouveau mouvement"
    search_fields = ("product__name", "product__sku", "reason", "reference")
    columns = (("Date", "created_at", "created_at"), ("Article", "product"),
               ("Type", "get_movement_type_display", "movement_type"),
               ("Quantité", "quantity", "quantity"), ("Stock après", "stock_after"),
               ("Motif", "reason"), ("Utilisateur", "user"))
    filters = (("type", "Type", "movement_type", StockMovement.TYPES),)


class AlertListView(BaseListView):
    queryset = StockAlert.objects.select_related("product")
    title = "Alertes de stock"
    allowed_roles = STAFF
    columns = (("Date", "created_at", "created_at"), ("Article", "product"),
               ("Alerte", "get_alert_type_display"), ("Restant", "quantity"),
               ("Résolue", "is_resolved"))
    filters = (("resolved", "Statut", "is_resolved", [("0", "Ouvertes"), ("1", "Résolues")]),)

    def get_queryset(self):
        qs = super().get_queryset()
        if "resolved" not in self.request.GET:  # par défaut : alertes ouvertes
            qs = qs.filter(is_resolved=False)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        for c in ctx["filter_controls"]:
            if c["param"] == "resolved" and "resolved" not in self.request.GET:
                c["current"] = "0"
        return ctx


class MovementCreateView(RoleRequiredMixin, FormView):
    allowed_roles = STAFF
    form_class = MovementForm
    template_name = "core/form.html"
    success_url = reverse_lazy("inventory:movement_list")
    extra_context = {"title": "Enregistrer un mouvement de stock",
                     "cancel_url": reverse_lazy("inventory:stock_list")}

    def get_initial(self):
        return {"product": self.request.GET.get("product")}

    def form_valid(self, form):
        try:
            record_movement(**form.cleaned_data, user=self.request.user)
        except ValidationError as exc:
            form.add_error(None, exc)
            return self.form_invalid(form)
        messages.success(self.request, "Mouvement enregistré.")
        return super().form_valid(form)
