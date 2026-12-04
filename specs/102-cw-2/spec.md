# Feature Specification: Phase 103 — jeu, formes de la phase 102

**Feature Branch**: `102-cw-2`

**Created**: 2026-12-04

**Status**: Ready (phase 102 close)

**Input**: suite du choix « Jeu : recettes CodeWarrior ». La phase 102 a levé 31 `near` du jeu
(~75 k jetons par fonction) ; les formes nouvelles (De Morgan, `p == 0`, `(void)v;`, retour
`long`, affectation dans les deux branches, lecture morte d'un champ) rendaient plus que les
recettes de l'autre projet.

## Contexte (fin de phase 102)

- Jeu : 13 434 fonctions, 88,11 %, 1 015 unités ; 111 `near` dans les fichiers du jeu.

## User Stories

1. **US1 à US3 (P1, trois lots, fichiers disjoints)** : appliquer d'abord les formes de la
   phase 102 (P8.2020 à P8.2062) et CW18 à toutes les `near` restantes, y compris les grosses
   (100 à 1 200 octets) jamais reprises ; relire chaque `near` comme une `@addr`.

## Success Criteria

- **SC-001** : preuves et `check_proofs_symbols` verts ; le jeu monte (> 88,11 %).
- **SC-002** : ≥ 15 `near` du jeu levées.
- **SC-003** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-004** : rendement relevé dans [207], forme par forme.
