# Feature Specification: Phase 126 — `near` à écart moyen, `sdk_text` par d'autres versions du kit

**Feature Branch**: `125-near-7`

**Created**: 2026-12-07

**Status**: Ready (phase 125 close)

**Input**: docs/229. Les `near` à 10 octets ou moins ont eu cinq passages ; quatre butent sur
P8.2680. Les `near` de 10 à 50 octets ont été moins lues. `sdk_text` : 619 fonctions sans preuve,
341 d'une autre version du membre (R11b, 2.00J absents de la machine). Restes d'outils :
`m_swap_lines`, `m_inline_local`, `mw_compare.py --diff`.

## User Stories

1. **US1 (P1)** : `near` à écart moyen (10 à 50 octets), lecture de l'écart et hypothèse nommée avant
   toute recherche. Lot 1 : constructeurs du jeu (trois `TObjPlayerBase`, `TObjAction`,
   `TObjNpcBase`). Lot 2 : dix autres `near` du jeu. Lot 3 : SHC grands entiers, X.509, DES. Lot 4 :
   SHC ASK, MD5, SSL3.
2. **US2 (P2)** : `sdk_text` (lot 5) : chercher une autre version du Katana SDK (R11b d'abord) à la
   source déjà utilisée pour R10.1, la poser dans `tools/external/` (répertoire vide, données non
   sûres), et prouver par la bibliothèque les fonctions d'une autre version ; statiques par les
   voisines prouvées.
3. **US3 (P3)** : outils (lot 6) : garde-fous de `m_swap_lines` et `m_inline_local` ; diff aligné par
   adresse dans `mw_compare.py --diff`.

## Success Criteria

- **SC-001** : fonctions prouvées en hausse ; 0 échec, 0 contradiction ; point fixe.
- **SC-002** : bilan dans [230].
