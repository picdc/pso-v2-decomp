# Feature Specification: Phase 42 — unités, globales (onzième lot)

**Feature Branch**: `041-units-globals-11`

**Created**: 2026-10-22

**Status**: Ready (phase 41 close)

**Input**: enchaînement des phases demandé par l'utilisateur ; consigne d'économie : deux
sous-agents au plus.

## Contexte (fin de phase 41)

- 19 354 signatures (96,7 %) ; 4 679 globales (92,7 % des accès `DAT_`) ; 6 679 champs ;
- recompilation : 7 688 fonctions, 35,37 %, 904 unités ([142]) ;
- noms de globales proposés par les unités et non appliqués : [138] § 5, [140] § 5, [142] § 5 ;
  27 tableaux de [139] bornés par l'écart à l'adresse suivante, à confirmer.

## User Stories

1. **US1 — Unités (P1)** : classes jamais tentées, les plus petites d'abord.
2. **US2 — Globales (P1)** : d'abord les noms proposés par [138], [140], [142] (vérifiés contre
   le code), puis les `DAT_` les plus cités ; jamais d'adresse de `data-tables.csv`.
3. **US3 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 35,7 % des octets recompilés ; ≥ 5 unités complètes nouvelles ;
  `check_proofs_symbols` vert.
- **SC-002** : ≥ +200 globales ; ≥ 94 % des accès `DAT_` couverts ; `check_globals` et
  `data_tables --check` verts ; 0 décompilation en échec ; échantillon ≥ 18/20.
- **SC-003** : point fixe en au plus 3 passes ; 0 décompilation en échec.

## Requirements

FR-001 à FR-008 des phases précédentes ; consigne [84] ; contrôle [89] vert ; export sans échec ;
aucun fichier de `symbols/` régénéré ni restauré hors de son chantier.
