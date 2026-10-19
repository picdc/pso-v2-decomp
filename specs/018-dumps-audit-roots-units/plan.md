# Implementation Plan: Phase 19

Quatre sous-agents, copies `build/ghidra-p19-1..4`.
- US1 audit des dumps : `tools/check_globals.py`, `tools/field_names.py` (passe des dumps),
  `symbols/globals.csv`, `symbols/analysis-fields.csv`, `docs/85-dumps-audit.md` ;
- US2 classes hors TObject : `tools/class_layouts.py`, `tools/signatures/pointers.py`,
  `tools/gen_types.py` si besoin, sorties, `docs/86-non-tobject-classes.md` ;
- US3 unités : `tests/mwshc/`, `symbols/proofs.csv`, `docs/87-units-12.md` ;
- US4 reliquats : `symbols/memory-map.csv` / `tools/memory_map.py` / `tools/function_bounds.py`
  pour la charge utile, `build/p19-us4/names.csv`, `docs/88-residue-2.md`.
US1 et US2 touchent tous deux les champs : US1 ne régénère pas `classes.h` ; l'agent principal
intègre US1 avant US2. Tous : `docs/45` (ajouts).
