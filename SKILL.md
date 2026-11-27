---
name: sales-dashboard-sheet
description: Construit une Google Sheet de pilotage commercial et publicitaire qui se remplit seule depuis un CRM, synchronisée toutes les 5 minutes dans les deux sens pour les cases de closing. Onglets Dashboard, Hebdo, Mensuel, Jour, Segments, Campagnes, Closing, Closers, Leads et Objectifs avec projecteur. Fusion à 3 voies, saisies incomplètes refusées avec la raison dans une colonne Sync, no-show compté par prospect. Inspiré des feuilles de suivi publicitaire et du Closer Tracker de Cole Gordon. Utiliser pour "tableau de bord commercial", "feuille de pilotage", "tracker de closing", "dashboard ads et ventes", "sync CRM Google Sheet", "closer tracker", "sales dashboard sheet".
---

# Feuille de pilotage commercial et publicitaire qui se remplit seule

Le CRM sait déjà tout : d'où vient le lead, s'il a réservé, s'il est venu, ce que le closer a conclu. La pub sait ce qu'elle a coûté. Ce skill met les deux dans une seule feuille qui se met à jour toute seule, et laisse le closer corriger quatre cases (Outcome, Montant, Objection, Date de R2) dans la feuille OU dans le CRM.

Skill voisin : [autonomous-sales-tracking-sheet](https://github.com/gquthier/autonomous-sales-tracking-sheet) remplit les réservations (outil de rendez-vous vers feuille). Celui-ci prend la suite : pilotage, closing et publicité.

À lire avant de toucher à une vraie feuille :

| Fichier | À lire pour |
|---|---|
| `references/pieges.md` | les 13 pièges rencontrés, le plus précieux |
| `references/03-synchro.md` | fusion à 3 voies, validation, écrire son adaptateur CRM |
| `references/04-definitions.md` | no-show réel, booking auto, toutes les formules |
| `references/02-onglets.md` | les 10 onglets et la charte |
| `references/05-test-bout-en-bout.md` | le protocole d'essai sur base jetable |

## Playbook

### 1. Cadrer (config)

Copier `template/config.example.json`. Tout le métier est là : segments (niches, offres, zones), closers, issues d'appel (`outcomes`), objections, règles de saisie (`require`), objectifs (`goals`, avec le sens `higher`/`lower`), cible du projecteur. L'exemple est fictif (une enseigne de salles de sport). Ne rien coder en dur.

### 2. Brancher le CRM

Écrire une sous-classe de `CRMAdapter` (`scripts/salesdash/crm.py`) : leads, appels, dépenses pub par jour et par pub, et `update_call(id, champs, auteur)`. Commencer par `JsonCRM` pour tout voir tourner : `python3 scripts/salesdash.py demo --config template/config.example.json`. Les clés viennent de l'environnement (`.env.example`).

### 3. Créer la feuille

Avec le compte Google humain, puis la partager en éditeur au compte de service : un compte de service au quota Drive à 0 ne peut pas créer de fichier. Feuille en locale fr_FR : traduire les formules (`formulas.py`).

### 4. Construire les onglets

Valeurs d'abord, graphiques ensuite (des graphiques sur plages vides perdent leurs couleurs et leurs types). Pas de fusion à cheval sur des colonnes figées. En-têtes de 2 à 3 mots, familles de colonnes repliables, cases saisissables en jaune pâle. Détail dans `references/02-onglets.md`.

### 5. Synchroniser toutes les 5 minutes

`run_sync()` : lit le CRM et l'onglet Closing, fusionne case par case avec la dernière valeur synchronisée comme base (le CRM gagne en conflit), valide les saisies de la feuille, n'envoie au CRM que les saisies complètes, écrit la colonne Sync, recalcule les onglets. Une saisie incomplète (par exemple « Perdu » sans objection) est refusée et expliquée dans Sync, sans toucher au CRM.

### 6. Tester sur une base jetable

Les deux sens prouvés, un refus, un conflit : `references/05-test-bout-en-bout.md`. À blanc : `--dry-run` n'écrit ni le CRM, ni la feuille, ni l'état, seulement un .xlsx de contrôle.

### 7. Contrôle visuel puis mise en service

Export PDF de chaque onglet, regarder les pages. Prévenir l'équipe : trier l'onglet Closing directement est annulé par la synchro (utiliser une vue filtrée), et une saisie faite dans la feuille arrive au CRM sans nom d'auteur.

## Commandes

```bash
python3 scripts/salesdash.py demo --config template/config.example.json
python3 scripts/salesdash.py sync --config template/config.example.json --dry-run --period week
python3 -m unittest discover -s tests -v
```

## Limites

Voir le README : l'adaptateur Google Sheets n'a pas été testé contre une vraie feuille dans ce dépôt, les onglets calculés y sont écrits en valeurs, le sélecteur du Dashboard est un paramètre de ligne de commande.
