# Synchro CRM <-> feuille

## Architecture

```
CRM (adaptateur) <-> run_sync() <-> SheetStore (onglet Closing) -> metrics -> onglets calculés
                        |
                    state.json  (dernière valeur synchronisée, par appel et par case)
```

Un passage = lecture du CRM, lecture de l'onglet Closing, fusion case par case, écriture des saisies valides dans le CRM, réécriture de l'onglet Closing (avec la colonne Sync), sauvegarde de la base, recalcul des onglets. Planifié toutes les 5 minutes (cron, service Railway, launchd).

## Cases éditables

`outcome`, `amount` (Montant), `objection`, `r2_date` (Date de R2). Tout le reste de l'onglet est en lecture seule et réécrit par la synchro.

## Fusion à 3 voies (`merge.py`)

| feuille vs base | CRM vs base | décision |
|---|---|---|
| = CRM | | rien |
| inchangée | changé | prendre le CRM |
| changée | inchangé | valider puis envoyer au CRM |
| changée | changé | conflit : le CRM gagne, la colonne Sync le dit |

## Validation

Règles dans la config (`outcomes`, `objections`, `require`, `outcome_needs_status`). Exemple : `"require": {"Perdu": ["objection"], "Signé": ["amount"], "R2": ["r2_date"]}`. Une saisie refusée n'est pas envoyée, reste affichée telle que tapée, et la colonne Sync dit pourquoi (`Refusé : « Perdu » sans objection`). Le tour suivant la reprend dès qu'elle est complète.

## Écrire votre adaptateur CRM

Sous-classer `CRMAdapter` (`scripts/salesdash/crm.py`) : `list_leads`, `list_calls`, `list_ads`, `update_call(id, fields, author)`. Formes attendues :

- lead : `id, name, created, segment, source ("pub"/"organique"), campaign, adset, ad, qualified, booked_by ("self"/"team"/"")`
- appel : `id, lead_id, date, closer, status (held/no_show/canceled/rescheduled/scheduled), outcome, amount, objection, r2_date`
- pub (par jour et par pub) : `date, campaign, adset, ad, segment, spend, impressions, clicks`

Brancher ensuite le type dans `make_crm`. Les clés (`CRM_API_TOKEN`...) viennent de l'environnement, jamais de la config.

## Onglets calculés

Dans ce dépôt, les onglets calculés sont écrits comme valeurs (robuste et testable). Dans la vraie feuille qui a tourné, les tableaux visibles étaient des formules sur des onglets `_data_*` cachés écrits par la synchro, pour qu'une saisie recalcule tout aussitôt, avec un onglet `_sync` caché pour le registre. Pour ce mode : écrire les données brutes dans `_data_*`, générer les formules en syntaxe anglaise, les passer par `formulas.to_locale`.
