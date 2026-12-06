# Feature Specification: Phase 124 — locales de bloc remontées partout, `sdk_text` englobant, quatrième passage

**Feature Branch**: `123-near-5`

**Created**: 2026-12-06

**Status**: Ready (phase 123 close)

**Input**: docs/227. P8.2580 (remonter les locales de bloc en tête) a fait passer trois `near` du jeu ;
`permute.py` ne le fait pas en mwshc. Restent 46 `near` du jeu et 59 fonctions SHC non prouvées. Dans
`sdk_text`, 93 fonctions à membre englobant ont été rejetées, 937 n'ont pas d'occurrence au début.

## User Stories

1. **US1 (P1)** : mutation « remonter une locale de bloc » dans `tools/permute.py` (mwshc et SHC), puis
   balayage de toutes les `near` avec elle. Toute preuve relue pour le sens.
2. **US2 (P1)** : `near` restantes, fichiers disjoints : jeu (deux lots), SHC (un lot). Pistes de
   docs/227 : `-O3` sur toute l'unité (P8.2600), membre du kit comme guide (`ppp_open_sub`),
   `ssl3_get_server_hello`. Plafonds : 100 variantes écrites et 10 minutes de `permute.py` par fonction.
3. **US3 (P2)** : `sdk_text` : 93 membres englobants (étendue partielle ou étiquette `@covers`), `_log10`
   à 8C12BA18, provenance propre aux lignes `sdk-island` pour `match_sdk_libs.py --islands`.

## Success Criteria

- **SC-001** : fonctions prouvées en hausse ; 0 échec, 0 contradiction ; point fixe.
- **SC-002** : bilan dans [228].
