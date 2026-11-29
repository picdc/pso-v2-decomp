# Feature Specification: Phase 76 — deux unités neuves par lot

**Feature Branch**: `075-units-90`

**Created**: 2026-11-29

**Status**: Ready (phase 75 close)

**Input**: enchaînement des phases ; quatre lots.

## Contexte (fin de phase 75)

- recompilation : 11 311 fonctions du jeu, 66,05 %, 1 003 unités ([178]).
- Les reprises coûtent ~20 k jetons par fonction, les unités neuves ~5 à 7 k ([178] « Usage »).
  Retour aux unités neuves, avec deux reprises courtes à une ou deux fonctions de la fin.

## User Stories

1. **US1 — Deux unités neuves par lot (P1)** : `TPlyItem`, `TQuestVmDownLoadServer` ;
   `TObjEneSlimeOne`, `TObjEneMe1Canadin` ; `TBoss3VoloptCore`, `TNpcPlayer` ;
   `TObjEneMe3Shinowa`, `TPlayerBattleCtrl`.
2. **US2 — Reprises courtes (P2)** : `TObjEnePanarms` 45/47 (deux fonctions jamais tentées, lot 2),
   `TObjEneRe7Berura` 40/42 (deux `near`, lot 3). Effort borné.
3. **US3 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 67,5 % des octets recompilés ; ≥ 1 unité complétée ; preuves et
  `check_proofs_symbols` verts.
- **SC-002** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-003** : usage par sous-agent relevé dans [179].
