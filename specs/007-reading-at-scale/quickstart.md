# Quickstart — valider la phase 8

```bash
tools/rebuild.sh ; tools/run_proofs.sh ; python3 tools/match_units.py --check
python3 tools/coverage.py --no-append ; python3 tools/check_types.py ; python3 tools/check_globals.py
```

| Scénario | Attendu |
|---|---|
| SC-001 | +75 unités ; > 5 % des octets |
| SC-002 | +1 000 noms ; > 70 % |
| SC-003 | ≥ 850 champs |
| SC-004 | ≥ 400 `void *` typés |
| SC-005 | ≥ 306 globales |
| SC-006 | point fixe ≤ 3 passages |
