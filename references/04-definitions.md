# Définitions

| Indicateur | Définition |
|---|---|
| Lead pub | lead dont la source est la publicité (`source = "pub"`) |
| CPL | dépense ÷ leads pub |
| Booké | lead avec un appel réservé (`booked_by` non vide) |
| Booking auto | lead qui réserve seul, sans appel de l'équipe (`booked_by = "self"`) ; `%` = bookés seuls ÷ leads |
| Coût / call | dépense ÷ leads pub bookés |
| Prospect (présence) | personne ayant au moins un appel dans la période, comptée une seule fois |
| Venu | prospect avec au moins un appel tenu dans la période |
| **No-show réel** | prospect sans aucun appel tenu et avec au moins un appel « pas venu ». Un report puis une venue n'est pas un absent. `%` = no-show ÷ (venus + no-show) |
| Appel tenu | statut `held` |
| Offre | appel tenu dont l'outcome est « Offre envoyée », « Signé » ou « Perdu » |
| Close % | signés ÷ appels tenus |
| CA signé | somme des montants des appels tenus signés |
| ROAS | CA signé ÷ dépense |
| Coût / vente | dépense ÷ signés |

Les périodes sont `[début, fin[` (fin exclue). Les semaines commencent le lundi. Une ligne Total est recalculée sur toute la plage (jamais une somme de pourcentages).

Un indicateur dépend d'une date : leads par date de création, appels par date d'appel, pub par jour de diffusion. Une vente d'aujourd'hui peut donc venir d'un lead du mois dernier : c'est voulu, et c'est pourquoi l'onglet Leads suit chaque lead de la pub à l'encaissé.
