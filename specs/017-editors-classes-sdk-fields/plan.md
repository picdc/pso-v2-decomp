# Implementation Plan: Phase 18

Quatre sous-agents, copies `build/ghidra-p18-1..4`.
- US1 unités : `tests/mwshc/`, `symbols/proofs.csv`, `tools/match_*.py`, `docs/80-units-11.md` ;
- US2 zone SDK : `build/p18-us2/names.csv` (fusion par l'agent principal dans
  `symbols/sdk-analysis-names.csv`), `tools/match_sdk_libs.py` si besoin, `docs/81-sdk-residue-2.md` ;
- US3 classes : `symbols/analysis-classes.csv`, `symbols/slot-names.csv`, en-têtes `@unit` des
  fichiers `tests/mwshc/units/vt8C*.cpp` concernés (coordonné avec US1), `docs/82-classes-slots-4.md` ;
- US4 champs : `symbols/analysis-fields.csv`, `docs/83-field-roles-8.md`.
Tous : `docs/45` (ajouts).
