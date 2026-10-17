# Quickstart — valider la phase 12

```bash
tools/rebuild.sh ; tools/run_proofs.sh ; python3 tools/match_units.py --check
python3 tools/progress.py --check ; KATANA_INCLUDE=/inexistant python3 tools/infer_signatures.py --check
```

| Scénario | Attendu |
|---|---|
| SC-001 | +40 unités ; > 9 % des octets ; statut de `r3ide` |
| SC-002 | +1 000 noms ; > 88 % |
| SC-003 | +400 champs |
| SC-004 | +60 vtables ; +100 `_vNN` |
| SC-005 | contradictions avec statut, ≥ 80 % corrigées ; sdk.h affiné |
| SC-006 | point fixe ≤ 3 passages |
