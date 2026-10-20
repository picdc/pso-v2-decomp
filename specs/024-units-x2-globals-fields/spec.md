# Feature Specification: Phase 25 — unités (deux chantiers), globales, champs

**Feature Branch**: `024-units-x2-globals-fields`

**Created**: 2026-10-20

**Status**: Ready (phase 24 close)

**Input**: enchaînement des phases demandé par l'utilisateur (« Comme toujours, dès que c'est
terminé continue la phase suivante »).

## Contexte (fin de phase 24)

- 99,4 % des fonctions nommées ; 18 263 signatures (91,3 %) ; 6 034 champs nommés ;
- recompilation : 6 515 fonctions, 25,32 % des octets du jeu, 791 unités ;
- **globales** : 449 nommées dans `symbols/globals.csv`, mais l'export référence **9 517
  globales `DAT_` sans nom, 45 291 accès** ; les plus citées dépassent 800 accès. C'est le plus
  gros manque de lisibilité restant ; aucun chantier de globales depuis la phase 8 ([35]) ;
- les dumps sont patchés ([84], [85]) : une globale ne se nomme jamais par sa seule valeur.

## User Stories

1. **US1 — Unités, première moitié (P1)** : 8C010000–8C14FFFF.
2. **US2 — Unités, seconde moitié (P1)** : 8C150000–8C28FFFF.
3. **US3 — Globales (P1)** : nommer et typer les globales les plus citées, par le code
   (écrivains, lecteurs, fonctions nommées qui les utilisent, tables, chaînes), avec
   `check_globals.py` vert.
4. **US4 — Champs (P3)** : +400.
5. **US5 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 27 % des octets recompilés ; ≥ 40 unités ; `check_proofs_symbols` vert.
- **SC-002** : ≥ 500 globales nouvelles ; ≥ 35 % des accès `DAT_` de l'export couverts ;
  `check_globals` vert ; échantillon ≥ 18/20.
- **SC-003** : ≥ 400 champs ; échantillon ≥ 18/20.
- **SC-004** : point fixe en au plus 3 passes ; 0 décompilation en échec.

## Requirements

FR-001 à FR-008 des phases précédentes ; consigne [84] ; contrôle [89] vert ; export sans échec.
