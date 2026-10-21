# Feature Specification: Phase 31 — unités, globales (sixième lot)

**Feature Branch**: `030-units-globals-6`

**Created**: 2026-10-21

**Status**: Ready (phase 30 close)

**Input**: enchaînement des phases demandé par l'utilisateur ; consigne d'économie : deux
sous-agents au plus.

## Contexte (fin de phase 30)

- 18 608 signatures (93,0 %) ; 6 679 champs (réservoir épuisé, [121]) ;
- 2 446 globales, 66,7 % des accès `DAT_` de l'export de fin de phase 24 couverts ; impasses de
  [117] §6 (8C2EE530, tableaux de `.data` modifiés, IME, tables à pas fixe sans borne) ;
- recompilation : 7 144 fonctions, 30,27 % des octets du jeu, 852 unités ; impasse des registres
  de constructeur confirmée ([120]) : viser des unités jamais tentées.

## User Stories

1. **US1 — Unités (P1)** : unités jamais tentées, petites et moyennes classes d'abord.
2. **US2 — Globales (P1)** : +300 globales, impasses de [117] reprises.
3. **US3 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 30,7 % des octets recompilés ; ≥ 6 unités complètes nouvelles ;
  `check_proofs_symbols` vert.
- **SC-002** : ≥ 300 globales nouvelles ; ≥ 75 % des accès couverts ; `check_globals` vert ;
  échantillon ≥ 18/20 ; 0 décompilation en échec.
- **SC-003** : point fixe en au plus 3 passes ; 0 décompilation en échec.

## Requirements

FR-001 à FR-008 des phases précédentes ; consigne [84] ; contrôle [89] vert ; export sans échec ;
aucun fichier de `symbols/` régénéré hors de son chantier.
