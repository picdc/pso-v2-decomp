# Feature Specification: Phase 38 — unités, signatures (onzième lot)

**Feature Branch**: `037-units-signatures-11`

**Created**: 2026-10-22

**Status**: Ready (phase 37 close)

**Input**: enchaînement des phases demandé par l'utilisateur ; consigne d'économie : deux
sous-agents au plus.

## Contexte (fin de phase 37)

- 19 975 fonctions nommées (99,8 %) ; 19 129 signatures (95,6 %) ; 6 679 champs (réservoir
  épuisé) ; 4 417 globales (90,3 %) ;
- recompilation : 7 447 fonctions, 33,49 % des octets du jeu, 883 unités ; pistes de [134] :
  `TObjLuker` (1 102 octets), `TObjSinBoard`, `TSeqVarsEdit_8C17762C` ;
- impasses de signatures de [129] : retours SDK indéterminés (147), runtime (65), « vivant à un
  appel indirect » (60), 54 « fixé » restants dans le jeu.

## User Stories

1. **US1 — Unités (P1)** : pistes de [134], puis unités jamais tentées.
2. **US2 — Signatures (P1)** : +180 signatures ; impasses de [129].
3. **US3 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 33,9 % des octets recompilés ; ≥ 5 unités complètes nouvelles ;
  `check_proofs_symbols` vert.
- **SC-002** : ≥ 19 310 signatures ; accord avec les preuves ≥ 95 % ; 0 décompilation en échec ;
  échantillon ≥ 18/20.
- **SC-003** : point fixe en au plus 3 passes ; 0 décompilation en échec.

## Requirements

FR-001 à FR-008 des phases précédentes ; consigne [84] ; contrôle [89] vert ; export sans échec ;
aucun fichier de `symbols/` régénéré ni restauré hors de son chantier.
