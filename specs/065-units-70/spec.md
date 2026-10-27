# Feature Specification: Phase 66 — unités partielles (Opus, sans budget)

**Feature Branch**: `065-units-70`

**Created**: 2026-10-27

**Status**: Ready (phase 65 close)

**Input**: enchaînement des phases ; unités en priorité.

## Contexte (fin de phase 65)

- recompilation : 8 529 fonctions, 44,60 %, 952 unités ([168]) ; recensement de 127 partielles
  (766 246 octets manquants, [168] §4) ; suite conseillée : `TOVS2Wall01`, `TWindowShortListCtrl`,
  `TWindowSubStatusDisp`, puis `TOTrapAncient01` / `TObjEneBeast` (bases `TOTrap` et
  `TObjEnePackBase` à déclarer) ; P8.165 à retenter sur les impasses « joueur chargé avant le
  champ ».

## User Stories

1. **US1 — Partielles (P1)** : la suite conseillée ci-dessus, puis le reste du recensement de
   [168] §4, des plus petits manques aux plus gros.
2. **US2 — Impasses (P2)** : retenter P8.165 sur les impasses existantes du même type (liste
   par `grep` dans les docs d'unités).
3. **US3 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 45,1 % des octets recompilés ; ≥ 3 partielles complétées ;
  `check_proofs_symbols` et `run_proofs.sh` complets verts.
- **SC-002** : point fixe en au plus 3 passes ; 0 décompilation en échec.
