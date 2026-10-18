# 59 — Bornes par pointeurs de données, unités prouvées, trous nommés (phase 13, US3)

_2026-10-18. Chantier US3 de `specs/012-units-dynamic-bounds/` (SC-003, FR-003)._

Trois changements d'outils, sans aucune édition de sortie à la main :

1. `tools/translation_units.py` respecte les unités prouvées (FR-003) ;
2. `tools/function_bounds.py` gagne la règle `data` (débuts de fonctions cibles de mots de
   données, la « piste » de [56](56-proof-feedback-2.md) §1) ;
3. les unités `gap_…` sont nommées d'après leur contenu, et l'îlot `access_ppp_tcp` commence à
   8C1F30F8 ([53](53-analysis-names-7.md), [56](56-proof-feedback-2.md) L-3).

## Résultat

| Mesure | Valeur |
|---|---:|
| `match_units --check` (unités déclarées non complètes) | 13 → **0** |
| Unités prouvées traitées en segments fixes (`provenance` `proof:…`, confiance `certain`) | **306** |
| … dont étendues à des voisines prouvées hors `@unit` | 23 (33 fonctions) |
| Unités complètes (`match_units`, hors trous ; preuves du jour, d'autres chantiers en ajoutent) | 345 → **358** |
| Débuts ajoutés par la règle `data` (`function-bounds.csv`) | **407** (385 dans le cœur, 22 dans des îlots SHC) |
| … rejetés par les garde-fous | 25 (14 sans fin de fonction avant, 8 d'alignement, 3 littéraux) |
| … créés par Ghidra (copie `build/ghidra-p13-4`, passe `post`) | 407 / 407, plus 3 par l'analyse ; 0 fonction perdue |
| Fonctions prouvées dont la taille change avec les nouveaux débuts | **0** |
| Suite de preuves (`tools/run_proofs.sh`) | 424 / 424 fichiers conformes, 0 échec |
| `function_bounds --check` | OK (0 erreur) |
| Trous (`gap_…`) nommés d'après leur contenu | **150** / 237 (68 préfixe, 6 pool, 76 fonction unique) |
| Îlot `access_ppp_tcp` | `range:8C1F30F8-8C206350`, 622 → 625 fonctions |
| Point fixe de `translation_units.py` (deux exécutions) | identiques |
| `gen_sources.py --check` (sortie dans le bloc-notes) | OK |
| Patterns versés dans [45](45-codegen-patterns.md) | P1.10 (nouveau), P1.8 (piège ajouté), P1.1 (borne de l'îlot PPP corrigée) |

## 1. Unités prouvées : des segments fixes

**Constat.** En fin de phase 12, l'heuristique a fusionné 13 unités déclarées `// @unit` avec
des voisines non prouvées. Exemples : `TObject_8C032AF0` absorbait `areas_8C033F14`,
`unit_8C033C18` et `unit_8C033D18` ; `TWindowSubSymbolChatHelp` absorbait `unit_8C21F858`,
`subcommand_handlers_8C21FB94` et `TObjWarpBoss03`. Cause : les noms de la phase 12 ont créé des
intervalles `class` et `theme` qui traversent les frontières.

**Règle (FR-003).** Une preuve à l'octet prime. `translation_units.py` lit les fichiers de
`tests/mwshc` qui portent `// @unit NOM` et passent. Les règles sont celles de
`tools/match_units.py` : contre-épreuves et `@library` exclues, fichiers signalés `FAILED`,
`ERROR` ou `UNEXPECTED` par `build/logs/00-proofs.log` exclus. Le segment va de la première à
la dernière `@addr` du fichier, en index de fonctions du texte. Si toutes ses fonctions sont
prouvées (par n'importe quelle preuve qui passe), le segment est fixe :

- coupe forcée avant et après (`cut=proof`), aucune coupe à l'intérieur ;
- aucune coupe « deux pools » ne tombe dans un segment ;
- le segment forme une seule unité, même sans indice interne (unité d'une seule fonction) ;
- nom de sortie = le nom déclaré, stable, indépendant des noms de l'export ;
- `evidence` commence par `proof=N` (et `ext=K`), `provenance` = `proof:<fichier>`,
  confiance `certain` ;
- une unité heuristique qui aurait le même nom reçoit le suffixe `_<début>`, jamais l'unité
  déclarée.

**Extension.** Un fichier `@unit` ne porte pas toujours toutes ses fonctions : les destructeurs
sont prouvés dans `dtors.cpp`, les fonctions triviales dans `families_*.cpp`. Exemple : `TLogo`
(`vt8C28344C.cpp`) ne porte que 8C1E69D0 ; `TLogo_dtor`, `run_task` et `render` (8C1E6984..8C1E69CC)
sont prouvés ailleurs. Le segment s'étend donc sur les voisines contiguës prouvées par un fichier
sans `@unit`, jusqu'à l'enveloppe des intervalles forts (`class`, `vtable`, `pool`, `theme`) qui
touchent ou enjambent le segment. Une fonction non prouvée arrête l'extension. 23 segments sont
étendus. Tous ont la même étendue que l'unité heuristique de la phase 12, sauf trois : `TLogo`
(séparée de `TAdSoniclogo`), `TWindowArea` (ses propres `@addr` 8C2572D0 et 8C2572E8 la
prolongent) et `TObjCMCheck` (l'unité déclarée `unit_8C26BCDC` la précède).
Exemple d'enjambement : `subcommand_handlers_8C03B6B8` (preuve de 8C03B6F8 seul) reprend
8C03B6B8 et 8C03B750 (`player_handlers.cpp`), liés par l'intervalle `theme` 6x87–6x88.

**Pas de dépendance circulaire.** Les entrées sont `tests/mwshc` et le journal des preuves.
`tools/rebuild.sh` lance les preuves avant `translation_units.py`. Aucune preuve ne lit
`translation-units.csv`.

**Effet.** `match_units --check` passe de 13 échecs à 0. Les voisines rendues libres forment
leurs propres unités (`TObject_8C0330E4`, `TObjPlayerEnding`, `gap_8C21F6C8`…).

### Impasses et points à vérifier

- **Unités déclarées probablement trop courtes.** Une preuve compare fonction par fonction. Elle
  ne prouve ni que l'unité est contiguë, ni qu'elle s'arrête là. Quatre unités sont suivies d'une
  méthode de la même classe, appelée par l'unité et non inlinée (définie après l'appelant, [45]
  P1.8) :

  | Unité déclarée | Fonction suivante | Appel |
  |---|---|---|
  | `TWindowRoom` | 8C1CC05C `TWindowRoom_draw_frame` (+ 8C1CC070, 8C1CC080) | depuis `render` |
  | `TWindowBreakIn` | 8C217E74 `TWindowBreakIn_update_part_visibility` | depuis `run_task` |
  | `TObjSoloPlayWin` | 8C26A8D4 `TObjSoloPlayWin_is_solo` | depuis la machine d'états |
  | `TObjTailsTailsMove` | 8C26B100 `TObjTailsTailsMove_animate` | depuis `run_task` |

  De même, `TLogo` porte `game_mode_logo_init` (8C1E69D0) ; `run` et `release` (8C1E6B24,
  8C1E6C30, trou `game_mode_logo`) forment le trio de `game_mode_table` et sont sans doute du
  même fichier. Ces cinq unités échouaient en phase 12 pour cette raison. FR-003 les fige
  désormais. À trancher par l'agent principal : prouver ces fonctions, ou déclarer les fichiers
  `@unit-partial`.
- **TShieldEditor après le prochain export.** La règle `data` crée 8C167450, 8C167498 et
  8C16749C, trois `rts ; nop` rangés dans la fiche d'éditeur 8C2FAAD0 `{8C03D4FC, 8C167498,
  8C16749C, 8C167450}`. Deux tombent **dans** l'unité déclarée `TShieldEditor` (8C167454..8C1674B0),
  qui ne sera plus complète : simulation avec l'export de la copie Ghidra, `match_units --check`
  = 1 échec. Correctif prêt et essayé (7/7 MATCH) :
  `/tmp/essai/proofs/vt8C27B3E8.cpp`
  (trois fonctions vides `extern "C"` ajoutées dans l'ordre de l'image). Ce n'est qu'une
  cohérence : une fonction vide passe toujours.
- **Extension et noms.** L'extension utilise les intervalles `class`, donc les noms de l'export.
  Au point fixe ces noms sont stables. Une fonction non prouvée insérée par de nouvelles bornes
  arrête l'extension : `TOAirconCave02` perd ses deux premières fonctions dans la simulation
  (nouveau début 8C107728 entre `load_assets` et `create`). C'est voulu.
- **Liste large.** 24 segments sont suivis d'une fonction qu'ils appellent. Hors les cinq cas
  ci-dessus, ce sont surtout des appels vers l'unité suivante (`TItemWpnShuriken` →
  `TItemWpnStarCane_create`). Pas d'action.

## 2. Débuts de fonctions par pointeurs de données (règle `data`)

**Constat ([56] §1, piste).** 424 mots de données pointent dans `game_text` sur une adresse qui
n'est pas un début de fonction. Ce sont des rappels rangés dans des tables : fiches
`{init, run, release}` de ressources, fiches d'éditeurs `{create, f1, f2, f3}` (8C2FAA90..,
chaîne `TEditorCtrl` en 8C2FAB20), tables de 8C2F7FE4…

**Règle.** Balayage des mots alignés sur 4 de 8C26C140 à 8C5DDC20 (vtables, `sinit`,
`game_data`, pools du SDK, `data_bss`), valeur paire dans `game_text`. 6 510 cibles distinctes,
dont 6 078 déjà des débuts. Garde-fous, dans l'ordre :

| Garde-fou | Rejets |
|---|---:|
| alignement : 4 octets dans le cœur mwshc ([45] P1.6), 2 dans les îlots | 8 |
| pas un mot de literal pool (balayage `LITS`) | 3 |
| pas une table de pointeurs (le mot cible et le suivant ne sont pas des adresses 8C/8D) | 0 |
| suit une fin de fonction : `rts`, `jmp`, `bra` + délai, pool et remplissage sautés | 14 |
| pas dans le corps d'une fonction prouvée (`@addr` + taille de `functions.csv`) | 0 |
| entrée SH-4 plausible (décodage linéaire jusqu'à la première fin, voir ci-dessous) | 0 |

L'entrée plausible ([45] P1.1, P1.2) : opcodes définis, pas de mot nul ni de littéral avant la
fin, pas de `bsr`, de `mov.w @(disp,PC)` ni de `braf` dans le cœur, pas de `lds.l @r15+,pr` sans
`sts.l pr,@-r15`, pas de dépilement sans empilement, délai valide. Mesure de ce filtre sur les
12 611 débuts connus du cœur : 12 582 passent (99,8 %). Il ne suffit pas seul : 56 % des
adresses alignées qui suivent une fin, tirées au hasard dans le cœur, passent aussi (des
étiquettes après un `bra`). La preuve principale reste le pointeur de données.

**Rejets (25).** Ce sont des valeurs rondes (8C0B0000, 8C0E0000, 8C010032, 8C070032), des
adresses de retour gardées en `data_bss` (8C01BBF6 dans `main_sequence_loop`, 8C0100A4, 8C03E2B8)
ou des littéraux (8C010400, 8C071400, 8C210000). Aucun n'est un début.

**Ajouts (407).** Ligne `create`, `bounds-fix`, `probable`, note « pointeur de donnees en
<mot>, apres une fin de fonction ». 392 suivent un `rts`, 15 un `jmp`, 3 un `bra` (îlots SHC).
401 sont alignés sur 4, 6 sur 2 (îlots). Référencés depuis `game_data` (400), le SDK (3),
`sinit` (2), les vtables (2). `--check` revérifie chaque ligne : cible toujours référencée,
garde-fous toujours vrais, suit toujours une fin.

**Formes typiques** (nouveau pattern [45] P1.10) : fonctions de libération d'une ressource
globale (`mov.l lit(&g),r0 ; sts.l pr,@-r15 ; mov.l @r0,r4 ; jsr njReleaseTexture … jsr
syFree … g = 0`, 8C08E12C, 8C135508), `if (g) delete g` (8C087448, 8C1AFC30), appel terminal
`jmp TBinModel_release ; mov #1,r5` (8C107728), fonctions vides `rts ; nop` (8C263DD0, 8C167498).

**Mesure dans Ghidra.** Copie `build/ghidra-p13-4`, passe `post` d'`ApplyBounds` puis
`ExportFunctions` : 407 créées, 3 de plus par l'analyse, 0 perdue, 1 taille changée
(8C1F5C28, 134 → 34 octets, dictionnaire kana-kanji de l'îlot PPP), 0 fonction prouvée touchée.
Le pipeline réel applique les débuts en pré-script, avant l'analyse : l'agent principal doit
relancer `rebuild.sh` pour les voir dans `functions.csv`.

**Simulation des unités** (export de la copie, non versionné) : 13 873 fonctions de jeu hors
îlots (+388), 946 unités, 265 trous ; unités complètes 357 → 333 (même jeu de preuves), car de nouvelles fonctions non
prouvées apparaissent dans des unités jusque-là complètes ; `match_units --check` : 1 échec
(`TShieldEditor`, voir §1).

## 3. Trous nommés d'après leur contenu

**Règle** (`gap_label` dans `translation_units.py`). Un trou reste un trou (`evidence` commence
par `gap`, aucune confiance) ; seul son nom change, et `evidence` reçoit `label=…` :

1. `pool` : la première chaîne (≥ 4 caractères) d'un pool de chaînes chargé par le trou
   (`str_npcplayerchar_dat`, `str_TItemMag`). Le pool marque l'unité ([45] P1.7).
2. `prefixe` : le préfixe de nom (1 à 3 mots) partagé par au moins deux fonctions nommées et par
   au moins la moitié d'entre elles. On garde le plus long qui couvre au moins 80 % du meilleur.
   Un préfixe d'un seul mot doit faire 4 lettres et n'être pas générique (`get`, `set`, `send`,
   `init`…). Exemples : `slime_anim` (5/5), `battle_rules` (45/45), `frontend_screen_goto`
   (22/27), `camera_fade` (6/7).
3. `fonction` : un trou d'une seule fonction nommée par lecture prend son nom
   (`prs_decompress`, `program_entry_start`).

Les noms `FUN_`, `thunk_` et `*_stub` ne comptent pas. Le nom est le libellé s'il est unique
parmi les unités, sinon `<libellé>_<début>` ; un trou ne renomme jamais une autre unité.
`gen_sources.py` écrit ces trous dans `game/units/_gaps/<début>-<fin>_<nom>.c`.

**Résultat.** 150 trous nommés sur 237 : 68 par préfixe, 6 par pool, 76 par fonction unique.
Les 87 autres n'ont que des `FUN_` ou des noms sans préfixe commun.

**Limite.** Le libellé décrit le contenu ; il ne dit pas que le trou est une unité. Les noms
viennent de l'export (comme les attributions `class-prefix`) : stables au point fixe.

## 4. Îlot `access_ppp_tcp`

`symbols/source-layout.csv` : `range:8C1F30F8-8C206350`, libellé « pile PPP/TCP d'ACCESS et
dictionnaire de conversion kana-kanji (8C1F5820..8C1F5AF6 ; appelé par `ime_*` ; treillis de
scores 8C1F30F8..8C1F31C8 sur la table 8C500AA0) ». Indices ([56] L-3) : `bsr` en 8C1F31DA, même
table 8C500AA0 au pas de 28 octets pour 8C1F30F8 et 8C1F3262, références côte à côte (8C1F9920,
8C1F992C). `gap_8C1F30F8` et `unit_8C1F3168` disparaissent ; l'îlot passe de 622 à 625 fonctions.
Hypothèse non prouvée : bibliothèque `ntDic` (chaîne 8C337E61).

## 5. Auto-contrôle (graine 2026)

**20 débuts `data` tirés au hasard**, relus au désassemblage (fin avant, entrée, mot référent) :
8C087448, 8C08E12C, 8C107728, 8C135508, 8C18B47C, 8C1A4DB0, 8C1A5300, 8C1AFC30, 8C1C4D74,
8C1C50F4, 8C1CC1A0, 8C1E6F30, 8C2022BC, 8C219DE0, 8C256390, 8C263DD0, 8C268D98, 8C26974C,
8C26A49C, 8C26ADB4. Tous suivent un `rts` ou un `jmp` et un pool ; tous ouvrent une fonction
complète (prologue `sts.l pr` après un chargement de littéral, ou feuille). 17 mots référents sont
entourés d'autres pointeurs de code (tables) ; 8C1A5300 est dans une fiche avec une chaîne
(`ItemE…`) ; 8C2022BC est du SHC (îlot PPP). **20 / 20 justes.**

**20 trous nommés tirés au hasard** (même graine), noms relus contre les fonctions :
`program_entry_start`, `quest_trigger_params_init`, `object_tree_count_nodes`,
`status_window_draw_number`, `lobby_sync_clock_from_rtc`, `chara_making_class` (3/3),
`str_SetDataTableOnUlti_rel` (pool), `npc_player_char_buffer_alloc`, `nj_chunk_read_with_pof0`,
`dp_program_found`, `player_spawn_armor_effect`, `darkfalz_8C1B37EC` (3/3 `darkfalz_tenchu_*`),
`game_mode_02_init`, `info_text_line_set_text`, `char_options` (10/10), `photon_chain_icon`
(2/3 nommées), `symbol_chat_8C21FABC` (4/5), `battle_rules` (45/45), `random_index_bag_next`,
`safe` (`safe_strnlen*`). **20 / 20 conformes au contenu.** Réserve : le libellé `pool`
(`str_SetDataTableOnUlti_rel`) nomme la première chaîne, pas le thème (mise à mort des sets de
la carte) ; c'est la convention des unités `str_…`.

## Commandes

```bash
python3 tools/translation_units.py            # écrit translation-units.csv
python3 tools/match_units.py --check          # 0 unité déclarée incomplète
python3 tools/function_bounds.py              # ajoute les lignes data ; rejets imprimés
python3 tools/function_bounds.py --check
python3 tools/gen_sources.py --check --out /chemin/temporaire
```
