# 217 — Tables de saut (phase 113) : corps tronqués

_Chantier de `specs/112-jumptables-1/`. Constat de la phase 112 : des fonctions prouvées ont un corps
Ghidra trop court. Un sous-agent Opus outille la reconstruction dans son worktree ; l'agent principal
intègre et refait les passes. 2026-12-05._

## Bilan

- **`tools/jump_tables.py`** recense les sauts indirects de `game_text` depuis l'image seule et écrit
  **`symbols/jump-tables.csv`** : 499 tables (497 de mots mwshc, 2 de demi-mots SHC), 4 848 entrées,
  borne lue dans le code pour toutes. `--check` est appelé par `tools/rebuild.sh`.
- **`tools/ghidra/ApplyJumpTables.java`** (trois appels dans `rebuild.sh` : `bornes`, `noms`, `verif`)
  désassemble les cibles, pose les références `COMPUTED_JUMP` et recalcule le corps. Il ne pose un
  override que si le décompilateur ne retrouve pas seul la table : 3 sur 499.
- **Corps tronqués** : 62 fonctions prouvées (18 082 octets) → 3 (106 octets). `functions.csv` gagne
  17 940 octets de code ; les trois `word_select_build_text_*` passent de ~29 à ~600 lignes de C.
- **Faux début SHC** supprimé (`FUN_8c239868` dans `waveMail_strncmp`, P1.23) : 20 032 → 20 031
  fonctions.
- **`ApplyIndirectFpscr.java`** n'efface plus que ses propres overrides (`prt…`) ; il effaçait aussi
  ceux des tables.
- **Mesure** : jeu 13 864 fonctions, **98,29 %** des octets (98,28 avant, total agrandi) ; îlots SHC
  1 041/1 174, **73,91 %**. 0 contradiction, 0 décompilation en échec, `check_types` et
  `gen_sources --check` sans erreur. Point fixe dès la passe 1 dans le dépôt principal (`symbols/` de
  md5 `0b5d63e1`). « Could not recover jumptable » : 33 fichiers de `build/decomp`, aucune table
  recensée.
- **Aucune preuve nouvelle** : `proofs.csv` inchangé (14 972 comparaisons justes).

## Lot

| Lot | Document | Patterns | Appels | Durée |
|---|---|---|---:|---:|
| 1 (outillage) | [217-lot1](217-jumptables-1-lot1.md) | P1.22, P1.23 | 260 | 113 min |

## Enseignements

- **La mesure de la phase 112 était faussée** : la taille d'une preuve compte pools et tables, le corps
  Ghidra non. Comparer au code atteint depuis l'entrée. Les 572 fonctions n'étaient que 62.
- **Ghidra 12.1.2 meurt** (« Decompiler process died ») si l'on pose un override sur une table qu'il
  retrouve seul (6 fonctions). D'où la règle « override seulement s'il manque », vérifiée en fin de
  passe.

## Points tranchés à l'intégration

- **Appels après le nommage** (`noms`, `verif`), contre la consigne « avant » : 129 sauts sont dans des
  fonctions créées par les scripts de nommage. Accepté.
- **`coverage-history.csv`** du worktree non versé.
- **Contrôle** : un seul début non prouvé tombe dans l'étendue d'une preuve, 8C04A718 (ci-dessous).

## Restes et pistes (phase 114)

- **8C04A718** `TObjAction_receive_player_attack_tail` : faux début de la règle `pool`, compté par la
  preuve de 8C048F80. À supprimer (ligne `delete`, nom retiré).
- **25 tables SHC de `sdk_text`** non recensées.
- **8C241816** `TLobbyBall_render` : pas de `switch` dans le C (« Exceeded maximum restarts »).
- `__throw` et `__ptmf_scall` : 2 octets hors corps (délai `.word 0`), laissés.
