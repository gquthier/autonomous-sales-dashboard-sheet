<div align="center">

<img src="https://img.shields.io/badge/VENTES-DASHBOARD_SHEET-B8893B?style=flat-square&labelColor=B8893B&color=14120E" alt="VENTES · DASHBOARD SHEET">

# Autonomous Sales Dashboard Sheet

### Une feuille de pilotage qui se remplit seule, de la pub à l'encaissé.

Dashboard, périodes, segments, campagnes, closing, closers et objectifs,<br>
alimentés par votre CRM toutes les 5 minutes, dans les deux sens pour les cases de closing.

**[Installer le skill](#installation)** · **[Lire le playbook](SKILL.md)** · **[Les pièges](references/pieges.md)**

<sub>Claude Code + Codex · 10 onglets · fusion à 3 voies · saisies validées · adaptateur CRM abstrait · démo et tests sans clé · MIT</sub>

<br><br>

<a href="https://bizos.cc"><img src="https://img.shields.io/badge/BizOS-build%20autonomous%20companies-14120E?style=for-the-badge&labelColor=14120E" alt="BizOS — build autonomous companies"></a>

<br><br>

<a href="https://x.com/gauthierthiry"><img src="https://img.shields.io/badge/@gauthierthiry-14120E?style=flat-square&logo=x&logoColor=white" alt="X"></a>
<a href="https://youtube.com/@gquthier"><img src="https://img.shields.io/badge/@gquthier-FF0000?style=flat-square&logo=youtube&logoColor=white" alt="YouTube"></a>

</div>

---

## Ce que ça fait

Les équipes commerciales tiennent leurs chiffres dans trois endroits : la pub, le CRM, une feuille remplie à la main. Ils ne concordent jamais. Ce skill garde une seule source, le CRM, et fait de la feuille un tableau de bord qui s'écrit tout seul.

- **Dashboard** : sélecteur de période et de segment, 18 chiffres clés comparés à la période précédente et colorés selon vos objectifs, 6 graphiques.
- **Hebdo, Mensuel, Jour** : indicateurs en familles repliables (Pub, Leads, Booking, Présence, Agenda, Closing, Finance, Sources).
- **Segments, Campagnes** : par niche, puis campagne > ad set > pub en lignes repliables.
- **Closing et Closers** : tous les appels et leur résultat, stats par closer façon « Closer Tracker » de Cole Gordon.
- **Leads** : de la pub à l'encaissé. **Objectifs** : cibles et projecteur CA visé > ventes > appels > leads > budget pub.
- **Synchro à deux sens** : Outcome, Montant, Objection et Date de R2 se saisissent dans la feuille ou dans le CRM. Fusion à 3 voies, le CRM gagne en conflit. Une saisie incomplète (« Perdu » sans objection) est refusée et la colonne Sync dit pourquoi.
- **Définitions justes** : no-show réel compté par prospect (un report puis venu n'est pas un absent), « booking auto » = lead qui réserve seul.

Skill voisin pour le remplissage des réservations : [autonomous-sales-tracking-sheet](https://github.com/gquthier/autonomous-sales-tracking-sheet).

## Installation

```bash
git clone https://github.com/gquthier/autonomous-sales-dashboard-sheet ~/.claude/skills/sales-dashboard-sheet
pip install openpyxl
```

Puis demandez à votre agent : « monte-moi une feuille de pilotage commercial depuis mon CRM ».

## Prérequis et clés

- Python 3.9+, `openpyxl` pour le rendu .xlsx (sinon repli JSON).
- Pour une vraie feuille : un compte Google humain (création de la feuille), un compte de service (écriture), `pip install google-auth requests`. Variables : voir `.env.example`.
- Pour votre CRM : une sous-classe de `CRMAdapter` (`references/03-synchro.md`). Aucune clé n'est jamais stockée dans le dépôt.

## Utilisation

```bash
python3 scripts/salesdash.py demo --config template/config.example.json   # démo fictive (salles de sport)
python3 scripts/salesdash.py sync --config template/config.example.json --dry-run --period week
python3 -m unittest discover -s tests -v
```

L'exemple est une enseigne de salles de sport imaginaire avec des chiffres inventés. Éditer la feuille locale (`out/sheet.json`) à la main puis relancer `sync` montre la synchro dans les deux sens, les refus et les conflits.

## Dans le dépôt

```
SKILL.md                 le playbook
references/              pièges, synchro, définitions, onglets, protocole d'essai
scripts/salesdash/       adaptateurs, fusion à 3 voies, indicateurs, rendu xlsx, traducteur de formules
template/                configuration d'exemple (fictive)
tests/                   tests à blanc
```

## Limites honnêtes

- L'adaptateur Google Sheets (`gsheets.py`) est écrit mais n'a pas été exécuté contre une vraie feuille dans ce dépôt : suivre le protocole de `references/05-test-bout-en-bout.md` sur une feuille d'essai.
- Le module de synchro d'origine vit dans un dépôt privé ; celui-ci est une réécriture générique du même principe.
- Les onglets calculés sont écrits en valeurs. La feuille réelle utilisait des formules sur des onglets `_data_*` cachés (décrit dans `references/03-synchro.md`).
- Le sélecteur de période du Dashboard est un paramètre de ligne de commande ici ; le contrôle visuel des graphiques (export PDF) reste à faire sur votre feuille.
- Une saisie dans la feuille arrive au CRM sans nom d'auteur.

## Licence

MIT, voir [LICENSE](LICENSE).
