# Feature Specification: Phase 111 — jeu, dernières `near`

**Feature Branch**: `110-cw-7`

**Created**: 2026-12-05

**Status**: Ready (phase 110 close)

**Input**: choix de l'utilisateur après la phase 110 : « Jeu, les 75 restantes » ; pas d'économie de
jetons.

## Contexte (fin de phase 110)

- Jeu : 13 846 fonctions recompilées, 97,73 % des octets. Restent 75 `near` (40,3 Ko, 60 fichiers),
  presque toutes à la taille exacte : registres permutés ou ordonnancement. Toutes ont été travaillées
  au moins deux fois (phases 105 à 107).

## User Stories

1. **US1 à US4 (P1, quatre lots, fichiers disjoints, ~10 Ko chacun)**.

## Success Criteria

- **SC-001** : preuves et `check_proofs_symbols` verts ; le jeu monte (> 97,73 %).
- **SC-002** : ≥ 15 fonctions du jeu recompilées.
- **SC-003** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-004** : rendement relevé dans [215].
