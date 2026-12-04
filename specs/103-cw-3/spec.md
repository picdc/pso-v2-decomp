# Feature Specification: Phase 104 — jeu, `near` restantes

**Feature Branch**: `103-cw-3`

**Created**: 2026-12-04

**Status**: Ready (phase 103 close, reprise après redémarrage)

**Input**: suite du choix « Jeu : recettes CodeWarrior ». Phase 102 : +35 ; phase 103 : +19, par
des formes propres à chaque fonction.

## Contexte (fin de phase 103)

- Jeu : 13 453 fonctions, 88,33 %, 1 015 unités ; 92 `near` dans les fichiers du jeu.

## User Stories

1. **US1 à US3 (P1, trois lots, fichiers disjoints)** : `near` restantes, par structure d'abord
   (taille juste), avec les formes des phases 102 et 103 (P8.2020 à P8.2127).

## Success Criteria

- **SC-001** : preuves et `check_proofs_symbols` verts ; le jeu monte (> 88,33 %).
- **SC-002** : ≥ 12 `near` du jeu levées.
- **SC-003** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-004** : rendement relevé dans [208].
