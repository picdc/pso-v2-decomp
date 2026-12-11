# Feature Specification: Phase 133 — `near` du jeu, blocs des constructeurs, noms de `sdk_text`, lectures mortes et SHC

**Feature Branch**: `132-near-14`

**Created**: 2026-12-11

**Status**: Ready (phase 132 close)

**Input**: docs/236. P8.2960 ne vaut que pour quelques fonctions différées (P8.3020). 8C129310 passe
de 41 à 25 sous `opt_dead_assignments off` posé sur elle-même (P8.3022). Les constructeurs
d'ennemis butent sur deux blocs communs (P8.3041). 8 fonctions de `sdk_text` n'entrent pas dans
`sdk_equiv` faute de nom de bibliothèque dans `globals.csv`. 48 lectures mortes restent dans 33
fichiers du jeu.

## User Stories

1. **US1 (P1)** : `near` du jeu (lot 1) : forme ordinaire pour 8C129310 (P8.3022) ; zones
   d'inlining placées juste après une fonction différée (P8.3020) ; autres `near`.
2. **US2 (P1)** : constructeurs (lot 2) : blocs A (`motion_table`) et B (`prev_hp = hp; center = pos;`),
   8C0BFBC8 à 27 ; constructeurs de `TEffFreeze` et `TPhotonYoulla` non revus.
3. **US3 (P2)** : `sdk_text` et données (lot 3) : noms de bibliothèque des 8 fonctions bloquées,
   `_pd_disp`, statiques sans symbole ; `sdk_equiv` remesuré.
4. **US4 (P2)** : lectures mortes hors des lots 1 et 2, dont 8C17BAE0 (`opt_common_subs`), et SHC
   restantes (lot 4).

## Success Criteria

- **SC-001** : fonctions prouvées ou artifices en baisse, sinon impasses documentées ; 0 échec,
  0 contradiction ; point fixe.
- **SC-002** : bilan dans [237].
