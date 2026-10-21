# Implementation Plan: Phase 27

Deux sous-agents (économie), consignes `build/agents/common.txt` ; aucun n'a besoin d'une copie
Ghidra (travail sur l'export versionné et le désassemblage).
- US1 unités : `tests/mwshc/`, `symbols/proofs.csv` (ajouts), `docs/114-units-20.md` ; liste ses
  fichiers ;
- US2 champs : `symbols/analysis-fields.csv` et fichiers générés, `docs/115-field-roles-14.md`.
L'agent principal relit (graine 11), intègre, mène les passes et le bilan.
