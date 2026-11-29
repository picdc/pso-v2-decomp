# Feature Specification: Phase 80 — petites fonctions des unités ouvertes

**Feature Branch**: `079-units-98`

**Created**: 2026-11-29

**Status**: Ready (phase 79 close)

**Input**: enchaînement des phases ; cinq lots.

## Contexte (fin de phase 79)

- recompilation : 12 817 fonctions du jeu, 76,13 %, 1 003 unités ([182]).
- Plus aucune unité sans fichier propre. Le rendement des suites baisse (8,8 k jetons par
  fonction). On vise les unités ouvertes qui gardent le plus de petites fonctions jamais tentées.

## User Stories

1. **US1 — Petites fonctions jamais tentées (P1)** : `TQuestThread`, `TScene` ; `TObjEnePanBARA`,
   `TItemMag` ; `TWindowSubAreaMapDisp`, `TObjAreaWarpEnding`, `TWindowSubItem` ; `TObjPlayer` ;
   `TNpcPlayer`, `TLockOnCursor`, `TWindowHelpItem`, `text_8C04BF50`.
2. **US2 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 77,0 % des octets recompilés ; ≥ 1 unité complétée ; preuves vertes.
- **SC-002** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-003** : usage par sous-agent relevé dans [183].
