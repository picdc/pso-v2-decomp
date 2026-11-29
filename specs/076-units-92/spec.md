# Feature Specification: Phase 77 — grosses unités sans fichier propre

**Feature Branch**: `076-units-92`

**Created**: 2026-11-29

**Status**: Ready (phase 76 close)

**Input**: enchaînement des phases ; quatre lots.

## Contexte (fin de phase 76)

- recompilation : 11 646 fonctions du jeu, 68,48 %, 1 003 unités ([179]).
- Les unités neuves rapportent ~6 k jetons par fonction ([179] « Usage »). Il ne reste plus
  d'unité moyenne sans fichier propre : seules les grosses n'en ont pas.

## User Stories

1. **US1 — Une grosse unité par lot (P1)** : fichier d'unité neuf pour `TBoss4Type3` (21/109),
   `TObjEneRe4Bit` (23/84), `TObjEneBm3FlyNest` (26/144), `TProtocol` (12/103).
2. **US2 — Suite d'une unité de la phase 76 (P2)** : fonctions jamais tentées de
   `TQuestVmDownLoadServer` 51/70, `TObjEneMe1Canadin` 23/56, `TBoss3VoloptCore` 48/67,
   `TPlayerBattleCtrl` 53/72. Pas d'acharnement sur les impasses connues.
3. **US3 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 70,0 % des octets recompilés ; preuves et `check_proofs_symbols` verts.
- **SC-002** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-003** : usage par sous-agent relevé dans [180].
