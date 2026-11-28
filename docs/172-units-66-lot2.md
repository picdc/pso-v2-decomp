# Phase 69, lot 2 : unités sans fichier d'unité

**Point d'étape** (fin du lot) : 113 fonctions ajoutées dans six fichiers neufs, deux unités complètes
(TParticleCtrl, TObjDoor). Suite complète : 0 échec ; `check_proofs_symbols` : 0 contradiction.
Restes : grosses fonctions non tentées et quatre quasi-correspondances (ci-dessous).

## Résultats par unité

| Unité | Avant | Ajoutées | Après | Fichier |
|---|---|---|---|---|
| TParticleCtrl | 2/31 | +29 | **31/31** (`@unit`) | `tests/mwshc/units/TParticleCtrl.cpp` |
| TObjDoor | 5/24 | +19 | **24/24** (`@unit`) | `tests/mwshc/units/TObjDoor.cpp` |
| TWindowKeyBoardHard | 1/18 | +15 | 16/18 | `tests/mwshc/units/TWindowKeyBoardHard.cpp` |
| TBoss4DarkFalz | 4/33 | +25 | 29/33 | `tests/mwshc/units/TBoss4DarkFalz.cpp` |
| item | 1/28 | +20 | 21/28 | `tests/mwshc/units/item.cpp` |
| TWindowSubAreaMapDisp | 7/37 | +5 | 12/37 | `tests/mwshc/units/TWindowSubAreaMapDisp.cpp` |

Total : **+113 fonctions**, 2 unités complétées. Compilateur `r3ide` partout.

## Notes par unité

