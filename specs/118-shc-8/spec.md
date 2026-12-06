# Feature Specification: Phase 119 — îlots SHC, `near` restantes

**Feature Branch**: `118-shc-8`

**Created**: 2026-12-06

**Status**: Ready (phase 118 close)

**Input**: 125 `near` dans 57 fichiers de `tests/mwshc/shc/` (docs/214 : ~20 appels par fonction en
phase 110, deux lots seulement). Consigne de l'utilisateur du 2026-12-05 : pas d'économie de jetons,
quatre lots, plafonds relevés. `tools/permute.py` ne sait faire que mwshc.

## User Stories

1. **US1 (P1, d'abord)** : `tools/permute.py` accepte un fichier SHC (`.c` de `tests/mwshc/shc/`,
   compilé par `tools/shc.sh` avec ses `// @flags`) : même recherche, comparaison par l'outil des
   preuves SHC. Les mutations interdites par le projet sont retirées pour SHC comme pour mwshc
   (pragmas `opt_*`, `volatile` artificiel).
2. **US2 (P1)** : quatre lots sur les 125 `near` SHC, fichiers disjoints, plafonds : 100 variantes
   écrites et 10 minutes de `permute.py` par fonction.

## Success Criteria

- **SC-001** : `permute.py` retrouve une preuve SHC connue en retirant puis rétablissant une
  permutation (test) ; contre-épreuve sans faux MATCH.
- **SC-002** : fonctions SHC prouvées en hausse ; 0 échec, 0 contradiction ; point fixe.
- **SC-003** : bilan dans [223] (appels par fonction).
