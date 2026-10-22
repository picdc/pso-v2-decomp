# Feature Specification: Phase 39 — unités, globales (dixième lot)

**Feature Branch**: `038-units-globals-10`

**Created**: 2026-10-22

**Status**: Ready (phase 38 close)

**Input**: enchaînement des phases demandé par l'utilisateur ; consigne d'économie : deux
sous-agents au plus.

## Contexte (fin de phase 38)

- 19 975 fonctions nommées (99,8 %) ; 19 214 signatures (96,0 %) ; 6 679 champs (réservoir
  épuisé) ; 4 417 globales (90,3 % des accès `DAT_`) ;
- recompilation : 7 473 fonctions, 33,91 % des octets du jeu, 890 unités ([136]) ;
- impasses de globales de [135] § 8 : littéraux à caractères de contrôle, Kamui, IME, modem,
  données de `.data` réécrites ; 2 410 adresses `DAT_` restantes dans l'export.

## User Stories

1. **US1 — Unités (P1)** : classes jamais tentées, les plus petites d'abord.
2. **US2 — Globales (P1)** : +250 globales ; adresses `DAT_` les plus citées d'abord ; jamais
   d'adresse de `symbols/data-tables.csv`.
3. **US3 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 34,3 % des octets recompilés ; ≥ 5 unités complètes nouvelles ;
  `check_proofs_symbols` vert.
- **SC-002** : ≥ +250 globales ; ≥ 92 % des accès `DAT_` couverts (base [131]) ;
  `check_globals` et `data_tables --check` verts ; 0 décompilation en échec ; échantillon ≥ 18/20.
- **SC-003** : point fixe en au plus 3 passes ; 0 décompilation en échec.

## Requirements

FR-001 à FR-008 des phases précédentes ; consigne [84] ; contrôle [89] vert ; export sans échec ;
aucun fichier de `symbols/` régénéré ni restauré hors de son chantier.
