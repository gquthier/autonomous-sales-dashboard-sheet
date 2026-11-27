# Pièges rencontrés (le plus précieux du skill)

Chacun a coûté du temps lors du vrai déploiement. Lisez cette page avant de toucher à une vraie feuille.

## Construction de la feuille

1. **Graphiques créés sur des plages vides = couleurs et types perdus.** Créer un graphique avant d'avoir écrit les valeurs fait retomber les séries sur les couleurs par défaut, et le type combiné (barres + courbe sur axe droit) saute. Ordre obligatoire : écrire les valeurs, puis créer ou corriger les graphiques (`updateChart`) en dernier. `scripts/salesdash/xlsx.py` le respecte (`_charts` est appelé après tout le reste). Dans Google Sheets, relancer le build qui recrée les graphiques une fois les onglets remplis.
2. **Fusion de cellules à cheval sur des colonnes figées : impossible.** Les en-têtes de famille (Pub, Leads, Booking...) se fusionnent donc à partir de la première colonne non figée. Figer seulement la colonne des libellés, et ne jamais fusionner à travers la frontière du gel.
3. **Locale fr_FR : les formules cassent.** La feuille attend `;` comme séparateur d'arguments et `,` comme décimale. Une formule écrite en syntaxe anglaise (`=SUMIFS(A:A,B:B,">0")`) est rejetée ou mal lue, y compris dans les règles de mise en forme conditionnelle. Écrire tout en syntaxe anglaise dans le code et passer par un traducteur (`scripts/salesdash/formulas.py`, testé) au moment d'envoyer. Ne pas toucher aux chaînes entre guillemets ni aux noms d'onglets entre apostrophes.
4. **Le contrôle visuel se fait par export PDF.** Lire les valeurs par l'API ne dit rien d'une couleur perdue, d'un graphique vide ou d'une colonne tronquée. Exporter la feuille en PDF (`/export?format=pdf&gid=...`) et regarder les pages. En local, ouvrir le .xlsx dans un tableur.
5. **Quota Sheets** : lectures limitées par minute et partagées avec les autres services du même projet. Regrouper en `batchUpdate` / `values:batchUpdate`, réessayer avec attente sur 429.

## Comptes Google

6. **Un compte de service avec un quota Drive à 0 ne peut pas créer de fichier.** L'erreur arrive à la création, pas à l'écriture. Créer la feuille avec le compte humain, puis la partager en éditeur au compte de service. Le compte de service écrit ensuite sans problème.

## Synchro

7. **Trier directement l'onglet Closing est annulé par la synchro suivante.** La synchro réécrit les lignes dans son propre ordre. Pour trier ou filtrer : une vue filtrée (Données > Vues de filtre), jamais un tri de l'onglet.
8. **Une saisie faite dans la feuille arrive au CRM sans nom d'auteur.** La synchro écrit avec son propre compte technique ; le CRM ne sait pas qui a tapé. Si l'historique du CRM compte, saisir plutôt dans le CRM, ou ajouter une colonne « Saisi par » alimentée par l'historique des versions de la feuille. L'adaptateur de démo l'illustre (`updated_by: null`, `updated_via: "sheet"`).
9. **Saisie incomplète : refuser, ne pas deviner.** « Perdu » sans objection, « Signé » sans montant, « R2 » sans date : la saisie n'est PAS envoyée, la case reste telle que tapée et la colonne Sync dit pourquoi. Sinon le CRM se remplit de lignes inexploitables et les statistiques de closing deviennent fausses.
10. **Fusion à 3 voies, sinon des écrasements silencieux.** Comparer feuille et CRM seulement fait perdre la dernière saisie de l'un des deux côtés. Garder la dernière valeur synchronisée (la base) et décider case par case ; en conflit, le CRM gagne.
11. **La base n'avance pas sur une saisie refusée.** Sinon la saisie refusée serait prise au tour suivant pour la valeur « déjà synchronisée » et jamais corrigée ni signalée.

## Définitions qui faussent les chiffres

12. **No-show réel compté par prospect.** Un prospect qui rate un premier appel, reporte puis vient n'est pas un absent. Compter les lignes d'appel donne un taux de no-show gonflé. Voir `04-definitions.md`.
13. **« Booking auto » ≠ appel booké.** C'est le lead qui réserve seul, sans appel de l'équipe. Mélanger les deux fausse le coût par call et la charge de l'équipe.
