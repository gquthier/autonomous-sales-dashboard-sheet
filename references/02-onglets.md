# Les onglets

| Onglet | Contenu |
|---|---|
| Dashboard | sélecteur de période (semaine / mois / dates) et de segment, 18 chiffres clés comparés à la période précédente et colorés selon les objectifs, 6 graphiques |
| Hebdo / Mensuel / Jour | une ligne par période, indicateurs en familles repliables (Pub, Leads, Booking, Présence, Agenda, Closing, Finance, Sources), ligne Total |
| Segments | mêmes indicateurs, une ligne par segment (niche, offre, zone) |
| Campagnes | campagne > ad set > pub, lignes repliables (niveaux de plan) |
| Closing | tous les appels et leur résultat ; 4 cases éditables jaunes ; colonne Sync |
| Closers | stats par closer façon « Closer Tracker » : appels, tenus, show, offres, signés, close %, CA, panier, objection n°1 |
| Leads | un lead par ligne, de la pub à l'encaissé |
| Objectifs | cible par indicateur avec statut, et projecteur : CA visé > ventes > appels > leads > budget pub |

## Charte

Bandeau titre marine, en-têtes de famille colorés par famille, lignes alternées blanc / gris bleuté, cases saisissables jaune pâle, bon / moyen / mauvais en vert / ambre / rouge pâle, quadrillage masqué. Aucun texte d'explication dans la feuille : en-têtes de 2 à 3 mots.

## Dashboard

Le sélecteur se règle par `--period week|month` et `--segment` en ligne de commande (la feuille Google réelle utilisait des listes déroulantes lues par des formules). Une tuile = libellé, valeur (colorée selon l'objectif de la config), écart relatif à la période précédente de même durée.

## Projecteur

`projector()` remonte l'entonnoir avec les taux observés sur la période (panier, close %, show %, booking %, CPL), ou des valeurs de repli de la config : ventes = CA ÷ panier ; appels tenus = ventes ÷ close % ; bookés = tenus ÷ show % ; leads = bookés ÷ booking % ; budget = leads × CPL.
