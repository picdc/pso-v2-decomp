# Feature Specification: Phase 29 — unités, signatures (huitième lot)

**Feature Branch**: `028-units-signatures-8`

**Created**: 2026-10-21

**Status**: Ready (phase 28 close)

**Input**: enchaînement des phases demandé par l'utilisateur ; consigne d'économie : deux
sous-agents au plus.

## Contexte (fin de phase 28)

- 18 300 signatures (91,5 %) ; 6 440 champs ; 2 446 globales (66,7 % des accès couverts) ;
- recompilation : 7 034 fonctions, 29,46 % des octets du jeu, 844 unités ;
- points ouverts de [116] : nom et premier paramètre de 8C220664 ; 8C21AB00, 8C21ABC8,
  8C21AC4C prouvées sans paramètre mais appelées avec `this` ; exception `this` de 8C1DC074
  (signature d'analyse fausse, [112]).

## User Stories

1. **US1 — Unités (P1)** : tout le jeu ; `TOSwitchAttack` et les impasses de [116] d'abord.
2. **US2 — Signatures (P1)** : +300 signatures, règles calibrées sur les preuves (≥ 95 %) ;
   points ouverts de [112] et [116] traités (exception de 8C1DC074 retirée si la signature est
   corrigée).
3. **US3 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 30,2 % des octets recompilés ; ≥ 12 unités complètes nouvelles ;
  `check_proofs_symbols` vert.
- **SC-002** : ≥ 18 600 signatures ; accord avec les preuves ≥ 95 % ; 0 décompilation en échec ;
  échantillon ≥ 18/20.
- **SC-003** : point fixe en au plus 3 passes ; 0 décompilation en échec.

## Requirements

FR-001 à FR-008 des phases précédentes ; consigne [84] ; contrôle [89] vert ; export sans échec.
