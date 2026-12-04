# Feature Specification: Phase 107 — jeu, registres permutés

**Feature Branch**: `106-cw-6`

**Created**: 2026-12-04

**Status**: Ready (phase 106 close)

**Input**: suite du choix « Jeu : recettes CodeWarrior ».

## Contexte (fin de phase 106)

- Jeu : 13 816 fonctions, 97,17 %, 1 132 unités. Restent 113 fonctions (50,9 Ko), dont 99 `near`.
- Presque toutes ont la taille exacte et ne diffèrent que par l'allocation des registres ou
  l'ordonnancement.

## User Stories

1. **US1 et US2 (P1, deux lots, fichiers disjoints)** : lever les `near`, en croisant les formes
   trouvées par les lots des phases 104 à 106.

## Success Criteria

- **SC-001** : preuves et `check_proofs_symbols` verts ; le jeu monte (> 97,17 %).
- **SC-002** : ≥ 20 `near` levées.
- **SC-003** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-004** : rendement relevé dans [211] ; il décide de la suite (jeu ou îlots SHC).
