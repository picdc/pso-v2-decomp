# Phase 80, lot 5 : text_8C04BF50 (complète), TLockOnCursor, TWindowHelpItem, TNpcPlayer

Bilan : **+33 fonctions prouvées**, une unité complétée (`text_8C04BF50`, 14/14). Patterns P8.1320
à P8.1326. Compilateur `r3ide`, `-O4` dans les quatre fichiers.

| Unité | Avant | Gain | Après | Fichier |
|---|---|---|---|---|
| `text_8C04BF50` (neuve) | 0/14 | +14 | **14/14 (`@unit`)** | `tests/mwshc/units/text_8C04BF50.cpp` (nouveau) |
| `TLockOnCursor` | 13/36 | +9 | 22/36 | `tests/mwshc/units/TLockOnCursor.cpp` |
| `TWindowHelpItem` | 24/39 | +4 | 28/39 | `tests/mwshc/units/TWindowHelpItem.cpp` |
| `TNpcPlayer` | 32/67 | +6 | 38/67 | `tests/mwshc/units/TNpcPlayer.cpp` |

## text_8C04BF50 (8C04BF50-8C04C5CC) : zone de saisie `TextInput`

Prouvées (14) : constructeur, destructeur, `reserve`, `clear`, `truncate_overflow`,
`char_overflows`, `make_room`, `delete_at_cursor`, `delete_chars`, `add_dakuten`, `is_blank`,
`insert_char`, `set_string`, `insert_string`. Classe `TextInput` (0x18 octets, membre de
`TWindowKeyBoardBase`, docs/176) : tampon u16, curseur, largeur, hauteur (lignes × 20), longueur,
capacité (largeur / 7 arrondie par `njRoundUp`, fois les lignes).

Formes réglées :

- `#pragma inline_depth(4)` : `insert_char` et `insert_string` déplient le test de débordement
  (aide `would_overflow`) et `make_room`. `char_overflows` et `add_dakuten` sont définies en fin de
  fichier pour rester des `jsr` (P8.640).
- `c = sjis_to_glyph_index(c);` : le résultat va dans le registre du paramètre (P8.34).
- `make_room` : `while (*p) { p++; k++; }` (ordre des incréments) puis `do … while (k-- != 0)`.
- `delete_*` : `q = p + n; do { *p++ = *q; } while (*q++);`.
- `add_dakuten` : locales `i` puis `c` déclarées en tête (P8.406).
- Locaux de pile : affectations à zéro dans l'ordre inverse des déclarations (P8.1321).
- Octets de chaîne : `*s++ & 0xFF` (P8.1322) ; `switch (*s++)` avec `case 'J'` avant `case 'E'`.
- `is_blank` : `if (data == 0) return 1; p = data;` (P8.1320 ; trouvé par `permute.py`, puis
  forme ordinaire).
