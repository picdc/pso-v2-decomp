# Feature Specification: Phase 22 — unités (deux chantiers), signatures, champs

**Feature Branch**: `021-units-x2-signatures-fields`

**Created**: 2026-10-20

**Status**: Ready (phase 21 close)

**Input**: enchaînement des phases demandé par l'utilisateur (« Comme toujours, dès que c'est
terminé continue la phase suivante »).

## Contexte (fin de phase 21)

- 99,3 % des fonctions nommées (99,0 % des octets) ; 43 noms structurels ; 1 137/1 147 vtables :
  le nommage est presque achevé ;
- recompilation : 5 317 fonctions, 18,69 % des octets du jeu — **le plus gros écart restant** ;
- 15 470 signatures (77 %) ; 4 748 champs nommés sur 7 160 accédés ;
- `field_names.py` : la graine `handler-flow` (6x70) ne s'applique plus depuis que
  `TObjPlayer_init_from_spawn_data` a un `param_2` non typé ([96]) ; `TWindowPartGauge`
  +0x30..+0x5C hors disposition ([86], [96]).

## User Stories

1. **US1 — Unités, première moitié du jeu (P1)** : 8C010000–8C14FFFF.
2. **US2 — Unités, seconde moitié du jeu (P1)** : 8C150000–8C28FFFF. Deux chantiers en
   parallèle, sans fichier commun hors `symbols/proofs.csv` (lignes ajoutées seulement) et
   `docs/45`.
3. **US3 — Signatures (P2)** : ≥ 80 %.
4. **US4 — Champs et graines (P3)** : graine `handler-flow` rétablie de façon robuste, champs
   hors disposition, +400 champs.
5. **US5 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 20,5 % des octets recompilés (US1 + US2) ; ≥ 50 unités ; `check_proofs_symbols`
  vert.
- **SC-002** : ≥ 80 % de fonctions avec signature ; `check_types` vert.
- **SC-003** : graine rétablie (noms retrouvés sans saisie manuelle) ; ≥ 400 champs ; ≥ 18/20.
- **SC-004** : point fixe en au plus 3 passes.

## Requirements

FR-001 à FR-008 des phases précédentes ; consigne [84] ; contrôle [89] vert.
