# Feature Specification: Phase 91 — cibles jamais tentées

**Feature Branch**: `090-target-1`

**Created**: 2026-12-03

**Status**: Ready (phase 90 close)

**Input**: choix de l'utilisateur après la phase 90 : « continuer, ciblé » — seulement ce qui
rend encore, sans reprise d'impasses.

## Contexte (fin de phase 90)

- recompilation : 13 335 fonctions du jeu, 86,33 %, 1 012 unités ([193]).
- Îlots SHC : 589/1 153 fonctions, 29,67 % des octets.
- Rendement en baisse (66, 42, 34 fonctions par phase). Recensement : 193 fonctions mwshc de plus
  de 200 octets (~99 Ko), sur 114 unités, jamais tentées ni citées dans docs/180 à docs/193.

## User Stories

1. **US1 — libc par les membres du SDK (P1, lot 1)** : fonctions de `hitachi_libc` dont le membre
   de `libsh4nlfzn.a` a le code de l'image (`_xti`, `_xtostr`, `_log10`, `_calcfpow`, `_power`,
   `_rnd`, `__its`, `_in_*`…).
2. **US2 — ASK non tenté (P1, lot 2)** : lecture, romaji, candidats, `caseD_13` à `caseD_25`.
3. **US3 — mwshc jamais tentées (P1, lots 3 et 4)** : les 193 fonctions du recensement, en deux
   listes équilibrées par octets.

## Success Criteria

- **SC-001** : ≥ 86,8 % des octets du jeu ; preuves et `check_proofs_symbols` verts.
- **SC-002** : ≥ 31 % des octets des îlots SHC.
- **SC-003** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-004** : rendement relevé dans [194] (fonctions et jetons par lot).
