# Feature Specification: Phase 120 — îlots SHC, second passage sur les `near`

**Feature Branch**: `119-shc-9`

**Created**: 2026-12-06

**Status**: Ready (phase 119 close)

**Input**: 86 `near` SHC non prouvées (90 lignes, 51 fichiers de `tests/mwshc/shc/`) après la phase 119
(docs/223). `permute.py` sait faire SHC. Consigne de l'utilisateur : pas d'économie de jetons, quatre lots.

## User Stories

1. **US1 (P1)** : quatre lots, fichiers disjoints, regroupés comme en phase 119. Chaque lot part du
   document de lot de la phase 119 (impasses notées) et cherche d'autres angles : taille des objets et
   voisines (pool, `bsr`), lecture du flux de données de l'image, balayage `register` une locale à la
   fois, copies déclarées en dernier (P9.1000), `permute.py` relancé depuis la meilleure variante.
   Plafonds : 100 variantes écrites et 10 minutes de `permute.py` par fonction, en plus de la phase 119.

## Success Criteria

- **SC-001** : fonctions SHC prouvées en hausse ; 0 échec, 0 contradiction ; point fixe.
- **SC-002** : bilan dans [224] (appels par lot, impasses classées par cause).
