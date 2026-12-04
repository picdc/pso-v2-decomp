# Feature Specification: Phase 101 — ASK seul, un lot

**Feature Branch**: `100-ask-1`

**Created**: 2026-12-04

**Status**: Ready (phase 100 close)

**Input**: choix de l'utilisateur après la phase 100 : « ASK seul, 1 lot ». Le rendement SHC a
chuté (~310 k jetons par fonction) ; seul ASK rendait encore (+15 en phase 100).

## Contexte (fin de phase 100)

- Jeu : 13 399 fonctions, 87,86 %, 1 015 unités (inchangé).
- Îlots SHC : 841/1 153 fonctions, 51,03 % des octets ([203]).
- `near` ASK : 79 (pools communs ; une `near` à sa taille fait passer ses voisines).

## User Stories

1. **US1 — ASK (P1, lot unique)** : `near` des fichiers `ask_*` ; `ask_fix_segment` (6),
   `ask_page_fit_count` (13), `ask_number_format` (taille juste), `caseD_14` ; puis libc jamais
   tentée en C (`__in_coss`, `_in_exps`, `_xti`, objet `__log10`).

## Success Criteria

- **SC-001** : preuves et `check_proofs_symbols` verts ; le jeu ne baisse pas (≥ 87,86 %).
- **SC-002** : ≥ 10 fonctions SHC nouvelles.
- **SC-003** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-004** : rendement relevé dans [204] (fonctions et jetons).
