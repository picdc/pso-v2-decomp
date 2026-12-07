# Feature Specification: Phase 128 — `near` à grand écart, build de mwshc, `sdk_text` restant, hygiène

**Feature Branch**: `127-near-9`

**Created**: 2026-12-07

**Status**: Ready (phase 127 close)

**Input**: docs/231. Les petites `near` du jeu sont des impasses de registres (P8.2680) ; seul un
autre build de mwshc pourrait départager. Les `near` à grand écart du jeu (35 à 535 octets) n'ont
pas été reprises depuis plusieurs phases. SHC : 52 non prouvées, dont des en-têtes douteux
(« code identique », « prouvée dans »). `sdk_text` : 286 non prouvées, 14 courtes sans ancrage ;
lignes manuelles de `sdk-matches.csv` à protéger ; globales `malloc9_*` à renommer. 17 zones
`auto_inline off` inutiles.

## User Stories

1. **US1 (P1)** : `near` du jeu à grand écart (lots 1 et 2) : lire l'écart, nommer la cause de
   structure (aide en ligne, type, ordre, boucle, structure locale), réécrire.
2. **US2 (P1)** : `near` SHC (lots 3 et 4) : lot 3 petites et « taille juste », en-têtes douteux ;
   lot 4 grand écart.
3. **US3 (P2)** : `sdk_text` (lot 5) : 286 restantes, 14 courtes, protection des lignes manuelles,
   renommage des globales `malloc9_*`.
4. **US4 (P2)** : build de mwshc et hygiène (lot 6) : chercher un autre build de mwshc, l'essayer sur
   les petites `near` (P8.2680) ; retirer les zones `auto_inline off` inutiles.

## Success Criteria

- **SC-001** : fonctions prouvées en hausse ou impasses documentées ; 0 échec, 0 contradiction ;
  point fixe.
- **SC-002** : bilan dans [232].
