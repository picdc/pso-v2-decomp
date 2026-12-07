# Feature Specification: Phase 127 — preuves sans pragma, types des aides, renommages R11b

**Feature Branch**: `126-near-8`

**Created**: 2026-12-07

**Status**: Ready (phase 126 close)

**Input**: docs/230. Trois preuves anciennes passent sous `#pragma opt_common_subs off` (8C1A9044,
8C1A92FC, 8C12073C), contre P8.326. Les gains de la phase 126 viennent de la forme (type de retour
d'une aide en ligne, ordre des déclarations, borne de boucle) ; `permute.py` ne mute ni les aides
ni les prototypes. R11b propose des noms (`malloc9`/`free9`) ; 474 fonctions courtes ont un membre
identique sous le seuil de 8 octets.

## User Stories

1. **US1 (P1)** : conformité (lot 1) : prouver sans pragma les trois fonctions, sinon les rendre
   `near` ; recenser tous les pragmas et `volatile` des preuves et dire lesquels sont admis.
2. **US2 (P1)** : `near` par les types (lots 2 à 4) : types de retour et paramètres des aides en
   ligne, prototypes des appelés, types des globales et champs locaux au fichier, ordre des
   déclarations. Lot 2 : petites `near` du jeu ; lot 3 : petites `near` SHC ; lot 4 : SHC à grand
   écart, réécriture de structure.
3. **US3 (P2)** : `sdk_text` (lot 5) : renommages R11b vérifiés, seuil de 8 octets relu.
4. **US4 (P2)** : outils (lot 6) : mutation des types des aides en ligne et des prototypes dans
   `permute.py`.

## Success Criteria

- **SC-001** : aucune preuve sous pragma d'optimisation ; fonctions prouvées en hausse ; 0 échec,
  0 contradiction ; point fixe.
- **SC-002** : bilan dans [231].
