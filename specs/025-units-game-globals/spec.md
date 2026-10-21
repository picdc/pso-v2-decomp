# Feature Specification: Phase 26 — unités, globales du jeu

**Feature Branch**: `025-units-game-globals`

**Created**: 2026-10-21

**Status**: Ready (phase 25 close)

**Input**: enchaînement des phases demandé par l'utilisateur ; consigne d'économie (« sois plus
économe, donc moins de sous-agents ») : deux sous-agents au plus, intégration par l'agent principal.

## Contexte (fin de phase 25)

- 99,4 % des fonctions nommées ; 18 284 signatures (91,4 %) ; 6 034 champs nommés ;
- recompilation : 6 778 fonctions, 27,55 % des octets du jeu, 816 unités ;
- globales : 1 706 nommées, dont 1 214 du SDK ; seulement 397 globales du jeu ; il reste 7 838
  adresses `DAT_` sans nom dans l'export (27 598 accès), surtout dans le jeu ([111]).

## User Stories

1. **US1 — Unités (P1)** : tout le jeu ; priorité aux unités presque complètes (une ou deux
   fonctions manquantes), puis aux classes les plus grosses.
2. **US2 — Globales du jeu (P1)** : nommer et typer les globales du jeu les plus citées par le
   code (écrivains, lecteurs, fonctions nommées, tables, chaînes), `check_globals.py` vert.
3. **US3 — Flycast (conditionnelle)**.

## Success Criteria

- **SC-001** : ≥ 29 % des octets recompilés ; ≥ 30 unités complètes nouvelles ;
  `check_proofs_symbols` vert.
- **SC-002** : ≥ 400 globales du jeu nouvelles ; ≥ 50 % des accès `DAT_` de l'export de fin de
  phase 24 couverts ; `check_globals` vert ; échantillon ≥ 18/20.
- **SC-003** : point fixe en au plus 3 passes ; 0 décompilation en échec.

## Requirements

FR-001 à FR-008 des phases précédentes ; consigne [84] ; contrôle [89] vert ; export sans échec.
