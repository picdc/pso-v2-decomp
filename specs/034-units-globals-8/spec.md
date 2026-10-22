# Feature Specification: Phase 35 — unités, globales (huitième lot)

**Feature Branch**: `034-units-globals-8`

**Created**: 2026-10-22

**Status**: Ready (phase 34 close)

**Input**: enchaînement des phases demandé par l'utilisateur ; consigne d'économie : deux
sous-agents au plus.

## Contexte (fin de phase 34)

- 19 127 signatures (95,6 %) ; 6 679 champs (réservoir épuisé) ; 3 591 globales (83,0 %) ;
- recompilation : 7 327 fonctions, 32,46 % des octets du jeu, 868 unités ; piste de [128] :
  constructeurs jumeaux de `TOMineIcon01..04` (418 octets chacun, un gagné = quatre unités) ;
  `TAdNetModeSelect`, `TBoss2Joint` à une fonction près.

## User Stories

1. **US1 — Unités (P1)** : `TOMineIcon01..04`, puis unités à une fonction près et jamais tentées.
2. **US2 — Globales (P1)** : +250 globales ; adresses de `data-tables.csv` exclues (incident de la
   phase 33) ; impasses de [127].
3. **US3 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 33,0 % des octets recompilés ; ≥ 6 unités complètes nouvelles ;
  `check_proofs_symbols` vert.
- **SC-002** : ≥ 250 globales nouvelles ; ≥ 87 % des accès couverts ; `check_globals` et
  `data_tables --check` verts ; échantillon ≥ 18/20 ; 0 décompilation en échec.
- **SC-003** : point fixe en au plus 3 passes ; 0 décompilation en échec.

## Requirements

FR-001 à FR-008 des phases précédentes ; consigne [84] ; contrôle [89] vert ; export sans échec ;
aucun fichier de `symbols/` régénéré ni restauré hors de son chantier.
