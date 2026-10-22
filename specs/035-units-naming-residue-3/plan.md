# Implementation Plan: Phase 36

Deux sous-agents (économie), consignes `build/agents/common.txt` ; pas de copie Ghidra.
- US1 unités : `tests/mwshc/units/`, `symbols/proofs.csv`, `docs/132-units-29.md` ; liste ses
  fichiers ;
- US2 résidu : `symbols/analysis-names.csv` (lignes ajoutées ou modifiées), éventuellement
  `symbols/class-names`/`vtables` selon [88], `docs/133-residue-3.md`.
L'agent principal relit (graine 11), intègre, mène les passes et le bilan.
