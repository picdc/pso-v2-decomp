# Feature Specification: Phase 113 — tables de saut et corps tronqués

**Feature Branch**: `112-jumptables-1`

**Created**: 2026-12-05

**Status**: Ready (phase 112 close)

**Input**: constat de la phase 112 (docs/216) : 572 fonctions prouvées à l'octet ont dans
`functions.csv` un corps plus court d'au moins 64 octets que leur recompilation (~149 Ko au total) ;
382 contiennent un saut indirect. Ghidra ne lit pas la table (« Could not recover jumptable … Too many
branches ») et arrête le corps. `build/decomp` est incomplet pour ces fonctions.

## User Stories

1. **US1 (P1)** : recenser les sauts indirects de `game_text` (et des îlots) et leurs tables, depuis
   l'image seule (motifs mwshc et SHC : table de mots ou de demi-mots, `braf`/`jmp`), dans un CSV
   versionné de `symbols/`, avec un `--check`.
2. **US2 (P1)** : appliquer ces tables dans Ghidra (références `COMPUTED_JUMP`, désassemblage des
   cibles, override de table, correction du corps), dans le pipeline de `tools/rebuild.sh`.
3. **US3 (P2)** : les autres corps tronqués sans saut indirect : cause et correction.

## Success Criteria

- **SC-001** : la plupart des 382 fonctions à `switch` ont un corps égal (pools à part) à leur preuve ;
  la liste des restes est expliquée.
- **SC-002** : 0 décompilation en échec ; preuves, `check_types` et `check_proofs_symbols` verts.
- **SC-003** : point fixe en au plus 3 passes ; reconstruction identique avec ou sans `tools/external`
  facultatifs.
- **SC-004** : mesure avant/après dans [217] (taux d'octets, fonctions tronquées).
