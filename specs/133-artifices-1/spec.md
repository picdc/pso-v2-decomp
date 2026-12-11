# Feature Specification: Phase 134 — artifices restants, `near` avec les formes nouvelles, SHC, `sdk_text`

**Feature Branch**: `133-artifices-1`

**Created**: 2026-12-11

**Status**: Ready (phase 133 close)

**Input**: docs/237. Une aide en ligne qui range, relit et rend un champ remplace les lectures mortes des
constructeurs (P8.3080). L'affectation dans la condition (P8.3100), la locale réutilisée (P8.3101) et la
copie chaînée d'un champ lu (P8.3102) en retirent d'autres. Il reste 13 lectures mortes et quelques
écritures mortes, structures à un champ et aides constantes dans 14 fichiers du jeu ; 40 `near` du jeu ;
29 fonctions SHC ; 85 fonctions de `sdk_text` hors `sdk_matched` et `sdk_equiv`.

## User Stories

1. **US1 (P1)** : artifices restants du jeu (lot 1) : lectures et écritures mortes, structures à un
   champ, aides constantes, `&x;`, dans 14 fichiers.
2. **US2 (P1)** : `near` du jeu (lot 2) avec les familles P8.3080 à P8.3102, dans 26 fichiers.
3. **US3 (P2)** : SHC (lot 3) : artifices des preuves SHC, puis `near` avec les équivalents C
   (`#pragma inline` de SHC, affectation dans la condition, locale réutilisée).
4. **US4 (P2)** : `sdk_text` (lot 4) : pool de fin de membre, relocations de `AT_apiCall` par nom,
   restes hors des deux indicateurs.

## Success Criteria

- **SC-001** : fonctions prouvées ou artifices en baisse, sinon impasses documentées ; 0 échec,
  0 contradiction ; point fixe.
- **SC-002** : bilan dans [238].
