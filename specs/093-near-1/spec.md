# Feature Specification: Phase 94 — reprise des near proches

**Feature Branch**: `093-near-1`

**Created**: 2026-12-03

**Status**: Ready (phase 93 close)

**Input**: choix de l'utilisateur après la phase 93 : « reprendre les near proches ». Deux lots
mwshc sur les `near` du jeu à faible écart ; deux lots SHC sur le reste jamais tenté.

## Contexte (fin de phase 93)

- Recompilation : 13 377 fonctions du jeu, 87,41 %, 1 014 unités ([196]).
- Îlots SHC : 656/1 153 fonctions, 33,70 % des octets.
- Jeu : plus aucune fonction jamais tentée hors impasses déclarées. Recensement des lignes
  `// near ADDR … : N octets` des fonctions non prouvées : **54 `near` à 32 octets d'écart au
  plus** (~25,8 Ko d'après `functions.csv`), sur 28 fichiers d'unités.
- Îlots SHC jamais tentés : `dricas_auth` 62 (13,9 Ko) ; `access_ppp_tcp` 66 (10,9 Ko) ;
  `hitachi_libc` 15 (dont 7 en assembleur).

## User Stories

1. **US1 — `dricas_auth` (P1, lot 1)** : les 62 fonctions jamais tentées.
2. **US2 — `access_ppp_tcp` et libc (P1, lot 2)** : les 66 fonctions jamais tentées et les
   fonctions C de la libc.
3. **US3 — `near` proches du jeu (P1, lots 3 et 4)** : deux listes de 24 et 30 `near`, réparties
   par fichier d'unité (aucun fichier commun aux deux lots), de l'écart le plus petit au plus grand.

## Success Criteria

- **SC-001** : ≥ 87,8 % des octets du jeu ; preuves et `check_proofs_symbols` verts.
- **SC-002** : ≥ 35 % des octets des îlots SHC.
- **SC-003** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-004** : rendement relevé dans [197] (fonctions et jetons par lot).
