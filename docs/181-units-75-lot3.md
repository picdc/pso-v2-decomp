# Phase 78, lot 3 : unité TWindowDD

Sous-agent du lot 3 (spec `specs/077-units-94/`). Unité neuve `TWindowDD` (8C20AC38-8C215664),
fichier `tests/mwshc/units/TWindowDD.cpp` (`@unit-partial`, `r3ide`, `-O4`, `inline_depth(4)`).

## Bilan

- Avant : 8/92 fonctions prouvées (dtors.cpp, families_p8/p9/p12/p14/p14_reps).
- Après : **68/92** (+60 fonctions, toutes à l'octet). 24 manques.
- `TWindowDD_WS_Word` (suite prévue si fin précoce) : non abordé, l'unité principale n'est pas finie.
- Aucune fonction déjà prouvée ailleurs n'est recopiée.

Fonctions prouvées (60) :

- Entrées et petites aides : `input_pressed`, `input_check_repeat_dir`, `snd_play_cursor_se`,
  `quad_vertices8_reset`, `texture_list_current_index`, `window_depth_from_priority`,
  `word_select_copy_frame_uvs`, `TWindowDD_layout_inner_rect`.
- Dictionnaire : `word_select_data_release`, `send_word_select_6x74`, `word_select_get_entry`,
  `word_select_get_string`, `word_select_text_append`, `text_count_chars_since_newline`,
  `word_select_build_text`, `word_select_text_fits`, `word_select_reorder_words_en`,
  `word_select_get_number_kind`, `word_select_is_number_range_a`, `word_select_is_number_range_b`,
  `word_select_show_received_message`, `word_select_rebuild_context_list`,
  `word_select_on_6x74_context_word`.
- TWindowDD : `close_all_windows`, `poll_result`, `list0_next_list`, `resolve_selection`,
  `apply_active_layout`, `apply_inactive_layout`, `activate_word_list`, `deactivate_word_list`,
  `show_cursor_word_popup`, `update_message_preview`, `preview_cursor_word`, `dispatch_state`,
  `push_list`, `activate_parent_list_window`, `open_number_input`, `handle_list_0`, `_1_2`, `_3`,
  `_5`, `_6`, `_7`, `prepare_list_8`, `_9`, `_12`, `prepare_list_13`, `_13`, `_14`, `_20`,
  `_10_11_16_19`, `_21`.
- Sélecteur : `TWindowDD_WS_Func_create`, `TWindowDD_WS_Func_ctor`, `TWindowDD_selector_reset`,
  `_lock`, `_handle_input`, `_get`, `_set_min`.

## Réglages qui ont compté

- Fonctions appelées par `jsr` mais définies plus haut : déplacées en fin de fichier (P8.640).
  Concerné : `input_*`, `snd_play_cursor_se`, `word_select_get_entry`, `get_number_kind` et ses deux
  prédicats, `list0_next_list`, `resolve_selection`, `quad_vertices8_reset`. À l'inverse,
  `word_select_build_text` est déplié dans `show_received_message` et `update_message_preview`, et
  `activate_word_list` / `deactivate_word_list` dans `push_list` et `activate_parent_list_window` :
  ils restent avant leurs appelants.
- `switch` de langue : `case 0`, `case 1: default:`, `case 4`, `case 2`, `case 3` (P8.1102).
- Dernier cas d'un `switch` à retours en `rts ; nop` : locale `r` et `break` (P8.123).
- `dispatch_state` : `case 10: case 11: case 16: case 19:` écrit après `case 20` (ordre des blocs).
- Globales voisines lues par littéraux séparés (rectangles 8C2ECB44.., 8C2ECB58.., bulles
  8C2ECBC0.., fichiers 8C515D28..) : une extern par mot ; un tableau donne `@(4,r1)`.
- Locaux de pile (`show_cursor_word_popup`) : déclarés `cur, hidden, shown` (P8.30).
- Patterns nouveaux : P8.1100 à P8.1105 (docs/45).

## Impasses (6 fonctions tentées, retirées du fichier)

| Adresse | Fonction | Écart | Formes essayées |
| --- | --- | --- | --- |
| 8C20B388 | `sub6x74_handler` | 4 octets | `local_slot` chargé avant `mov r4,r14` dans l'image ; essayé `cmd->client_id != local_slot`, `local_slot != cmd->client_id`, locale `slot` ; `permute.py` sans résultat (voir ci-dessous) |
| 8C20ACA0 | `word_select_build_frame_uvs` | 84 octets | expressions en clair, six temporaires en tête, temporaires entrelacés (forme Ghidra) ; l'image calcule `v + 20` tôt dans le registre du paramètre |
| 8C20B644 | `word_select_layout_hslice` | 110 octets | forme Ghidra ; l'image garde `r4` (lit `w` avant `x`, un registre de plus) ; `permute.py` : 31 octets au mieux |
| 8C20B6C0 | `word_select_layout_func_quads` | 43 octets | ordre des chargements différent ; `permute.py` : 25 octets au mieux |
| 8C20B718 | `TWindowDD_WS_String_draw_texture` | 157 octets | appels des aides : l'image les déplie toutes sauf `quad_vertices8_reset` (P8.1105), notre mwshc garde `layout_hslice` en `jsr` |
| 8C210D28 | `word_select_update_player_words` | 204 octets | premier bloc et boucle des joueurs exacts (P8.1103) ; les deux copies suivantes gardent des registres permutés (j/m en r3/r4 contre r4/r1) |

Non tentées (18, grosses) : `word_select_data_load` (540), `word_select_append_word` (982),
`word_select_append_capitalized_word` (268), `build_text_jp/en/es/de/fr` (1 782 à 3 068 ; les
« 118 octets » de es/de/fr sont l'en-tête d'un corps de plus de 4 ko), `resolve_selection_jp/en/es/de/fr`
(532 à 606), `TWindowDD_ctor` (896), `run_task` (762), `open_list` (1 178), `return_to_parent_list`
(626), `TWindowDD_WS_Func_render` (496).

## permute.py

- 8C20B6C0 (`layout_func_quads`) : 43 → 25 octets en 3 001 essais (142 s), pas de correspondance.
- 8C20B644 (`layout_hslice`) : 110 → 31 octets en 3 002 essais (145 s), pas de correspondance.
- 8C20B388 (`sub6x74_handler`) : 4 octets, inchangé après 2 804 essais (180 s).
- 8C20ACA0 (`build_frame_uvs`) : 84 → 45 octets en 3 002 essais (175 s), pas de correspondance.

## Points à vérifier par l'agent principal

- Les cinq `TWindowDD_selector_*` (8C215538..8C215624) reçoivent un `TWindowDD_WS_Func` (champs
  +0x68/+0x6C/+0x70 posés par 8C2154B4), pas un `TWindowDD` : écrits en fonctions C pour garder les
  noms de functions.csv ; renommage en `TWindowDD_WS_Func_*` et signatures (`this`) à revoir (P4.29).
- `word_select_list0_next_list` et `word_select_resolve_selection` sont des méthodes de `TWindowDD`
  (`this` en r4, inutilisé par la première).
- Champs : `TWindowDD+0xC4` est un `WordSelectMessage` (nombre +0, type +2, mots +4, nombre +0x14,
  +0x18) ; les noms de class-fields (`message_word_count` +0xC4, `message_type` +0xC6) concordent.
  `TWindowDD+0x30..+0x60` de class-fields.csv sont en fait des champs de `TWindowBase` (sous-fenêtres).
- `word_select_context_word` (8C515CFC) est un `short` (écrit par `mov #-1`), pas un `u16`.
- `move_to_shown_pos` (8C215F94) / `move_to_hidden_pos` (8C215FDC) : `update_message_preview` appelle
  « cachée » quand le texte est non vide ; à relire.
- Ne pas mettre à jour symbols/proofs.csv : laissé à l'agent principal.

## Contrôles

- `tools/mw_compare.py tests/mwshc/units/TWindowDD.cpp` : 60/60.
- `python3 tools/check_proofs_symbols.py -v` : 12 090 fonctions prouvées, 0 contradiction.
- `tools/run_proofs.sh` complet depuis le worktree : 1 222 fichiers, 0 échec, 0 erreur, 12 125
  fonctions recompilées.

## Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 60 (`random.seed(2026)`), relues contre la sortie de mw_compare et
les étiquettes `@confirms` : 20/20 MATCH et confirmées (8C20AC38, 8C20B4D4, 8C20B52C, 8C20B988,
8C20B99C, 8C210EA0, 8C2126F0, 8C212768, 8C21285C, 8C212964, 8C2137D4, 8C213BF0, 8C213D94,
8C213F50, 8C2140F8, 8C214438, 8C21497C, 8C2150D8, 8C2151B4, 8C215564).

## Usage

Environ 140 appels d'outils ; quatre lancements de permute.py (3 minutes chacun).