- **TParticleCtrl** : quatre constructeurs surchargés. Le nom d'`@addr` doit être le symbole entier
  (`___ct__13TParticleCtrlFP5Vec3fP13ParticleEntryllll`), sinon il est la sous-chaîne de la variante
  `…Us`. `TObject_queue_destruction_safe` (8C0A7F14) est une fonction C de l'unité. `run_task` fait
  848 octets (Ghidra n'en garde que 720 et perd le corps) : patterns P8.345 et P8.346.
- **TObjDoor** : `is_near_camera` est dépliée dans `render` quand elle est définie avant. Les
  fonctions sont donc rangées dans l'ordre des adresses. Les objets du modèle passent par des
  accesseurs inline (`bml_object`, `bml_motion`, comme `TObjLazerFence4`) ; sans eux, r1/r3 et r4/r5
  sont permutés. Constructeur : `closed_anim_frame = locked_anim_frame = 0.0f;` (deux affectations
  séparées : 17 octets d'écart). Les tables de pointeurs de membres de `run_task` et `render` sont des
  tableaux `static` locaux (copiés depuis 8C30AC1C et 8C30ACAC au premier appel).
- **TWindowKeyBoardHard** : `set_upper_only_mode` déplie `set_ascii_mode` (ordre des adresses).
  `switch` avec `case 0: case 1: break;` explicite pour garder la table de saut. Pattern P8.347
  (`(long)ch >= 97`). Restent `dispatch_special_key` (8C1E0A30, ~1 340 octets) et
  `keycode_to_char` (8C1E103C, ~860 octets, tables par disposition) : non tentées.
- **TBoss4DarkFalz** : base `TObjEnemy` (destructeur 8C0120F4) ; slot 86 (+0x160) appelé par
  `award_defeat`. `restore_hud` est une méthode qui ne lit pas `this` (r4 passé par le destructeur),
  `darkfalz_draw_screen_fade` reçoit un premier entier inutilisé (couleur en r5). Écritures de
  position et d'angle des joueurs : pointeurs de champs gardés (comme P8.15), dans un mutateur inline
  de `TObjPlayer`. Stockage de l'état d'ennemi : inline `map_enemy_state_store` (borne 0..0xB4F).
  Non tentés : constructeur (8C1AD9E8, 614 octets), `darkfalz_compile_effect_models` (8C1AD40C),
  `TBoss4DarkFalz_draw_model` (8C1AD660).
- **item** : `item_get_encoded_v2_type` est dépliée dans `item_get_icon_index` et
  `item_convert_to_v1_compatible` (comme dans l'image). `srank_name_char_encode` est définie après
  `srank_weapon_build` pour rester appelée. Boucles `i != 3` (P7.4). Non tentés : 8C1C93B8
  (`item_test_usage_flags`, 800 octets), 8C1C9980, 8C1C9C98, 8C1CA244.
- **TWindowSubAreaMapDisp** : l'unité contient aussi les décorations `TObjCity_Season` (base, vtable
  8C282688) ; ajoutés : constructeur et destructeur de la base, `city_season_model_for_object`,
  `run_task` et destructeur de `TObjCity_Season_EasterEgg` (le destructeur de la base y est déplié).
  La fenêtre elle-même n'est pas traitée. Découpage à vérifier : la fenêtre et les décorations sont
  probablement deux unités.

## Impasses (quasi-correspondances, sans `@addr`, forme gardée dans le fichier)

| Adresse | Fonction | Écart | Formes essayées | permute.py |
|---|---|---|---|---|
| 8C1AD904 | `sub6x19_handler` | 10 octets (paquet r13 et boss r14 inversés) | v local ou relu, déclarations en tête, test de validité inline (pire), `s` long | 3 342 variantes, 3 min : 10 octets |
| 8C1C9900 | `item_get_encoded_v2_type` | 9 octets (deux retours nuls échangés) | `default` dans le switch, ternaire, type en local | 3 793 variantes, 3 min : 9 octets |
| 8C1C9F14 | `srank_name_decode` | 80 octets (un `extu.b` de trop décale la suite) | test en tête, pointeur local, ordre des octets, `\|=` séparé, `hi` long | 3 536 variantes : 2 octets avec `char w` (forme fausse, w tronqué), non retenue |
| 8C1C9FDC | `srank_weapon_build` | 145 octets (test du tampon local supprimé par mwshc) | `if (buf)`, pointeur local, encodeur inline | non lancé (écart trop grand) |

## Usage de permute.py

Trois appels (`--jobs 2 --max-minutes 3`), aucun MATCH, aucune correspondance à pragma.

## Patterns versés dans docs/45

P8.345 (`if (c) x = 0; else return;` : saut par-dessus le pool et retour mort), P8.346 (mutateur
inline à deux flottants : chargements avant écritures), P8.347 (`unsigned short` comparé à une
constante : `cmp/hs` sans transtypage, `cmp/ge` avec `(long)`).

## Points à vérifier par l'agent principal

- `TObjDoor` : `@sym 8C30AB78 door_plate_argb` (couleurs de plaque, 16 octets par entrée) alors que
  `globals.csv` nomme `door_plate_colors` 8C30AB7C (f32[36]) ; et `door_motions` 8C47A724,
  `door_objects` 8C47A72C sont des structures qui couvrent des globales séparées de `globals.csv`.
- Noms posés par `@sym` absents de `globals.csv` : `kbh_*` (8C336C84..8C336F68, 8C2FDCEA,
  8C2FDDFE), `darkfalz_effects` 8C4F25F8, `darkfalz_models` 8C4F2D80, `darkfalz_effect_objects`
  8C4F25E0, `darkfalz_files` 8C330C40, `darkfalz_fade_points` 8C330C88, `darkfalz_arena_center`
  8C330CA8, `darkfalz_intro_center` 8C330C70, `darkfalz_warp3_center` 8C330C7C,
  `city_season_sphere` 8C294980, `door_files`, `door_spheres`, `door_strings`.
- `TBoss4DarkFalz_restore_hud` est prouvée comme méthode `restore_hud` (ne lit pas `this`), et
  `darkfalz_draw_screen_fade` avec un premier paramètre inutilisé (P4.29).

## Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 113 ajoutées (`random.seed(2026)`, `random.sample`) et recompilées :
**20/20 MATCH** (8C082F40, 8C0A7A00, 8C0A7AE0, 8C0A7F14, 8C1AD5BC, 8C1AD860, 8C1ADEB4, 8C1ADF7C,
8C1AE044, 8C1AE2E4, 8C1AE520, 8C1AE614, 8C1C98A4, 8C1C98C0, 8C1C98E0, 8C1C9948, 8C1CA500,
8C1D8790, 8C1E05F0, 8C1E1474). Noms relus contre `function-names.csv` : `check_proofs_symbols`
sans contradiction.
