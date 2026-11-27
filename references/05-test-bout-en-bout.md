# Test de bout en bout

## À blanc (sans clé)

```bash
python3 scripts/salesdash.py demo --config template/config.example.json      # CRM fictif + feuille locale + .xlsx
python3 scripts/salesdash.py sync --config template/config.example.json --dry-run
python3 -m unittest discover -s tests -v
```

## Sur une vraie feuille (protocole utilisé le 27/11)

Toujours sur une base jetable et une feuille d'essai, jamais sur les vraies.

1. Créer la feuille avec le compte humain, la partager au compte de service (piège 6).
2. Remplir une base de CRM jetable (quelques dizaines d'appels).
3. Passage 1 : l'onglet Closing se remplit, les indicateurs se calculent.
4. Sens feuille -> CRM : saisir `Perdu` + objection `Prix` sur un appel tenu ; au passage suivant, le CRM la porte.
5. Sens CRM -> feuille : modifier un outcome dans le CRM ; il apparaît dans la feuille.
6. Refus : saisir `Perdu` sans objection ; la colonne Sync affiche le motif, le CRM reste intact ; compléter l'objection, la saisie passe.
7. Conflit : modifier la même case des deux côtés entre deux passages ; le CRM gagne et Sync le signale.
8. Export PDF de chaque onglet, contrôle visuel (couleurs, graphiques, colonnes).
9. Supprimer la base et la feuille d'essai.

Les étapes 4 à 7 sont couvertes à blanc par `tests/test_salesdash.py::EndToEnd` avec les adaptateurs fictifs.
