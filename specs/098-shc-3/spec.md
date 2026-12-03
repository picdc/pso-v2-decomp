# Feature Specification: Phase 99 — îlots SHC, reprise des `near` proches

**Feature Branch**: `098-shc-3`

**Created**: 2026-12-03

**Status**: Ready (phase 98 close)

**Input**: choix de l'utilisateur après la phase 96 : « SHC seulement ». La reprise des `near`
proches a rendu ~19 k jetons par fonction en phase 98 (lot 3) : la phase s'y consacre.

## Contexte (fin de phase 98)

- Jeu : 13 399 fonctions, 87,86 %, 1 015 unités (inchangé).
- Îlots SHC : 781/1 153 fonctions, 46,75 % des octets ([201]).
- `near` SHC : `dricas_*` 131, `ask_*` 107, `ppp_*` 45, `mdm_*` 14, `dns` 4, plus libc.

## User Stories

1. **US1 — `dricas_*` (P1, lot 1)** : recensement des `near` par écart ; les plus proches et
   celles qui replacent des voisines (`ssl_des_decrypt` 100 contre 88 ferme l'objet SSL 3).
2. **US2 — `ask_*` (P1, lot 2)** : idem ; `ask_entry_remove_word` (252 contre 244),
   `ask_seg_find_words` (786 contre 768).
3. **US3 — PPP, modem, DNS, libc (P1, lot 3)** : `pp_chap_recv_*` (±4 octets, sept voisines),
   `get_comm_state*` ; DHCP ; libc jamais tentée en C.

## Success Criteria

- **SC-001** : preuves et `check_proofs_symbols` verts ; le jeu ne baisse pas (≥ 87,86 %).
- **SC-002** : ≥ 49 % des octets des îlots SHC.
- **SC-003** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-004** : rendement relevé dans [202] (fonctions et jetons par lot).
