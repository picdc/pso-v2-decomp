# Feature Specification: Phase 17 — champs, précision des types, unités, états d'ennemis

**Feature Branch**: `016-fields-types-units-states`

**Created**: 2026-10-19

**Status**: Ready (phase 16 close)

**Input**: « Passe à la prochaine phase lorsque celle-ci est terminée » (enchaînement des phases).

## Contexte (fin de phase 16)

- 20 019 fonctions, 95,2 % nommées (92,2 % des octets) ; 104 noms structurels ; 1 117/1 147
  vtables ;
- 14 080 signatures (70 %) ; mais beaucoup de paramètres restent `int` par défaut (paramètres
  sur la pile, valeurs 16 bits, pointeurs seulement rangés en mémoire : impasses de [72]) ;
- champs : pas de lot en phase 16 (2 856) ;
- 4 633 fonctions recompilées, 13,15 % des octets du jeu, 493 unités ; blocages notés dans [73] ;
- reliquat du jeu ([74]) : 134 états d'ennemis et de boss dont la phase est sûre mais pas le
  sens, 288 noms spéculatifs.

## User Stories

1. **US1 — Champs (P1)** : +400 champs, priorité aux classes dont les méthodes viennent de
   recevoir une signature et aux classes nommées en phase 16.
2. **US2 — Précision des types (P2)** : types étroits (u8/u16/s16) et pointeurs typés dans les
   signatures, paramètres sur la pile, retours ; sans perdre de signature.
3. **US3 — Unités (P3)** : +30 unités, ≥ 14 % ; blocages de [73].
4. **US4 — États d'ennemis et noms spéculatifs (P4)** : sens des états d'IA des ennemis et des
   boss (tables d'états, transitions, animations jouées, sons) ; promotion des noms
   spéculatifs quand les indices suffisent.
5. **US5 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 400 champs ; échantillon ≥ 18/20.
- **SC-002** : ≥ 1 500 paramètres ou retours précisés ; aucune signature perdue ; `check_types` vert.
- **SC-003** : ≥ 30 unités ; ≥ 14 % des octets recompilés.
- **SC-004** : ≥ 100 états nommés ou ≥ 100 noms spéculatifs promus ; `named_pct` ≥ 95,5 %.
- **SC-005** : point fixe en au plus 3 passes.

## Requirements

FR-001 à FR-008 des phases précédentes.
