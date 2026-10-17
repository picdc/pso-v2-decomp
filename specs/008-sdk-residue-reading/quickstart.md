# Quickstart — valider la phase 9

```bash
tools/rebuild.sh ; tools/run_proofs.sh ; python3 tools/match_units.py --check
python3 tools/coverage.py --no-append ; python3 tools/class_layouts.py --check
```

| Scénario | Attendu |
|---|---|
| SC-001 | +60 unités ; +250 à la main ; > 6,5 % (> 5 % hors familles) |
| SC-002 | +1 000 noms ; > 75 % |
| SC-003 | ≥ 1 403 champs |
| SC-004 | ≥ 250 fonctions SDK |
| SC-005 | point fixe ≤ 3 passages |
