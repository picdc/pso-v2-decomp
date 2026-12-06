# Feature Specification: Phase 118 — avertissements du décompilateur, fin

**Feature Branch**: `117-decomp-warnings-3`

**Created**: 2026-12-06

**Status**: Ready (phase 117 close)

**Input**: restes de docs/221 : délai de code mort de pile à 3 à effet mêlé (« Exceeded maximum
restarts » 22 → 3, mais reculs sur une partie des 37 fonctions changées) ; « Heritage pile » 32 ;
8C3DE7A6, entrée de fonction probable ; 5 « Read-only is written » dans `sdk_text`.

## User Stories

1. **US1 (P1)** : délai de pile par fonction : appliquer `stack 3` seulement aux fonctions où le C
   relu est plus juste, listées dans un CSV versionné de `symbols/` (motif de chaque ligne), avec
   `--check` ; décompilation séparée dans l'export et à l'étape 3 si besoin. Relire les 37.
2. **US2 (P1)** : 8C3DE7A6 : début de fonction (règle de `function_bounds.py` ou ligne `manual`),
   nom et contrôle `check_bodies`.
3. **US3 (P2)** : les 5 « Read-only is written » de `sdk_text` (8C3797D8, 8C379834, 8C40EF48,
   8C410FD0) ; les « Heritage pile » restants : cause, correction sûre.

## Success Criteria

- **SC-001** : aucune fonction de la liste n'a un C moins juste (relu) ; « Exceeded » en baisse.
- **SC-002** : aucun type de retour ne recule ; 0 décompilation en échec ; contrôles verts ; point
  fixe en au plus 3 passes.
- **SC-003** : bilan dans [222].
