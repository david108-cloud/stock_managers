# Gestion de stock — Django

Application de gestion de stock, commandes, ventes, paiements et factures PDF, avec tableau de bord et trois rôles (Admin, Vendeur, Client).

## Installation

```bash
python -m venv .venv
source .venv/bin/activate            # Windows : .venv\Scripts\activate
pip install -r requirements/dev.txt
cp .env.example .env                 # optionnel : exporter les variables
python manage.py migrate
python manage.py seed_demo           # données de démonstration (optionnel)
python manage.py createsuperuser     # ou utiliser le compte admin de seed_demo
python manage.py runserver
```

Ouvrir http://127.0.0.1:8000 — comptes de démonstration : `admin / Admin12345!`, `vendeur / Vendeur12345!`, `client / Client12345!` (à supprimer hors démo).

## Tests et qualité

```bash
DJANGO_SETTINGS_MODULE=config.settings.test python manage.py test
coverage run manage.py test && coverage report
ruff check .
```

## Production
Définir `DJANGO_SETTINGS_MODULE=config.settings.prod`, `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS`, puis `python manage.py collectstatic`.
Sauvegarde SQLite : copier `db.sqlite3` à froid (ou `sqlite3 db.sqlite3 ".backup sauvegarde.db"`), stocker hors du serveur, chiffrer les copies.

## Documentation
- `docs/architecture.md` — structure et principes
- `docs/regles_metier.md` — règles de prix, stock, paiements, rôles
