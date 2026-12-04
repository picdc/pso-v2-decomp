# Feature Specification: Phase 108 — îlots SHC, lot d'essai à neuf

**Feature Branch**: `107-shc-5`

**Created**: 2026-12-05

**Status**: Ready (phase 107 close, reprise après pause)

**Input**: piste recommandée à la pause de la phase 107. En phase 105, réécrire à neuf d'anciennes
impasses a levé 237 fonctions du jeu. La méthode n'a pas été essayée sur les îlots SHC.

## Contexte (fin de phase 107)

- Îlots SHC : 849 fonctions sur 1 153, 51,31 % des octets. Restent 304 fonctions (65,9 Ko), dont
  256 `near` et une vingtaine jamais écrites, hors assembleur manuscrit.

## User Stories

1. **US1 (P1, un lot)** : écrire les fonctions jamais tentées, puis réécrire depuis l'image les plus
   grosses `near` de `dricas_auth` et de `hitachi_libc`.

## Success Criteria

- **SC-001** : preuves et `check_proofs_symbols` verts ; les îlots montent (> 51,31 %).
- **SC-002** : ≥ 15 fonctions SHC recompilées.
- **SC-003** : point fixe en au plus 3 passes (Ghidra 12.1.2) ; 0 décompilation en échec.
- **SC-004** : rendement relevé dans [212] ; il dit s'il faut continuer sur SHC.
