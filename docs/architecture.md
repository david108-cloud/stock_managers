# Architecture

```
config/         settings (base/dev/test/prod), urls, wsgi/asgi
apps/
  core/         TimeStampedModel, formulaires Bootstrap, permissions, vues CRUD génériques, utilitaires
  accounts/     User (rôle), connexion, réinitialisation du mot de passe, gestion des utilisateurs
  catalog/      Category, Supplier, TaxRate, Product
  customers/    Customer
  inventory/    StockLevel, StockMovement (immuable), StockAlert, services transactionnels
  orders/       Order, OrderLine (snapshots), OrderStatusHistory, services
  sales/        Sale, services (créer / valider / annuler), selectors (visibilité par rôle)
  payments/     Payment, service register_payment
  invoices/     Invoice, génération PDF (ReportLab)
  dashboard/    selectors d'agrégation + endpoint JSON + Chart.js
templates/  static/
```

## Principes
- **Vues minces**, logique d'écriture dans `services.py` (transactions `atomic` + `select_for_update`), lectures dans `selectors.py`.
- **Intégrité en base** : `CheckConstraint` (quantités, prix, remises, montants), `UniqueConstraint`, `on_delete=PROTECT` sur les données financières.
- **Sécurité** : `RoleRequiredMixin` / `@role_required` ; non connecté → connexion, rôle interdit → 403, objet hors périmètre → 404.
- **Flux principal** : Commande (brouillon → confirmée) → Vente (en attente) → validation (sortie de stock) → Paiements → Facture PDF.

## Choix techniques
Python 3.11+, Django 5.x, SQLite, Bootstrap 5 (CDN), JavaScript natif, Chart.js 4 (CDN), ReportLab.
Tests : runner Django (`manage.py test`), couverture avec `coverage`.

## Conventions
Noms d'apps et modèles en anglais, libellés et messages en français ; `ruff` pour le style ; une migration par changement de modèle, jamais éditée après fusion.
