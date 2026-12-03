# Feature Specification: Phase 95 — déblocages ciblés

**Feature Branch**: `094-unblock-1`

**Created**: 2026-12-03

**Status**: Ready (phase 94 close)

**Input**: choix de l'utilisateur après la phase 94 : « déblocages ciblés ». Une phase sur les
quelques fonctions qui bloquent des groupes entiers ; moins de lots si besoin.

## Contexte (fin de phase 94)

- Recompilation : 13 390 fonctions du jeu, 87,62 %, 1 014 unités ([197]).
- Îlots SHC : 673/1 153 fonctions, 34,78 % des octets.
- Coût par fonction en hausse (~39 k, ~91 k, ~150 k jetons aux phases 92 à 94).

## User Stories

1. **US1 — `dricas_auth` (P1, lot 1)** : `asn1_time_to_seconds` (752 octets contre 746) bloque
   cinq fonctions de code identique de l'objet X.509 (P9.503) ; îlot SSL 2 8C2356B8-8C235DD3
   autonome ; `ssl_bn_divmod` (2 octets) bloque `norm_bits` et `mod`.
2. **US2 — ASK (P1, lot 2)** : `ask_match_affix_table` (222 contre 216) bloque quatre fonctions
   de code identique de l'îlot de l'analyse ; `ask_seg_first_candidate` (242 contre 222) bloque
   `ask_build_candidates` ; `ask_score_rule_attached` (3 octets).
3. **US3 — mwshc (P1, lot 3)** : les sept `near` non reprises en phase 94 (8C13A854, 8C1DEBB0,
   8C15E12C, 8C065F80, 8C110984, 8C1ED190, 8C1ED880).

## Success Criteria

- **SC-001** : ≥ 87,7 % des octets du jeu ; preuves et `check_proofs_symbols` verts.
- **SC-002** : ≥ 35,5 % des octets des îlots SHC.
- **SC-003** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-004** : rendement relevé dans [198] (fonctions et jetons par lot).
