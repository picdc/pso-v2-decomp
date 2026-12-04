# Feature Specification: Phase 106 — jeu, dernières fonctions

**Feature Branch**: `105-cw-5`

**Created**: 2026-12-04

**Status**: Ready (phase 105 close)

**Input**: suite du choix « Jeu : recettes CodeWarrior ». Phase 104 : +56 ; phase 105 : +237.

## Contexte (fin de phase 105)

- Jeu : 13 746 fonctions, 95,96 %, 1 092 unités.
- Restent 183 fonctions (72,7 Ko) : 163 `near`, 6 jamais écrites (5,5 Ko), 14 hors de portée ou
  minuscules (assembleur, SHC, `scif`).

## User Stories

1. **US1 à US3 (P1, trois lots, fichiers disjoints)** : lever les 163 `near` et écrire les 6
   fonctions restantes. Priorité aux groupes qu'une seule forme peut lever.

## Success Criteria

- **SC-001** : preuves et `check_proofs_symbols` verts ; le jeu monte (> 95,96 %).
- **SC-002** : ≥ 50 fonctions du jeu recompilées.
- **SC-003** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-004** : rendement relevé dans [210].
