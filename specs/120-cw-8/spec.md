# Feature Specification: Phase 121 — jeu, second passage sur les `near`

**Feature Branch**: `120-cw-8`

**Created**: 2026-12-06

**Status**: Ready (phase 120 close)

**Input**: 56 `near` du jeu (mwshc) non prouvées, dans 44 fichiers de `tests/mwshc/units/`. Dernier
passage en phase 111 (docs/215). Les phases 119 et 120 ont montré qu'un second passage rend encore
(SHC : +26 puis +13). Consigne de l'utilisateur : pas d'économie de jetons, quatre lots.

## User Stories

1. **US1 (P1)** : quatre lots de 14 `near`, fichiers disjoints. Chaque lot part de l'historique de ses
   fonctions (docs/215 et documents de lot plus anciens, par `grep` de l'adresse) et cherche d'autres
   angles : formes de contrôle, déclarations, copies relues de `permute.py`, lecture du flux de données
   de l'image. Plafonds : 100 variantes écrites et 10 minutes de `permute.py` par fonction ; les
   balayages de script sont comptés à part.

## Success Criteria

- **SC-001** : fonctions du jeu prouvées en hausse ; 0 échec, 0 contradiction ; point fixe.
- **SC-002** : bilan dans [225] (appels par lot, impasses classées par cause).
