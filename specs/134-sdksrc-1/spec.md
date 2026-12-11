# Feature Specification: Phase 135 — sources C des restes de `sdk_text`, SHC, bornes

**Feature Branch**: `134-sdksrc-1`

**Created**: 2026-12-11

**Status**: Ready (phase 134 close)

**Input**: docs/238. Le jeu n'a plus que 45 fonctions non prouvées (40 `near`, 5 autres). 81 fonctions de
`sdk_text` n'entrent ni dans `sdk_matched` ni dans `sdk_equiv` (docs/238-artifices-1-lot4.md) : 30 `dl_*`
d'une autre version du pilote LAN, 23 « autre version », 5 `pd_ftp_*`, 4 `ETD_*`, etc. Ce sont des
fonctions compilées : une source C compilée par SHC peut les prouver à l'octet, comme les îlots.
`functions.csv` a des bornes fausses dans `sdk_text` (`njTexMemCopy`, deux débuts manquants).

## User Stories

1. **US1 (P1)** : outillage et `dl_*` (lot 1) : dossier `tests/mwshc/sdksrc/`, indicateur séparé
   `sdk_src`, preuves C des 30 `dl_*`.
2. **US2 (P1)** : autres restes de `sdk_text` (lot 2) : preuves C des 51 autres.
3. **US3 (P2)** : SHC (lot 3) : les 29 fonctions non prouvées, d'abord les 19 non tentées en phase 134.
4. **US4 (P2)** : bornes et restes du jeu (lot 4) : `functions.csv` dans `sdk_text`, puis les 5 fonctions
   du jeu non prouvées hors `near`.

## Success Criteria

- **SC-001** : fonctions prouvées en hausse, sinon impasses documentées ; 0 échec, 0 contradiction ;
  point fixe.
- **SC-002** : bilan dans [239].
