# Contrat : fichiers de la phase 8

Conventions des phases précédentes (CSV triés, `provenance`/`confidence`/`note`).

- US1 : `tests/mwshc/units/*.cpp`, `symbols/proofs.csv`, `docs/31-units-2.md`.
- US2 : `build/p8-us2/names.csv`, `build/p8-us3/names.csv` (format `analysis-names.csv`) et
  notes ; fusion et `docs/32-analysis-names-3.md` par l'agent principal.
- US3 : `symbols/analysis-fields.csv` (+ `field_names.py`/`class_layouts.py` si nécessaire),
  `docs/33-field-roles-2.md`.
- US4 : `tools/signatures/*`, `tools/infer_signatures.py`, `symbols/analysis-signatures.csv`,
  `docs/34-typed-pointers.md`.
- US5 : `symbols/globals.csv`, `symbols/types/globals.h`, `tools/check_globals.py`,
  `docs/35-globals-2.md`.
