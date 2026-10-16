# Quickstart — valider la phase 6

```bash
tools/rebuild.sh                       # 2 à 3 passages jusqu'au point fixe
tools/run_proofs.sh                    # SC-001 : fonctions recompilées
python3 tools/coverage.py --no-append  # SC-002 (named_pct), matched, matched_bytes_pct
python3 tools/class_layouts.py --stats # SC-003 : champs nommés
python3 tools/check_globals.py         # SC-004 : 0 erreur
```

| Scénario | Attendu |
|---|---|
| SC-001 | ≥ 100 fonctions recompilées ; ≥ 3 nouvelles contre-épreuves |
| SC-002 | ≥ 400 noms `analysis` ; `named_pct` > 61 ; échantillon ≥ 18/20 |
| SC-003 | ≥ 500 champs nommés ; ≥ 60 noms de type remplacés ; échantillon ≥ 18/20 |
| SC-004 | ≥ 150 globales ; `check_globals` à 0 ; échantillon ≥ 18/20 |
| SC-005 | point fixe en ≤ 3 passages |
