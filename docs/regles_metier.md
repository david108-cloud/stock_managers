# Règles métier (décisions figées)

| Sujet | Décision |
|---|---|
| Prix | Saisis **HT**. Taxe par article (`TaxRate`), TTC = HT × (1 + taux). |
| Remise | **Par ligne de commande**, en pourcentage (0 à 100). |
| Arrondi | 2 décimales, arrondi commercial, **par ligne** puis somme. |
| Snapshot | Prix, taxe et remise sont copiés dans la ligne : le catalogue peut changer sans altérer l'historique. |
| Stock | Décrémenté à la **validation de la vente** (pas à la confirmation de commande). |
| Stock négatif | **Interdit** (contrainte en base + contrôle de service). |
| Disponibilité | Contrôlée à l'ajout d'une ligne, à la confirmation et à la validation de la vente. |
| Paiement | Ne peut jamais dépasser le reste dû. Uniquement sur vente **validée**. |
| Statut de paiement | Calculé : `impayée` (0 payé), `partielle`, `payée` (payé ≥ net). |
| Suppression | Logique (`is_active`) pour articles, clients, fournisseurs, taxes, utilisateurs. |
| Mouvements de stock | Immuables (ni modification ni suppression). |
| Facture | Une par vente validée, numéro `FAC-AAAA-000123`, PDF généré à la volée. |

## Statuts de commande
`brouillon → confirmée → en préparation → expédiée → terminée` ; `annulée` possible avant l'expédition.
Seul le brouillon est modifiable. Chaque changement est historisé.

## Rôles
| Fonction | Admin | Vendeur | Client |
|---|:-:|:-:|:-:|
| Utilisateurs, taxes, catégories, fournisseurs, articles (écriture) | ✔ | lecture | ✘ |
| Clients | ✔ | ✔ | ✘ |
| Stock, mouvements, alertes | ✔ | ✔ | ✘ |
| Commandes | toutes | les siennes | ✘ |
| Ventes, paiements | toutes | les siennes | ses achats (lecture) |
| Facture PDF | toutes | les siennes | les siennes |
| Tableau de bord | global (filtre vendeur) | ses chiffres | ses achats |
