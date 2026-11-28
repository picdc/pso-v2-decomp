# Phase 69 — lot 1 : unités sans fichier d'unité (six unités)

**Point d'étape (fin du lot)** : six fichiers créés, **115 fonctions** prouvées à l'octet, **2 unités
complétées** (`THunterGuildSeqOffline`, `TWindowCtrl`). Suite complète : 1 133 fichiers, 0 échec.
`check_proofs_symbols` : 0 contradiction. Rien n'est commité. Environ 230 appels d'outils.

## Bilan par unité

| Unité | Avant | Ajoutées | Après | Fichier |
|---|---|---|---|---|
| `THunterGuildSeqOffline` (8C158EBC-8C159DC4) | 4/35 | 31 | **35/35** (`@unit`) | `units/THunterGuildSeqOffline.cpp` |
| `TWindowMenu` (8C156AD4-8C157B48) | 2/36 | 30 | 32/36 | `units/TWindowMenu.cpp` |
| `TWindowCtrl` (8C0DCD10-8C0DDC68) | 3/21 | 18 | **21/21** (`@unit`) | `units/TWindowCtrl.cpp` |
| `TCharaMaking` (8C034274-8C0354CC) | 10/42 | 20 | 30/42 | `units/TCharaMaking.cpp` |
| `TFogCtrl` (8C1216FC-8C1229E4) | 5/26 | 9 | 14/26 | `units/TFogCtrl.cpp` |
| `TWindowSubItem` (8C1A2CBC-8C1A434C) | 3/28 | 7 | 10/28 | `units/TWindowSubItem.cpp` |

Tous les fichiers sont en `// @compiler r3ide`, `-O4`. Aucun fichier partagé n'est modifié. Aucun
`@addr` n'est en double : les fonctions déjà prouvées ailleurs sont seulement déclarées (vtables).

## Faits établis

- **TQuestListOffline** (vtable 8C27A170, 0x5C octets, base `TShopWindowBase`) : oui/non +0x34, liste
  +0x38, message +0x3C, description +0x40, entrée sous le curseur +0x4C, rappels +0x50 (fermeture),
  +0x54 (quête choisie), +0x58 (liste VM). Le destructeur teste +0x34 mais remet +0x38 à zéro (copie
  fautive de la source, reproduite). Titres `QtOffTitleList_*.rel` : entrées de 0x1D8 octets (nom,
  résumé +0x20, description +0xA0, fichier +0x1C0, drapeaux de quête +0x1D0/+0x1D2, attributs +0x1D4 :
  bit 0 = quête VM). Les cinq positions 8C321E34..8C321E54 sont lues comme cinq symboles (P8.297).
- **THunterGuildSeqOffline** (vtable 8C27A190, 0x40 octets) : jumelle hors ligne de
  `THunterGuildSeqOnline_Client`. Registres de quête 8C4EB5E0[4] : échec, réussite, abandon, sortie.
  Action de sortie +0x3C : 1 sans `.dat`, 2 depuis le fichier, 3 depuis la VM (`request_quest_start_vm`).
- **TWindowMenu** (vtable 8C27A088, 0x9C octets) : drapeaux +0x80 (détail dans l'en-tête du fichier),
  entrées `{drapeaux, valeur}` de 8 octets en +0x90 (`new[]`), titre +0x98, barre +0x94. Le test du
  clavier passe par un accesseur `get_flags()` (double `extu.w`, P5.5).
- **TWindowCtrl** (vtable 8C272C50, 0xB8 octets) : la chaîne « Battle » suit « TWindowCtrl » dans le
  pool 8C312EEC ; le nom est donc défini dans le fichier (`const char *TWindowCtrl_name = "TWindowCtrl"`).
- **TCharaMaking** : le constructeur est inline dans `TCharaMaking_create` ; il faut
  `#pragma inline_depth(2)` en tête du fichier pour que le `new TCMCharacter` interne soit déplié
  (P3.9). L'ordre du fichier suit les adresses : `is_sequence_online`, définie avant
  `visual_config_get_model_class`, y serait inlinée (P3.9).

## Patterns versés dans docs/45

- **P8.330** appelée `static` définie plus haut : l'appelant garde r5/r6 à travers l'appel ;
- **P8.331** deux noms de fichier choisis par un `if` : deux mots de pool (tableaux de données) ;
- **P8.332** retour anticipé d'une feuille : tableau membre lu dans une locale (trouvé par
  `tools/permute.py`).

Confirmés sans nouvel identifiant : P7.10 (`if (a || b) return;` dans
`cycle_lobby_display_option`), P8.109/P7.31 (prédicats inline `is_closed()`, `is_type(t)`,
`state_is(s)`), P8.30 (ordre des déclarations : `Player *p` avant la fenêtre dans
`update_simple_status_windows`), P3.5 (`this` sur la pile dans les constructeurs).

## Impasses (formes gardées sans `@addr`)

- **`TWindowMenu::animate_scroll`** (8C1575F4) : 10 octets, registres des trois adresses
  (+0x44, +0x54, +0x7C). Forme de `TWindowMenuIconLine::scroll_to_cursor` (même impasse, phase 68).
  `permute.py` : 10 octets après 3 288 essais.
- **`TWindowMenu::skip_disabled_items`** (8C157674) : un registre conservé de trop (r11) ; deux
  formes (`unsigned long *f`, `MenuEntry *e`). `permute.py` : 54 octets au mieux (3 475 essais).
