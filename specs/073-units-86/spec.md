# Feature Specification: Phase 74 — finir les unités presque complètes, deux unités neuves par lot

**Feature Branch**: `073-units-86`

**Created**: 2026-11-28

**Status**: Ready (phase 73 close)

**Input**: enchaînement des phases ; quatre lots, comme en phase 73 (limite d'usage non atteinte,
[176]).

## Contexte (fin de phase 73)

- recompilation : 10 958 fonctions du jeu, 62,17 %, 1 003 unités ([176]).
- Six unités à une à treize fonctions de la fin, travail frais (le même lot les reprend).
- Les unités neuves rapportent 19 à 48 fonctions par lot ; les reprises d'impasses, presque rien.
  `TObjTombstone` et `TBoss4Type2` (impasses restantes) ne sont pas reprises.

## User Stories

1. **US1 — Finir les unités presque complètes (P1)** : `TObjEneNanoDrago` 37/38,
   `TObjCMAssignMenu` 40/42 (lot 1) ; `TWindowKeyBoardBase` 52/65, `TItemWeapon` 54/58 (lot 2) ;
   `TOMine` 66/69 (lot 3) ; `TObjEneDf2Bringer` 32/37 (lot 4). Effort borné : ne pas s'acharner.
2. **US2 — Deux unités neuves par lot (P2)** : `TObjEneMoja`, `TObjGrass` ; `TObjEnePanarms`,
   `TObjEneSaver` ; `TObjEneRe7Berura`, `TBoss4Type1` ; `TObjEneBm5Wolf`, `TObjEneBalClawClaw`.
3. **US3 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 63,5 % des octets recompilés ; ≥ 3 unités complétées ; preuves et
  `check_proofs_symbols` verts.
- **SC-002** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-003** : usage par sous-agent relevé dans [177].
