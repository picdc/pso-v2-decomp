# Feature Specification: Phase 78 — grosses unités, petites fonctions d'abord

**Feature Branch**: `077-units-94`

**Created**: 2026-11-29

**Status**: Ready (phase 77 close)

**Input**: enchaînement des phases ; quatre lots.

## Contexte (fin de phase 77)

- recompilation : 12 030 fonctions du jeu, 71,41 %, 1 003 unités ([180]).
- Les grosses unités sans fichier propre ont rapporté +344 fonctions en phase 77 (5,6 k jetons
  par fonction). Il en reste sept.

## User Stories

1. **US1 — Une grosse unité par lot (P1)** : fichier d'unité neuf pour `TObjPlayer` (67/419),
   `TObjWarpBoss_8C1E7C88` (66/283), `TWindowDD` (8/92), `TLobby` (7/108) puis
   `TObjAction_8C043774` (1/92). Petites et moyennes fonctions d'abord.
2. **US2 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 73,0 % des octets recompilés ; preuves et `check_proofs_symbols` verts.
- **SC-002** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-003** : usage par sous-agent relevé dans [181].
