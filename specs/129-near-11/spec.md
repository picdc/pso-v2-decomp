# Feature Specification: Phase 130 — `near` restantes, artifices des preuves, noms de NETSDK104

**Feature Branch**: `129-near-11`

**Created**: 2026-12-09

**Status**: Ready (phase 129 close)

**Input**: docs/233. Six grands écarts du jeu ont baissé par d'autres formes de départ (P8.2801).
SHC : 29 non prouvées ; la copie convertie (`int n = rem`) a remplacé `&n;` et prouvé deux fonctions
(P9.1460). Les preuves gardent des artifices signalés (`&x;`, écritures mortes, structures à un
champ, aides constantes). NETSDK104 donne les vrais noms de centaines de fonctions SHC déjà
prouvées (ASK, TCP, MODEM, PPP).

## User Stories

1. **US1 (P1)** : `near` du jeu (lots 1 et 2), suite de P8.2801.
2. **US2 (P1)** : `near` SHC restantes (lot 3) : copies converties (P9.1460), comparaison avec
   NETSDK104 (`ppp_is_abort`).
3. **US3 (P2)** : artifices des preuves (lot 4) : remplacer `&x;`, écritures mortes et autres formes
   signalées par des formes ordinaires qui gardent la correspondance.
4. **US4 (P2)** : noms (lot 5) : noms de bibliothèque NETSDK104 des fonctions SHC prouvées ; restes
   de `sdk_text`.

## Success Criteria

- **SC-001** : fonctions prouvées en hausse ou impasses documentées ; artifices en baisse ; 0 échec,
  0 contradiction ; point fixe.
- **SC-002** : bilan dans [234].
