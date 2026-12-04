# Feature Specification: Phase 105 — jeu, impasses anciennes

**Feature Branch**: `104-cw-4`

**Created**: 2026-12-04

**Status**: Ready (phase 104 close)

**Input**: suite du choix « Jeu : recettes CodeWarrior ». La phase 104 a levé 56 `near` sur 92 en
relisant d'abord la structure de l'image.

## Contexte (fin de phase 104)

- Jeu : 13 509 fonctions, 90,26 %, 1 020 unités.
- Sans preuve : 36 `near` (19,6 Ko) et 384 fonctions sans `near` (155 Ko, 8,6 % du jeu), presque
  toutes citées comme impasses dans les documents.

## User Stories

1. **US1 à US3 (P1, trois lots, fichiers disjoints)** : reprendre ces 384 fonctions avec la
   méthode de la phase 104 (structure d'abord).

## Success Criteria

- **SC-001** : preuves et `check_proofs_symbols` verts ; le jeu monte (> 90,26 %).
- **SC-002** : ≥ 40 fonctions du jeu recompilées.
- **SC-003** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-004** : rendement relevé dans [209].
