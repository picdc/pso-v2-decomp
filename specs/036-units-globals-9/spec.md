# Feature Specification: Phase 37 — unités, globales (neuvième lot)

**Feature Branch**: `036-units-globals-9`

**Created**: 2026-10-22

**Status**: Ready (phase 36 close)

**Input**: enchaînement des phases demandé par l'utilisateur ; consigne d'économie : deux
sous-agents au plus.

## Contexte (fin de phase 36)

- 19 975 fonctions nommées (99,8 %, 30 `FUN_` en impasse) ; 19 127 signatures (95,6 %) ;
  6 679 champs (réservoir épuisé) ; 4 041 globales (87,6 % des accès couverts) ;
- recompilation : 7 418 fonctions, 33,06 % des octets du jeu, 876 unités ; pistes de [132] :
  `TItemWpnFreezeBeam` v49, `TWindowPartTexture`, `TObjSinBoard`, `TObjCityDoor_Lobby`,
  `TSeqVarsEdit_8C17762C`, `TObjLuker` ;
- `TBoss1Dragon_models` (8C47941C) : rôle contesté ([133]).

## User Stories

1. **US1 — Unités (P1)** : pistes de [132], puis unités jamais tentées.
2. **US2 — Globales (P1)** : +250 globales ; trancher 8C47941C ; impasses de [131].
3. **US3 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 33,6 % des octets recompilés ; ≥ 5 unités complètes nouvelles ;
  `check_proofs_symbols` vert.
- **SC-002** : ≥ 250 globales nouvelles ; ≥ 90 % des accès couverts ; `check_globals` et
  `data_tables --check` verts ; échantillon ≥ 18/20 ; 0 décompilation en échec.
- **SC-003** : point fixe en au plus 3 passes ; 0 décompilation en échec.

## Requirements

FR-001 à FR-008 des phases précédentes ; consigne [84] ; contrôle [89] vert ; export sans échec ;
aucun fichier de `symbols/` régénéré ni restauré hors de son chantier.
