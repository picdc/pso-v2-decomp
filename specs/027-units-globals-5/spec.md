# Feature Specification: Phase 28 — unités, globales (cinquième lot)

**Feature Branch**: `027-units-globals-5`

**Created**: 2026-10-21

**Status**: Ready (phase 27 close)

**Input**: enchaînement des phases demandé par l'utilisateur ; consigne d'économie : deux
sous-agents au plus.

## Contexte (fin de phase 27)

- 18 300 signatures (91,5 %) ; 6 440 champs ; 2 122 globales (55,1 % des accès `DAT_` de
  l'export de fin de phase 24 couverts) ;
- recompilation : 6 971 fonctions, 28,83 % des octets du jeu, 835 unités ;
- trois noms de globales déduits en phase 27 non appliqués ([114]) ; impasses de [113] (caméra
  8C47F984, tampons du numéro de série).

## User Stories

1. **US1 — Unités (P1)** : tout le jeu ; unités partielles proches de la complétude d'abord.
2. **US2 — Globales (P1)** : +300 globales du jeu ; les trois noms de [114] ; en-têtes
   `tests/mwshc/include/` alignés sur `globals.csv` sans changer un octet.
3. **US3 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 29,6 % des octets recompilés ; ≥ 15 unités complètes nouvelles ;
  `check_proofs_symbols` vert.
- **SC-002** : ≥ 300 globales nouvelles ; ≥ 63 % des accès `DAT_` couverts ; `check_globals`
  vert ; échantillon ≥ 18/20 ; 0 décompilation en échec.
- **SC-003** : point fixe en au plus 3 passes ; 0 décompilation en échec.

## Requirements

FR-001 à FR-008 des phases précédentes ; consigne [84] ; contrôle [89] vert ; export sans échec.