- `handakuten` : aide inline seulement (pas de corps hors ligne dans l'image).

## TLockOnCursor (8C0D8FA4-8C0DB228)

Prouvées (9) : `lockon_entry_ctor` 8C0D9180 (constructeur de `LockOnEntry` : `flags(0)`, deux
listes à constructeur inline `count = 0` après `__construct_array` des candidats
`__ct__10LockOnCand` 8C07E1F8), `TLockOnCursor_reset` 8C0D923C, `run_task` 8C0D9330 (`new
TMainCursor(tl_07, …)`, 0x68 octets), `render` 8C0D93F8, `LockOn_handle_candidate` 8C0D9498,
`LockOn_draw_action_marker` 8C0D9608, `Player_palette_action_available` 8C0D9F48,
`TMainCursor_run_task` 8C0DACE4, `TMainCursor_render` 8C0DAD8C.

Formes réglées : bloc +0x430 en structures imbriquées (`LockOnPending` 0x10, `LockOnRef` action
+0x440 et précédente +0x448) ; drapeaux par aides inline `(f & m) ? 1 : 0` et `(f & 2) == 0`
(P8.1325) ; pointeur `&tg->action` (P8.1323) ; égalité de deux `LockOnRef` par aides inline
emboîtées sous `#pragma inline_depth(4)` ; `LockOn_draw_action_marker(c, float h, short a, short
b)` : ordre d'évaluation r6, r5, fr4 (P8.821) ; intervalle non signé (P8.1324) ; `default: return
0;` (P8.1326) ; locales `long` pour les retours u16.

Impasses :

| Adresse | Fonction | Écart | Formes essayées |
|---|---|---|---|
| 8C0DA074 | `LockOn_update_palette_entries` | 9 octets (registres de la première boucle : n, i, pointeur) | ordres de déclaration (4), variables propres à chaque boucle, `e[i]`, `e++` dans le corps ; `permute.py` 3 000 essais : 9 octets |
| 8C0DA538 | `lock_on_targets_clear` | connue (docs/174) | non reprise |

Non tentées : 8C0D8FA4 (348), 8C0D91E8 destructeur (P8.596, docs/174), 8C0D9708 (354), 8C0D98CC
(1 150), 8C0DA204 tri (638), 8C0DA48C partition (170), 8C0DA570 (576), 8C0DA808 (308), 8C0DA958
(332), 8C0DAABC `TMainCursor` ctor (420), 8C0DAE20 (354), 8C0DAFF4 (446).

## TWindowHelpItem (8C1D60A4-8C1D7E7C)

Prouvées (4) : `show_armor_stats_page` 8C1D6934 (gestionnaire `update_armor_stats`),
`refresh_weapon_stats` 8C1D6B88 (`n` déclaré avant `st`, P8.406), `show_weapon_attributes_page`
8C1D6EE8, `set_attribute_lines` 8C1D70FC (pointeur de membre de `WindowPart` passé par valeur sur la
pile, appel par `__ptmf_scall`).

- `WindowPart` est un `TWindowPartNumber` : `set_value` 8C1E63B4 et `set_compare_value` 8C1E63F0.
- Chaînes « Native », « A.Beast », « Machine », « Dark », « Hit » : littéraux du pool commun
  (`@stringBase0` +49 à +77, ordre fixé par `help_item_pool_prefix`).

Impasse : 8C1D7BFC `show_technique_disk_page` (14 octets : l'image range `chr` en r9 et partage r13
entre `l` et `b`) ; trois ordres de déclaration ; `permute.py` 3 000 essais : 10 octets.

Non tentées : 8C1D64CC `refresh` (558), 8C1D6794 (362), 8C1D6CFC (428), 8C1D7278 (362), 8C1D74F8
(444), 8C1D7704 (392), 8C1D78A4 (284). Connues : 8C1D63AC, 8C1D6438, 8C1D7A7C (docs/173, 174).

## TNpcPlayer (8C10C220-8C11133C)

Prouvées (6) : `check_heal_option` 8C10EB78, `npc_segment_is_clear` 8C110580, `TNpcPlayerCtrl`
constructeur 8C110BA8 et destructeur 8C110C80, `use_tool` 8C110D48, `watch_leader` 8C10DEF4.

- `TNpcPlayerCtrl(TObject *parent) : TObject(parent)` (vtable 8C27505C, compteur +0x20) : crée un
  `TNpcPlayer(meneur, i, p->+0x5FC, tl_00)` (0xEC octets) par joueur PNJ ; le destructeur fait
  `delete` des joueurs de type 6 et des PNJ sans meneur. Aides inline `is_npc()`, `is_type6()`.
- Aucun fait tiré des dumps.

Non tentées : constructeur 8C10C220, 8C10C53C, `run_task` 8C10C8C0, 8C10CA18, 8C10CF80, 8C10D090 à
8C10E1E8, 8C10ECC4, 8C10EEE4, 8C10F148 à 8C110290, 8C110984. Connues : 8C11133C, 8C10EE24,
8C111048, 8C110E3C (docs/179).

## permute.py

Trois lancements (`--jobs 2 --max-minutes 3`) : 8C04C2FC (MATCH après 22 essais, copie de pointeur
non naturelle ; forme ordinaire écrite ensuite, P8.1320), 8C0DA074 (9 octets, 3 000 essais),
8C1D7BFC (10 octets, 3 001 essais).

## Points à vérifier

- P4.29 : `TNpcPlayer_check_heal_option` 8C10EB78 reçoit un contrôleur (`NpcCtrl` : joueur +0x94,
  drapeaux +0x90), pas un `TNpcPlayer` (écrit `npc_ctrl_check_heal_option`) ;
  `Player_palette_action_available` 8C0D9F48 reçoit le `TLockOnCursor` (inutilisé), le joueur en
  second argument ; `npc_segment_is_clear` 8C110580 a un premier argument inutilisé.
- `text_buffer_ctor` / `text_buffer_dtor` sont `TextInput::TextInput` / `~TextInput` (docs/176) ;
  `text_buffer_reserve` est une méthode de `TextInput`.
- Global : table handakuten 8C2FD998 (5 u16), nommée `text_input_handakuten_table` dans le fichier ;
  `globals.csv` décrit 8C2FD970 comme `u32[15]` (en fait 20 u16 dakuten puis 5 u16 handakuten).
- `TNpcPlayer_watch_leader` incrémente +0x70 mais teste et remet à zéro +0x72 (code d'origine).
- Signatures : `TMainCursor(TObject *, unsigned short, short, short, short, float)` 8C0DAABC ;
  `TNpcPlayer(unsigned short, long, long, TObject *)` 8C10C220 ; `LockOn_draw_action_marker(c, float,
  short, short)` ; `set_attribute_lines(ItemAttr *, void (WindowPart::*)(long))`.
- `symbols/proofs.csv` non mis à jour (consigne).

## Vérifications

- `tools/run_proofs.sh` complet depuis le worktree : 1 229 fichiers, 0 échec, 0 erreur
  (12 885 fonctions recompilées).
- `python3 tools/check_proofs_symbols.py -v` : 0 contradiction ouverte ; aucune ligne « À RELIRE »
  pour les quatre fichiers (`proofs.csv` non mis à jour).

## Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 33 nouvelles (`random.seed(2026)`, `random.sample`), relues contre
`mw_compare.py` et `functions.csv` : **20/20 MATCH**. Noms cohérents sauf les réserves P4.29
ci-dessus (8C10EB78, 8C0D9F48) et les noms `text_buffer_*` de méthodes de `TextInput`.
