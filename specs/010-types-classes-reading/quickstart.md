# Quickstart — valider la phase 11

```bash
tools/rebuild.sh ; tools/run_proofs.sh ; python3 tools/match_units.py --check
python3 tools/progress.py --check ; python3 tools/check_types.py ; python3 tools/check_globals.py
```

| Scénario | Attendu |
|---|---|
| SC-001 | ≥ 100 vtables nommées ; 8C052284 corrigé |
| SC-002 | +1 000 noms ; > 84 % |
| SC-003 | +400 pointeurs typés |
| SC-004 | +150 `_vNN` remplacés ; +20 unités ; P2.11 et P6.9 prouvés |
| SC-005 | builds de `mwshc` essayés sur §9 ; en-têtes SDK hors dépôt |
| SC-006 | point fixe ≤ 3 passages |
