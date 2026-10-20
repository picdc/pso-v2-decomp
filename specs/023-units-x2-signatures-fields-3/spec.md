# Feature Specification: Phase 24 — unités (deux chantiers), signatures, champs

**Feature Branch**: `023-units-x2-signatures-fields-3`

**Created**: 2026-10-20

**Status**: Ready (phase 23 close)

**Input**: enchaînement des phases demandé par l'utilisateur (« Comme toujours, dès que c'est
terminé continue la phase suivante »).

## Contexte (fin de phase 23)

- 99,4 % des fonctions nommées ; 20 009 fonctions, 0 décompilation en échec (désormais contrôlé
  par `rebuild.sh`) ;
- recompilation : 6 005 fonctions, 22,59 % des octets du jeu, 748 unités ; blocages en [101],
  [102] et docs/45 §9 ;
- 17 840 signatures (89,2 %) ; rejets restants en [103] (`return g();`, souches, registres
  vivants à un appel virtuel vers un slot connu ≈ 220) ;
- 5 622 champs nommés sur 7 246 accédés ; impasses en [104] (champs partagés entre états).

## User Stories

1. **US1 — Unités, première moitié (P1)** : 8C010000–8C14FFFF.
2. **US2 — Unités, seconde moitié (P1)** : 8C150000–8C28FFFF.
3. **US3 — Signatures (P2)** : ≥ 91 % ; appels virtuels vers un slot connu.
4. **US4 — Champs (P3)** : +400.
5. **US5 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 24,5 % des octets recompilés ; ≥ 40 unités ; `check_proofs_symbols` vert.
- **SC-002** : ≥ 91 % de fonctions avec signature ; `check_types` vert ; 0 décompilation en échec.
- **SC-003** : ≥ 400 champs ; échantillon ≥ 18/20.
- **SC-004** : point fixe en au plus 3 passes.

## Requirements

FR-001 à FR-008 des phases précédentes ; consigne [84] ; contrôle [89] vert ; export sans échec.
