# Quickstart — valider la phase 10

```bash
tools/rebuild.sh ; tools/run_proofs.sh ; python3 tools/match_units.py --check
python3 tools/coverage.py --no-append ; python3 tools/check_types.py ; python3 tools/check_globals.py
```

| Scénario | Attendu |
|---|---|
| SC-001 | +50 unités ≥ 2 fonctions ; +250 à la main ; > 6 % hors familles |
| SC-002 | +1 000 noms ; > 78 % |
| SC-003 | ≥ 120 slots ; ≥ 800 `_vNN` remplacés |
| SC-004 | toutes les contradictions ont un statut ; ≥ 80 % corrigées |
| SC-005 | +400 champs |
| SC-006 | point fixe ≤ 3 passages |
