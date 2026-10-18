# Implementation Plan: Phase 15

Cinq sous-agents, copies `build/ghidra-p15-1..5`.
- US1 îlots : `build/p15-us1/names.csv` (fusion par l'agent principal dans
  `symbols/sdk-analysis-names.csv`, provenance `island-analysis`), `docs/67-islands-reading.md` ;
- US2 champs : `symbols/analysis-fields.csv`, `tools/field_names.py`, `tools/class_layouts.py`,
  sorties, `docs/68-field-roles-6.md` ;
- US3 retour des preuves et rendu : générateurs concernés (`tools/function_bounds.py`,
  `tools/gen_types.py`, `tools/proof_signatures.py`, `tools/ghidra/`), `docs/69-proof-feedback-3.md` ;
- US4 unités : `tests/mwshc/`, `symbols/proofs.csv`, `tools/match_*.py`, `docs/70-units-8.md` ;
- US5 slots et classes : `symbols/analysis-classes.csv`, `symbols/slot-names.csv`, sorties,
  `docs/71-classes-slots-3.md`.
Tous : `docs/45` (ajouts).
