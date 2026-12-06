# Feature Specification: Phase 122 — `near` du jeu et SHC, depuis la forme saine

**Feature Branch**: `121-near-3`

**Created**: 2026-12-06

**Status**: Ready (phase 121 close)

**Input**: 73 `near` SHC (docs/224) et 49 `near` du jeu (docs/225). La phase 121 a montré une méthode :
retirer les astuces (lectures mortes, copies forcées), revenir à la forme saine où seuls les registres
diffèrent, lancer `permute.py` depuis elle, puis réduire son résultat au seul changement utile
(P8.2500, P8.2461). Consigne de l'utilisateur : pas d'économie de jetons, quatre lots.

## User Stories

1. **US1 (P1)** : quatre lots, fichiers disjoints : deux SHC (ASK, DNS, grands entiers, DES, MD5, aléa ;
   SSL, X.509, miniwave, libc, modem, PPP), deux du jeu. Les plus petits écarts d'abord. Plafonds :
   100 variantes écrites et 10 minutes de `permute.py` par fonction ; balayages de script à 300 au plus.

## Success Criteria

- **SC-001** : fonctions prouvées en hausse ; 0 échec, 0 contradiction ; point fixe.
- **SC-002** : bilan dans [226] ; méthode de la forme saine évaluée (combien de gains lui sont dus).
