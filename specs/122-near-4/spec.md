# Feature Specification: Phase 123 — troisième passage sur les `near`, preuves de `sdk_text` par la bibliothèque, bornes

**Feature Branch**: `122-near-4`

**Created**: 2026-12-06

**Status**: Ready (phase 122 close)

**Input**: docs/226. Restent 62 adresses `near` SHC (38 fichiers) et 50 du jeu (40 fichiers). Le lot 7
de la phase 122 a compté 3 417 fonctions de `sdk_text` identiques à un membre du Katana SDK R10.1, six
débuts manquants et cinq bornes à revoir. Consigne de l'utilisateur : plus d'agents si cela aide.

## User Stories

1. **US1 (P1)** : cinq lots de `near`, fichiers disjoints : trois SHC (ASK ; grands entiers, DES, MD5,
   X.509 ; SSL, UA, miniwave, modem, PPP, DHCP), deux du jeu. Forme saine d'abord (P8.2500). Pistes
   nouvelles : autres compilateurs (`r3`, `r3ide`, versions SHC), ordre des fonctions dans l'objet,
   version du membre de la bibliothèque quand elle diffère. Plafonds : 100 variantes écrites et 10
   minutes de `permute.py` par fonction ; balayages de script à 300 au plus.
2. **US2 (P1)** : preuves de `sdk_text` par la bibliothèque (`// @library katana:`), générées par un
   outil versé ; nouvel indicateur dans `tools/coverage.py`. Rien du kit n'est versé (noms de membres,
   adresses, `@sym` seulement). Assembleur écrit à la main sorti du compte des fonctions à recompiler.
3. **US3 (P2)** : bornes et débuts : débuts manquants de `sdk_text`, bornes à revoir, `ua_auth_query`,
   `shc_misc_8C23C698`, `_quick_mvn` ; correction de docs/07 ; doublon de `dricas_kanji_code.c`.

## Success Criteria

- **SC-001** : fonctions prouvées en hausse ; 0 échec, 0 contradiction ; point fixe.
- **SC-002** : bilan dans [227].
