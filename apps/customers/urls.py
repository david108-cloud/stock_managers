from apps.accounts.models import Role
from apps.core.views import make_crud

from .forms import CustomerForm
from .models import Customer

app_name = "customers"

urlpatterns = make_crud(
    Customer, CustomerForm, app=app_name, base="customer", slug="", title="Clients",
    read_roles=(Role.ADMIN, Role.SELLER), write_roles=(Role.ADMIN, Role.SELLER),
    search_fields=("name", "email", "phone"),
    columns=(("Nom", "name", "name"), ("E-mail", "email", "email"), ("Téléphone", "phone"),
             ("Actif", "is_active")),
    filters=(("active", "Statut", "is_active", [("1", "Actif"), ("0", "Inactif")]),),
)
