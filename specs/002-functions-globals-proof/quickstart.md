# Quickstart — valider la phase 3

```bash
tools/rebuild.sh                       # pipeline complet (globales, noms de fonctions inclus)
python3 tools/coverage.py --no-append  # SC-001, SC-002
tools/run_proofs.sh                    # SC-005 : suite de preuves mwshc (exit 0)
python3 tools/name_functions.py --sample 20 --seed 2026   # SC-003 : échantillon à relire
python3 tools/check_globals.py         # SC-004 : chaque globale cohérente avec les dumps
cat symbols/image-sources.md           # SC-006
```

| Scénario | Attendu |
|---|---|
| Couverture | `named_pct` > 45 ; `semantic` ≥ 4 996 |
| Échantillon | ≥ 18/20 cohérents (relecture consignée dans `docs/12-function-names.md`) |
| Globales | ≥ 15 entrées, 0 incohérence avec les dumps |
| Preuves | ≥ 10 fonctions identiques à l'octet, ≥ 3 types d'hypothèses, ≥ 1 contre-épreuve qui échoue comme prévu |
| Image | image décodée avec différences classées à 100 %, ou rapport d'impossibilité |
| Déterminisme | deux `tools/rebuild.sh` donnent `git diff --stat symbols/` vide |
