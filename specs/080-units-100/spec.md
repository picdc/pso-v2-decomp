# Feature Specification: Phase 81 — finir des unités ouvertes

**Feature Branch**: `080-units-100`

**Created**: 2026-11-29

**Status**: Ready (phase 80 close)

**Input**: enchaînement des phases ; cinq lots.

## Contexte (fin de phase 80)

- recompilation : 13 056 fonctions du jeu, 78,21 %, 1 006 unités ([183]).
- Il reste ~330 fonctions de moins de 300 octets jamais tentées, éparpillées sur ~200 unités.
  Viser les unités à 20-40 manques a donné trois unités complètes en phase 80.

## User Stories

1. **US1 — Plusieurs unités par lot (P1)** : `TObjWarpBoss_8C1E7C88`, `TQuestVmDownLoadServer` ;
   `TCharaMaking`, `TOContainerAncientEnemy`, `TFogCtrl`, `TItemDrop` ; `TNpcPlayer`,
   `TQuestThread`, `symbol_chat` (neuve), `action_palette` (neuve) ; `TWindowDD`,
   `areas_8C1630BC`, `TObjAction_8C012008`, `TPlyOnCountOver`, `TChallenge` ; `TWindowHelpItem`,
   `TWindowKeyBoardBase`, `TItem`, `gap_8C0C526C`, `TObjEneDarkGunner`, `TObjBoss1MokoHill_SoloM`,
   `TWindowChat`, `TWindowMenu`.
2. **US2 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 79,0 % des octets recompilés ; ≥ 2 unités complétées ; preuves vertes.
- **SC-002** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-003** : usage par sous-agent relevé dans [184].
