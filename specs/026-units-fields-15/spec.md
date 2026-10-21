# Feature Specification: Phase 27 — unités, champs

**Feature Branch**: `026-units-fields-15`

**Created**: 2026-10-21

**Status**: Ready (phase 26 close)

**Input**: enchaînement des phases demandé par l'utilisateur ; consigne d'économie : deux
sous-agents au plus.

## Contexte (fin de phase 26)

- 18 294 signatures (91,4 %) ; 6 034 champs nommés (aucun lot depuis la phase 24) ;
- 2 122 globales, 55,1 % des accès `DAT_` couverts ; 137 globales portent un autre nom local
  (`g_8C…`) dans `tests/mwshc/units/` ;
- recompilation : 6 849 fonctions, 28,02 % des octets du jeu, 820 unités.

## User Stories

1. **US1 — Unités (P1)** : tout le jeu ; d'abord les unités partielles à une ou deux fonctions
   près ; puis aligner les noms locaux `g_8C…` des fichiers de preuve sur `symbols/globals.csv`
   (sans changer un octet produit).
2. **US2 — Champs (P1)** : +400 champs nommés, méthode de [108].
3. **US3 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 28,8 % des octets recompilés ; ≥ 15 unités complètes nouvelles ;
  `check_proofs_symbols` vert ; noms locaux des globales alignés (≥ 100 sur 137).
- **SC-002** : ≥ 400 champs ; échantillon ≥ 18/20 ; `class_layouts --check` vert.
- **SC-003** : point fixe en au plus 3 passes ; 0 décompilation en échec.

## Requirements

FR-001 à FR-008 des phases précédentes ; consigne [84] ; contrôle [89] vert ; export sans échec.
