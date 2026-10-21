# Implementation Plan: Phase 26

Deux sous-agents (consigne d'économie), copies `build/ghidra-p26-1..2`, consignes
`build/agents/common.txt`.
- US1 unités : `tests/mwshc/`, `symbols/proofs.csv` (ajouts), `docs/112-units-19.md` ; liste ses
  fichiers ;
- US2 globales du jeu : `symbols/globals.csv`, `tools/check_globals.py`, `docs/113-globals-4.md`.
L'agent principal relit (graine 11), intègre, mène les passes et le bilan.
