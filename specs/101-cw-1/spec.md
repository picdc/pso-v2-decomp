# Feature Specification: Phase 102 — jeu, recettes CodeWarrior

**Feature Branch**: `101-cw-1`

**Created**: 2026-12-04

**Status**: Ready (phase 101 close)

**Input**: choix de l'utilisateur après la phase 101 : « Jeu : recettes CodeWarrior ». Appliquer
aux `near` du jeu les recettes de l'autre décompilation de PSO Ver.2 (PAL, même CodeWarrior),
notées en [205]. Décision du même jour : les écritures mortes (`if (0) g = 1;`) sont admises dans
une `@addr` si un commentaire les signale.

## Contexte (fin de phase 101)

- Jeu : 13 399 fonctions, 87,86 %, 1 015 unités ; 142 `near` dans 40 fichiers du jeu.
- Impasse dominante : registres conservés (P8.1805) ; `this` gardé ou relu ; fneg/float.

## User Stories

1. **US1 à US3 — `near` du jeu (P1, trois lots, fichiers disjoints)** : recettes CW18 (ordre des
   déclarations r14, r13, r12 ; décalage nommé déclaré là où l'image le charge), CW01/CW21
   (adresse prise dans un bloc pour une place en pile, `this` des constructeurs inline), CW19
   (barrière de cast), CW17 (pointeur de bloc vers un champ), CW12, CW14, CW15, CW10 ; puis
   écritures mortes signalées.

## Success Criteria

- **SC-001** : preuves et `check_proofs_symbols` verts ; le jeu monte (> 87,86 %).
- **SC-002** : ≥ 15 `near` du jeu levées.
- **SC-003** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-004** : rendement relevé dans [206], recette par recette.
