# Quickstart — valider la phase 5

```bash
tools/rebuild.sh                       # 2 à 3 passages jusqu'au point fixe
python3 tools/coverage.py --no-append  # SC-004
python3 tools/class_layouts.py --stats # SC-001 : champs nommés
python3 tools/gen_sources.py --check   # SC-003 : part rangée par plage brute
```

| Scénario | Attendu |
|---|---|
| SC-001 | ≥ 500 champs nommés ; échantillon 20 relu ≥ 18 |
| SC-002 | ≥ 30 tables dans `symbols/data-tables.csv`, toutes vérifiées |
| SC-003 | code du jeu « plage brute » < 20 % |
| SC-004 | `named_pct` > 60 ; échantillon de propagation ≥ 18/20 |
| SC-005 | point fixe en ≤ 3 passages |
