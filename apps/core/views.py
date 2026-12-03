"""Vues génériques : liste (recherche, filtres, tri, pagination) et CRUD."""
from datetime import datetime

from django.contrib import messages
from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import ProtectedError, Q
from django.shortcuts import redirect
from django.urls import path, reverse, reverse_lazy
from django.utils import timezone
from django.utils.formats import localize
from django.views.generic import CreateView, DeleteView, ListView, UpdateView

from apps.accounts.models import Role

from .permissions import RoleRequiredMixin


def resolve(obj, dotted):
    value = obj
    for part in dotted.split("."):
        if value is None:
            return None
        value = getattr(value, part, None)
        if callable(value):
            value = value()
    return value


def display(value):
    if value is None or value == "":
        return "—"
    if isinstance(value, bool):
        return "Oui" if value else "Non"
    if isinstance(value, datetime):
        value = timezone.localtime(value)
    return localize(value)


class BaseListView(RoleRequiredMixin, ListView):
    template_name = "core/list.html"
    paginate_by = 15
    title = ""
    columns = ()  # (libellé, attribut[, clé_de_tri])
    search_fields = ()
    filters = ()  # (param, libellé, lookup|None, choix|callable)
    prefix = None  # "catalog:product" => boutons modifier / supprimer
    write_roles = (Role.ADMIN,)
    detail_url_name = None
    create_url_name = None
    create_label = "Ajouter"

    def _columns(self):
        return [c if len(c) == 3 else (*c, None) for c in self.columns]

    def get_queryset(self):
        qs = super().get_queryset()
        q = self.request.GET.get("q", "").strip()
        if q and self.search_fields:
            cond = Q()
            for field in self.search_fields:
                cond |= Q(**{f"{field}__icontains": q})
            qs = qs.filter(cond)
        for param, _label, lookup, _choices in self.filters:
            value = self.request.GET.get(param)
            if value and lookup:
                qs = qs.filter(**{lookup: value})
        allowed = {c[2] for c in self._columns() if c[2]}
        sort = self.request.GET.get("sort", "")
        if sort.lstrip("-") in allowed:
            qs = qs.order_by(sort)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        cols = self._columns()
        params = self.request.GET.copy()
        params.pop("page", None)
        ctx["querystring"] = params.urlencode() + "&" if params else ""
        no_sort = params.copy()
        no_sort.pop("sort", None)
        base = no_sort.urlencode()
        current = self.request.GET.get("sort", "")
        headers = []
        for label, _attr, key in cols:
            link, direction = None, ""
            if key:
                nxt = f"-{key}" if current == key else key
                link = f"?{base + '&' if base else ''}sort={nxt}"
                direction = "asc" if current == key else "desc" if current == f"-{key}" else ""
            headers.append({"label": label, "link": link, "dir": direction})
        rows = []
        for obj in ctx["object_list"]:
            links = {}
            if self.detail_url_name:
                links["detail"] = reverse(self.detail_url_name, args=[obj.pk])
            if self.prefix:
                links["edit"] = reverse(f"{self.prefix}_update", args=[obj.pk])
                links["delete"] = reverse(f"{self.prefix}_delete", args=[obj.pk])
            rows.append((obj, [display(resolve(obj, a)) for _l, a, _k in cols], links))
        controls = []
        for param, label, _lookup, choices in self.filters:
            choices = choices() if callable(choices) else choices
            controls.append(
                {"param": param, "label": label, "choices": list(choices),
                 "current": self.request.GET.get(param, "")}
            )
        ctx.update(
            title=self.title, headers=headers, rows=rows, filter_controls=controls,
            search_enabled=bool(self.search_fields), q=self.request.GET.get("q", ""),
            can_write=self.request.user.role in self.write_roles,
            create_url=reverse(self.create_url_name) if self.create_url_name else None,
            create_label=self.create_label,
        )
        return ctx


def _delete_form_valid(self, form):
    obj = self.object
    url = self.get_success_url()
    if obj == self.request.user:
        messages.error(self.request, "Vous ne pouvez pas supprimer votre propre compte.")
    elif hasattr(obj, "is_active"):
        obj.is_active = False
        obj.save()
        messages.success(self.request, f"« {obj} » a été désactivé (suppression logique).")
    else:
        try:
            obj.delete()
            messages.success(self.request, "Élément supprimé.")
        except ProtectedError:
            messages.error(self.request, "Suppression impossible : cet élément est utilisé ailleurs.")
    return redirect(url)


def make_crud(model, form_class, *, app, base, slug, title, columns, search_fields=(),
              read_roles=None, write_roles=(Role.ADMIN,), filters=(), select_related=(),
              update_form_class=None):
    """Génère liste / création / modification / suppression pour un modèle."""
    prefix = f"{app}:{base}"
    list_url = reverse_lazy(f"{prefix}_list")
    name = model.__name__
    List = type(f"{name}List", (BaseListView,), dict(
        queryset=model.objects.select_related(*select_related), title=title, columns=columns,
        search_fields=search_fields, filters=filters, prefix=prefix, write_roles=write_roles,
        allowed_roles=read_roles, create_url_name=f"{prefix}_create",
    ))
    common = dict(model=model, template_name="core/form.html", allowed_roles=write_roles,
                  success_url=list_url)
    Create = type(f"{name}Create", (RoleRequiredMixin, SuccessMessageMixin, CreateView), dict(
        common, form_class=form_class, success_message="Enregistrement créé.",
        extra_context={"title": f"Nouveau — {title}", "cancel_url": list_url}))
    Update = type(f"{name}Update", (RoleRequiredMixin, SuccessMessageMixin, UpdateView), dict(
        common, form_class=update_form_class or form_class, success_message="Modifications enregistrées.",
        extra_context={"title": f"Modifier — {title}", "cancel_url": list_url}))
    Delete = type(f"{name}Delete", (RoleRequiredMixin, DeleteView), dict(
        model=model, template_name="core/confirm_delete.html", allowed_roles=write_roles,
        success_url=list_url, form_valid=_delete_form_valid,
        extra_context={"cancel_url": list_url}))
    root = f"{slug}/" if slug else ""
    return [
        path(root, List.as_view(), name=f"{base}_list"),
        path(f"{root}nouveau/", Create.as_view(), name=f"{base}_create"),
        path(f"{root}<int:pk>/modifier/", Update.as_view(), name=f"{base}_update"),
        path(f"{root}<int:pk>/supprimer/", Delete.as_view(), name=f"{base}_delete"),
    ]
