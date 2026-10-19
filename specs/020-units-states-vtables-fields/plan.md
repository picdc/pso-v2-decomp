# Implementation Plan: Phase 21

Quatre sous-agents, copies `build/ghidra-p21-1..4`. Consignes communes dans
`build/agents/common.txt` (hors `/tmp`, qui a été vidé par un redémarrage en phase 20).
- US1 unités : `tests/mwshc/`, `symbols/proofs.csv`, `docs/93-units-14.md` ;
- US2 noms : `build/p21-us2/names.csv` et `sdk-names.csv` (fusion par l'agent principal),
  `docs/94-states-roles.md` ;
- US3 vtables : `symbols/analysis-classes.csv`, `symbols/slot-names.csv`, `docs/95-classes-slots-5.md` ;
- US4 champs : `symbols/analysis-fields.csv`, `docs/96-field-roles-10.md`.
Tous : `docs/45` (ajouts) ; `python3 tools/check_proofs_symbols.py -v` pour vérifier les noms.
