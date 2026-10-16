# Quickstart — valider la phase 7

```bash
tools/rebuild.sh                       # point fixe en ≤ 3 passages, sans étape manuelle
tools/run_proofs.sh                    # SC-001
python3 tools/match_units.py           # SC-001 : unités complètes
python3 tools/coverage.py --no-append  # SC-002, SC-003 (typed), matched_bytes_pct, units_complete
python3 tools/check_types.py           # SC-003 : 0 erreur
```

| Scénario | Attendu |
|---|---|
| SC-001 | ≥ 3 unités complètes ; ≥ 250 nouvelles fonctions à la main ; > 3 % des octets |
| SC-002 | ≥ 800 nouveaux noms ; `named_pct` > 65 ; 2 échantillons ≥ 18/20 |
| SC-003 | `typed` ≥ 1 092 ; `check_types` à 0 ; échantillon ≥ 18/20 |
| SC-004 | 9 points avec statut ; ≥ 7 corrigés |
| SC-005 | point fixe en ≤ 3 passages |
