# 218 — Tables de saut, suite (phase 114) : faux début, SDK, contrôle des corps

_Chantier de `specs/113-jumptables-2/`. Restes de la phase 113 (docs/217). Un sous-agent Opus outilleur
dans son worktree ; l'agent principal intègre et refait les passes. 2026-12-05._

## Bilan

- **Faux début 8C04A718** (`TObjAction_receive_player_attack_tail`) supprimé par une règle `tail` de
  `tools/function_bounds.py` : cible de pool atteinte seulement par `jmp`, qui dépile sans empiler
  (épilogue partagé, P1.24). Seule occurrence ; son nom quitte `analysis-names.csv`. Le corps de
  8C048F80 passe de 4 566 à 4 668 octets.
- **25 tables SHC de `sdk_text`** dans `symbols/jump-tables.csv` (524 lignes en tout) : 4 corps SDK
  allongés de 452 octets.
- **`tools/check_bodies.py`** (dans `rebuild.sh`, `--check`) : code atteint de chaque fonction prouvée
  contre son corps, et aucun début non prouvé dans une étendue prouvée. Restes admis :
  `symbols/body-exceptions.csv` (une ligne, `__throw`, 2 octets). `run_proofs.sh` passe en `-v` dans
  `rebuild.sh` pour lui donner les tailles.
- **`TLobbyBall_render`** : cause trouvée, non corrigée (ci-dessous, phase 115).
- **Mesure** : 20 030 fonctions, 2 602 632 octets de code ; jeu 13 864, **98,30 %** ; SHC 1 041/1 174,
  73,91 %. 0 contradiction, 0 décompilation en échec, `check_types`, `gen_sources --check` et
  `check_bodies --check` verts. Point fixe dès la passe 1 dans le dépôt principal (`a006fade`).
  `proofs.csv` inchangé.

## Lot

| Lot | Document | Patterns | Appels | Durée |
|---|---|---|---:|---:|
| 1 (outillage) | [218-lot1](218-jumptables-2-lot1.md) | P1.24, P1.25 | 132 | 69 min |

## Points tranchés à l'intégration

- **Règle `tail`** : exception au caractère collant de `function-bounds.csv` (une ligne `delete`
  remplace une `create`). Acceptée, documentée dans l'outil.
- **Journal des preuves** de 1 400 à 18 000 lignes (`-v`) ; en cas d'échec, `rebuild.sh` n'affiche
  que les lignes utiles.

## Restes et pistes (phase 115)

- **Données de RAM marquées `CONSTANT`** par `DreamcastRE.java` (`markReadOnlyAsConstant`) : le
  décompilateur lit leur valeur de vidage. `TLobbyBall_render` y perd son `switch` (indice lu à 0).
  52 données dans `data_bss`, 5 dans `sdk_text_var`, 48 dans `system` (47 fonctions), 801 dans
  `game_data` (à trier).
- **Mort du décompilateur sur override** (6 fonctions de la phase 113) : inexpliquée.
