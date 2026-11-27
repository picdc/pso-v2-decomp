# Feature Specification: Phase 68 — unités sans fichier d'unité (six sous-agents en parallèle)

**Feature Branch**: `067-units-74`

**Created**: 2026-11-27

**Status**: Ready (phase 67 close)

**Input**: enchaînement des phases ; unités en priorité ; sous-agents parallèles acceptés.

## Contexte (fin de phase 67)

- recompilation : 8 665 fonctions, 45,72 %, 964 unités ([170]) ; 233 unités partielles.
- 141 de ces partielles n'ont **aucun fichier d'unité** : leurs fonctions prouvées sont dans des
  fichiers partagés (`dtors.cpp`, `families_*.cpp`, `floats.cpp`…). Elles portent 908 Ko de
  manques.
- Le plug-in R3 (`r3ide`) lève des impasses anciennes ([170] « Enseignements ») ; les 20 fichiers
  d'unités partielles encore en mars passent tous en `r3ide` sans perte (tri du 2026-11-27).

## User Stories

1. **US1 — Unités sans fichier (P1)** : créer `tests/mwshc/units/<Unité>.cpp` pour 36 de ces
   partielles, des plus petits manques aux plus gros, en `r3ide` par défaut. Six lots disjoints, un
   sous-agent et un worktree git par lot.
2. **US2 — docs/45 (P2)** : regrouper sous une règle unique les patterns d'ordre des paramètres
   (P8.166, P8.173, P8.205, P8.223).
3. **US3 — Flycast (conditionnelle)** : dumps hors ligne, sans serveur.

## Success Criteria

- **SC-001** : ≥ 46,0 % des octets recompilés ; ≥ 5 unités complétées ;
  `check_proofs_symbols` et `run_proofs.sh` complets verts.
- **SC-002** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-003** : jetons, appels et durée de chaque sous-agent relevés dans [171].
