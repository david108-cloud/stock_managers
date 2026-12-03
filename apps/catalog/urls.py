from apps.accounts.models import Role
from apps.core.views import make_crud

from .forms import CategoryForm, ProductForm, SupplierForm, TaxRateForm
from .models import Category, Product, Supplier, TaxRate

app_name = "catalog"
READ = (Role.ADMIN, Role.SELLER)  # le vendeur consulte, l'admin gère
ACTIVE = [("1", "Actif"), ("0", "Inactif")]

urlpatterns = (
    make_crud(
        Product, ProductForm, app=app_name, base="product", slug="articles", title="Articles",
        read_roles=READ, select_related=("category", "tax_rate", "stock_level"),
        search_fields=("sku", "name"),
        columns=(("Réf.", "sku", "sku"), ("Article", "name", "name"),
                 ("Catégorie", "category.name", "category__name"),
                 ("Prix HT", "unit_price", "unit_price"), ("Taxe", "tax_rate"),
                 ("Stock", "stock_quantity"), ("Actif", "is_active")),
        filters=(
            ("category", "Catégorie", "category_id",
             lambda: Category.objects.values_list("pk", "name")),
            ("supplier", "Fournisseur", "supplier_id",
             lambda: Supplier.objects.values_list("pk", "name")),
            ("active", "Statut", "is_active", ACTIVE),
        ),
    )
    + make_crud(Category, CategoryForm, app=app_name, base="category", slug="categories",
                title="Catégories", read_roles=READ, search_fields=("name",),
                columns=(("Nom", "name", "name"), ("Description", "description"), ("Actif", "is_active")))
    + make_crud(Supplier, SupplierForm, app=app_name, base="supplier", slug="fournisseurs",
                title="Fournisseurs", read_roles=READ, search_fields=("name", "email"),
                columns=(("Nom", "name", "name"), ("E-mail", "email"), ("Téléphone", "phone"),
                         ("Actif", "is_active")))
    + make_crud(TaxRate, TaxRateForm, app=app_name, base="taxrate", slug="taxes", title="Taxes",
                read_roles=READ, columns=(("Libellé", "name", "name"), ("Taux (%)", "rate", "rate"),
                                          ("Actif", "is_active")))
)
