# Feature Specification: Phase 75 — finir les huit unités neuves de la phase 74

**Feature Branch**: `074-units-88`

**Created**: 2026-11-29

**Status**: Ready (phase 74 close ; reprise demandée par l'utilisateur)

**Input**: reprise après l'arrêt demandé en fin de phase 74 ; quatre lots.

## Contexte (fin de phase 74)

- recompilation : 11 173 fonctions du jeu, 63,94 %, 1 003 unités ([177]).
- Huit unités neuves de la phase 74 à 56 à 87 %. Leurs manques sont surtout des fonctions de 0,3
  à 1 Ko jamais tentées, plus faciles que les impasses.

## User Stories

1. **US1 — Finir les unités de la phase 74 (P1)** : deux par lot, celles du même lot
   (`TObjEneMoja`, `TObjGrass` ; `TObjEnePanarms`, `TObjEneSaver` ; `TObjEneRe7Berura`,
   `TBoss4Type1` ; `TObjEneBm5Wolf`, `TObjEneBalClawClaw`). Objectif : `@unit`.
2. **US2 — Une unité neuve (P2)**, lots 1 à 3 : `TItemMag`, `TObjEnePanBARA`, `TBoss3VoloptP02`.
3. **US3 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 65,0 % des octets recompilés ; ≥ 3 unités complétées ; preuves et
  `check_proofs_symbols` verts.
- **SC-002** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-003** : usage par sous-agent relevé dans [178].
