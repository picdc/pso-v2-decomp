# Feature Specification: Phase 33 — unités, globales (septième lot)

**Feature Branch**: `032-units-globals-7`

**Created**: 2026-10-22

**Status**: Ready (phase 32 close)

**Input**: enchaînement des phases demandé par l'utilisateur ; consigne d'économie : deux
sous-agents au plus.

## Contexte (fin de phase 32)

- 18 887 signatures (94,4 %) ; 6 679 champs (réservoir épuisé) ; 2 749 globales (76,2 % des
  accès `DAT_` de l'export de fin de phase 24 couverts ; impasses de [123] §7) ;
- recompilation : 7 239 fonctions, 31,69 % des octets du jeu, 865 unités ; pistes de [124] :
  `TTecLuker` (23 fonctions), `TTecCtrl` (`tech_get_level_params`) ; noms locaux de globales
  proposés en [122] §3 et [124] §3.

## User Stories

1. **US1 — Unités (P1)** : `TTecLuker`, `TTecCtrl`, puis unités jamais tentées.
2. **US2 — Globales (P1)** : +250 globales, dont les noms locaux proposés en [122] et [124]
   après vérification ; impasses de [123].
3. **US3 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 32,3 % des octets recompilés ; ≥ 6 unités complètes nouvelles ;
  `check_proofs_symbols` vert.
- **SC-002** : ≥ 250 globales nouvelles ; ≥ 82 % des accès couverts ; `check_globals` vert ;
  échantillon ≥ 18/20 ; 0 décompilation en échec.
- **SC-003** : point fixe en au plus 3 passes ; 0 décompilation en échec.

## Requirements

FR-001 à FR-008 des phases précédentes ; consigne [84] ; contrôle [89] vert ; export sans échec ;
aucun fichier de `symbols/` régénéré hors de son chantier.
