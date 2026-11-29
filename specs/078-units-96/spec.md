# Feature Specification: Phase 79 — cinq lots

**Feature Branch**: `078-units-96`

**Created**: 2026-11-29

**Status**: Ready (phase 78 close)

**Input**: enchaînement des phases ; l'utilisateur ajoute un cinquième lot (« on a de la marge »).

## Contexte (fin de phase 78)

- recompilation : 12 578 fonctions du jeu, 73,91 %, 1 003 unités ([181]).
- Deux grosses unités restent sans fichier propre : `TBoss1Dragon` (18/104) et `TBoss2DeRolLe`
  (16/96).

## User Stories

1. **US1 — Deux unités neuves (P1)** : `TBoss1Dragon`, `TBoss2DeRolLe`.
2. **US2 — Suites des unités de la phase 78 (P1)** : `TObjPlayer` 269/419 ;
   `TObjWarpBoss_8C1E7C88` 225/283 et `TWindowDD` 68/92 ; `TLobby` 77/108 et
   `TObjAction_8C043774` 58/92. Fonctions jamais tentées seulement.
3. **US3 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 76,0 % des octets recompilés ; preuves et `check_proofs_symbols` verts.
- **SC-002** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-003** : usage par sous-agent relevé dans [182], limite d'usage à cinq lots.