- **`TWindowMenu::disable_item`** (8C1579C0) : ordre des chargements (index avant les tableaux) ;
  deux formes (paramètre `long` puis `short`). `permute.py` : 21 → 19 octets.
- **`TWindowMenu::update_scroll_range`** (8C157B48) : 8 octets d'ordonnancement (`add #80` avant
  `sts macl`). `permute.py` : 8 octets, sans progrès.
- **`vec2_reset_if_outside_unit`** (8C034CFC) : l'image rend une valeur indéfinie (r0 = adresse de
  v[1]) sur le chemin « dans l'intervalle » ; trois formes (`return 0`, `if (!(…))`, `return;`).
- **`name_to_section_id`** (8C03530C) : 14 octets, somme et caractère permutés (r0/r3).
- **`char_name_is_valid`** (8C0353EC) : 65 octets dans la boucle de filtrage (un `exts.b` de plus,
  registres p/d/c) ; trois formes (pointeur, caractère local, inline `isalnum`).
- **`draw_object_with_alpha`** (8C0351F0) : 47 octets d'ordre des chargements des six globales Ninja
  (pool : attributs avant la sauvegarde du drapeau) ; deux formes.
- **`fog_select_entry`** (8C12252C) : 8 octets (registres r0/r1/r3 de la table) ; deux formes.
- **`fog_transition_active`** (8C1225BC) : l'image rend 1/0 par branches, mwshc donne `movt` ;
  quatre formes (`<`, `<=`, ternaire, variable).
- **Non tentées** : `load_platex_afs_tables` (le nom « PLZSMPNJ.AFS » est au déplacement 0x46E du pool
  de chaînes de l'unité : il faudrait tout le pool), les grandes fonctions de `TCharaMaking`
  (`chara_making_scene_init`, `visual_config_validate`, `player_model_build_texture_names`…), celles
  de `TFogCtrl` (`fog_system_init`, `TFogCtrl_run_task`, `fog_entry_animate` de 1 514 octets…) et
  le reste de `TWindowSubItem` (constructeurs de listes, `run_task` de 1 512 octets…).
- **`TWindowSubItem_grey_out_traps`** (8C1A3248) : la valeur est gardée dans r13 et la ligne dans r12
  dans l'image ; trois formes (ordre des opérandes du masque, locale `v`).

## Recherche locale (`tools/permute.py`)

Neuf appels (`--jobs 2`, 3 min chacun, ~3 300 essais) :

| Adresse | Départ | Meilleur | Résultat |
|---|---|---|---|
| 8C035348 `cm_main_menu_current_entry_key` | 23 | **0** | MATCH à l'essai 4, sans pragma ; intégré après relecture (P8.332) |
| 8C1225BC `fog_transition_active` | 14 | 4 | variante invalide (lecture d'une variable non initialisée), écartée |
| 8C1579C0 `disable_item` | 21 | 19 | — |
| 8C1575F4 `animate_scroll` | 10 | 10 | — |
| 8C157B48 `update_scroll_range` | 8 | 8 | — |
| 8C157674 `skip_disabled_items` | — | 54 | — |
| 8C034CFC `vec2_reset_if_outside_unit` | 9 | 9 | — |
| 8C03530C `name_to_section_id` | 14 | 14 | — |
| 8C12252C `fog_select_entry` | 8 | 8 | — |

Aucune correspondance à pragma (P8.326). Bases et journaux dans le brouillon du lot
(`permute/<adresse>.log`).

## Globales nommées par `@sym` hors `globals.csv` (à vérifier)

`TQuestListOffline_name` 8C321E30, `TQuestListOffline_message_size` 8C321E3C,
`TQuestListOffline_description_pos` 8C321E44, `TQuestListOffline_description_size` 8C321E4C,
`TQuestListOffline_yes_no_pos` 8C321E54, `THunterGuildSeqOffline_name` 8C321ED8,
`window_menu_def` 8C321BD0 (`window_menu_def_name` dans `globals.csv`), `window_menu_create_params`
8C321BAC, `TWindowMenu_name` 8C321BA8, `TWindowCtrl_name` 8C312EE8, `visual_config_height_pairs`
8C2F7AAC (= `visual_config_height_scale_table` + 0x24), `TCharaMaking_name` 8C2F7A4C,
`fog_selected_table` 8C4E92A8, `fogentry_dat_name` 8C2912D8, `fogentry_a_dat_name` 8C2912E5,
`TFogCtrl_EOR_name` 8C31D70C.

## Contrôles

- `tools/run_proofs.sh` (suite complète) : 1 133 fichiers conformes, 0 échec, 0 erreur ; 9 314
  fonctions recompilées.
- `python3 tools/check_proofs_symbols.py -v` : 0 contradiction ; aucune ligne « À RELIRE » pour les
  six fichiers du lot.
- **Auto-contrôle** (graine 2026, 20 fonctions tirées parmi les 107 premières preuves) : 20/20 ont
  un rôle conforme au nom de `functions.csv` et passent `run_proofs`. Une correction en relecture :
  `chara_making_load_saved_name` copie le nom en tête de la configuration visuelle (+0x370), d'où un
  champ `name` en +0x00 de `VisualConfig` au lieu d'un transtypage.
- `TCharaMaking.cpp` porte `#pragma inline_depth(2)` en tête de fichier (P3.9) : pragma
  d'inlining, pas d'optimisation `opt_*` ; toutes les fonctions du fichier correspondent avec.
