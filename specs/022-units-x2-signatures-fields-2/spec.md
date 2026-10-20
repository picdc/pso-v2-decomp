# Feature Specification: Phase 23 — unités (deux chantiers), signatures, champs

**Feature Branch**: `022-units-x2-signatures-fields-2`

**Created**: 2026-10-20

**Status**: Ready (phase 22 close)

**Input**: enchaînement des phases demandé par l'utilisateur (« Comme toujours, dès que c'est
terminé continue la phase suivante »).

## Contexte (fin de phase 22)

- 99,4 % des fonctions nommées ; 43 noms structurels ; 1 137/1 147 vtables ;
- recompilation : 5 575 fonctions, 20,55 % des octets du jeu ; deux chantiers par moitié du jeu
  ont donné +33 500 octets en phase 22 ([97], [98]) ; blocages listés dans leurs §5 et en
  docs/45 §9 ;
- 16 871 signatures (84,3 %) ; restent 743 retours indéterminés, 705 « fixés à tous les sites »,
  318 souches, ≈ 490 registres vivants à un appel indirect ([99]) ;
- 5 180 champs nommés sur 7 246 accédés ; jauge `TWindowPartGauge` +0x34..+0x5C dans la
  disposition mais pas encore nommée ([100]).

## User Stories

1. **US1 — Unités, première moitié (P1)** : 8C010000–8C14FFFF.
2. **US2 — Unités, seconde moitié (P1)** : 8C150000–8C28FFFF.
3. **US3 — Signatures (P2)** : ≥ 87 %.
4. **US4 — Champs (P3)** : +400, dont la jauge et les classes de jeu pauvres.
5. **US5 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 22,5 % des octets recompilés ; ≥ 40 unités ; `check_proofs_symbols` vert.
- **SC-002** : ≥ 87 % de fonctions avec signature ; `check_types` vert.
- **SC-003** : ≥ 400 champs ; échantillon ≥ 18/20.
- **SC-004** : point fixe en au plus 3 passes.

## Requirements

FR-001 à FR-008 des phases précédentes ; consigne [84] ; contrôle [89] vert.
