# Feature Specification: Phase 93 — cibles jamais tentées (suite)

**Feature Branch**: `092-target-3`

**Created**: 2026-12-03

**Status**: Ready (phase 92 close)

**Input**: choix de l'utilisateur après la phase 90 : « continuer, ciblé ». Seulement des
fonctions jamais tentées, sans reprise d'impasses.

## Contexte (fin de phase 92)

- Recompilation : 13 375 fonctions du jeu, 87,19 %, 1 014 unités ([195]).
- Îlots SHC : 626/1 153 fonctions, 31,93 % des octets.
- Recensement strict (adresse absente de `tests/mwshc/`) :
  - Jeu : 14 fonctions jamais tentées, dont 11 déclarées impasses ou hors critères dans des
    documents. Restent trois grosses fonctions : `TObjAction_receive_player_attack` (4,5 Ko),
    `TWindowSubComCard_run_task` (3,4 Ko), `word_select_data_load` (~1,2 Ko réels).
  - Îlots SHC : `dricas_auth` 96 (18,7 Ko) ; `access_ppp_tcp` 82 (13,1 Ko) ; `hitachi_libc` 15
    (dont 7 en assembleur).

## User Stories

1. **US1 — `dricas_auth` (P1, lot 1)** : les 96 fonctions restantes (X.509/ASN.1, magasin,
   SSL 3, grands entiers), par objets entiers.
2. **US2 — `access_ppp_tcp` et libc (P1, lot 2)** : les 82 fonctions restantes (objets ASK et
   PPP entiers, `dhc_build_*`) et les fonctions C de la libc (`_in_*`, `__log10`, `_xti`).
3. **US3 — grosses fonctions mwshc (P1, lots 3 et 4)** : `TObjAction_receive_player_attack` ;
   `TWindowSubComCard_run_task` et `word_select_data_load`.

## Success Criteria

- **SC-001** : ≥ 87,4 % des octets du jeu ; preuves et `check_proofs_symbols` verts.
- **SC-002** : ≥ 33 % des octets des îlots SHC.
- **SC-003** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-004** : rendement relevé dans [196] (fonctions et jetons par lot).
