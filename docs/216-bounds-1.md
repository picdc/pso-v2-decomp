# 216 — Bornes (phase 112) : débuts de fonction manquants

_Chantier de `specs/111-bounds-1/`. Les réserves de `near` ne rendant presque plus rien, la phase cherche
les fonctions que la base de symboles ignore. L'agent principal corrige l'outil des bornes ; deux
sous-agents Opus classent 15 trous de code. 2026-12-05._

## Bilan

- **`proof_starts()` lit les `.c` SHC** (`tools/function_bounds.py`) : un début prouvé dans
  `tests/mwshc/shc/` crée maintenant la fonction. 20 débuts SHC prouvés entrent dans `functions.csv`
  (7 des phases 109 et 110, 13 de la phase 112).
- **Deux débuts `manual`** pour des fonctions écrites mais restées `near` : 8C238FEA
  `waveMail_convert_to_internal_text` (1 376 octets, 19 octets faux) et 8C2300D4 `ssl_bn_sub_word`
  (80 octets, 12 faux).
- **Noms** : 22 lignes dans `symbols/sdk-analysis-names.csv` (provenance `island-analysis`), tirées des
  preuves ; sans elles, les 7 débuts de la première passe gardaient un nom `FUN_` (7 contradictions
  `nom-generique` aux passes de contrôle).
- **+15 fonctions SHC prouvées** dans les fichiers des lots (3 SHC du lot 2, 12 du lot 1), dont 6
  déjà justes mais sans début connu.
- **`proofs.csv`** : +22 lignes (16 de la phase, 6 preuves antérieures qui ont enfin leur fonction).
- **Mesure de la reconstruction** : îlots SHC **1 041/1 175** (contre 1 022/1 153) ; **73,88 %** des
  octets, contre 74,54 % : les 22 fonctions ajoutées agrandissent le total, dont 1,4 Ko encore `near`.
  Jeu **13 864 fonctions, 98,28 %**, 1 160 unités complètes. 20 032 fonctions décompilées, 0 échec,
  0 contradiction, `check_types` sans erreur. Point fixe à la passe 2 (`symbols/` de md5 `71bddec5`).

## Par lot

| Lot | Document | Trous | Fonctions | Patterns | Appels | Durée |
|---|---|---:|---:|---|---:|---:|
| 1 (îlots SHC) | [216-lot1](216-bounds-1-lot1.md) | 9 | +12, 2 `near` | P9.985 à P9.992 | 205 | 27 min |
| 2 (cœur du jeu) | [216-lot2](216-bounds-1-lot2.md) | 6 | +3 | P8.2440 à P8.2442 | 60 | 7 min |

## Classement des trous

- **Fonctions nouvelles** : 8C1F4634, 8C205EC2, 8C205EF0, 8C206004, 8C2300D4, 8C233080, 8C233094,
  8C238FEA, 8C23A11A (`wave_mktime`, fonction morte sans appelant).
- **Fin d'une fonction déjà prouvée** (Ghidra coupe le corps trop tôt) : 8C0AFF1E, 8C117D34,
  8C1499CA, 8C1694F4, 8C1C7FD0 (lot 2), 8C1FF050, 8C2004C2, 8C20E92A (lot 1). Les « prologues »
  détectés sont des empilements d'argument avant un `jsr` (P8.2440).

## Constat qui ouvre la phase 113

- **572 fonctions prouvées ont un corps Ghidra trop court** d'au moins 64 octets, soit ~149 Ko de
  code et de pools absents de `build/decomp`. 382 contiennent un saut indirect (`switch`) : Ghidra
  ne lit pas la table (« Could not recover jumptable … Too many branches ») et s'arrête. Exemple :
  `word_select_build_text_de` 8C20E8B4, 118 octets dans `functions.csv`, 4 644 prouvés.

## Points tranchés à l'intégration

- **Patterns SHC du lot 2 en P8** (P8.2441, P8.2442) : la plage P9 appartenait à l'autre lot. Laissés
  ainsi.
- **Nom raccourci** de 8C238FEA dans la source (`waveMail_convert_to_internal`, P9.985) : l'étiquette
  du listage SHC est coupée à 30 caractères. La base garde le nom long.
- **Réunion des fichiers de miniwave** : essayée au brouillon par le lot 1 (décalage restant de
  10 octets, docs/216-bounds-1-lot1.md §3). Non versée.
- **Écarts aux consignes** : le lot 1 a pris 6 `@addr` hors des trous, dans ses fichiers (fonctions
  déjà justes) ; variantes faites par petits scripts ciblés, une à la fois.

## Restes et pistes

- **Phase 113** : tables de saut et corps tronqués (ci-dessus).
- **`near`** : 60 du jeu ; 121 adresses `near` dans les fichiers SHC (dont les deux nouvelles).
