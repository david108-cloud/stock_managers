from django.contrib import admin

from .models import Category, Product, Supplier, TaxRate

admin.site.register([Category, Supplier, TaxRate])


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("sku", "name", "category", "unit_price", "is_active")
    search_fields = ("sku", "name")
    list_filter = ("category", "is_active")
