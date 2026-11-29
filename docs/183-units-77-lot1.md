# Phase 80, lot 1 : unités TQuestThread et TScene

Spec : `specs/079-units-98/`. Deux unités ouvertes, fichiers existants. Patterns versés : P8.1240
à P8.1246 (docs/45). `symbols/proofs.csv` n'est pas modifié (intégration par l'agent principal).

## Bilan

| Unité | Avant | Après | Nouvelles | Reste |
|---|---|---|---|---|
| `TScene` (`units/vt8C26C9D0.cpp`, 8C03056C-8C03280C) | 7/41 | 39/41 | 32 | 1 near, 1 non tentée |
| `TQuestThread` (`units/TQuestThread.cpp`, 8C173050-8C174BAC) | 4/44 | 31/44 | 27 | 1 near, 12 non tentées |

- 59 fonctions nouvelles recompilées à l'octet (59/59 MATCH).
- `tools/run_proofs.sh` complet : 1 228 fichiers, 0 échec, 12 911 fonctions identiques.
- `python3 tools/check_proofs_symbols.py -v` : 0 contradiction.
- Aucune unité complète : les deux restent `@unit-partial`.

## TScene (`units/vt8C26C9D0.cpp`)

Le fichier passe au plug-in R3 (`@compiler r3ide`). Les cinq fonctions déjà prouvées y
correspondent toujours. `system_init` ne correspond qu'avec lui.

Fonctions prouvées, par famille :

- Système (forme du `sbinit.c` du Katana SDK, P8.1244) : `system_init` 8C03071C,
  `system_shutdown` 8C030864, `system_finish_libraries` 8C0308EC.
- Fichiers de zone : `scene_load_area_files`, `scene_load_collision_rel`, `scene_load_n_rel`,
  `scene_load_d_rel`, `scene_load_t_rel`, `scene_load_tam_file`,
  `scene_patch_online_mine_map_header`, `scene_compile_direct_objects`,
  `scene_release_area_buffers`, `scene_reload_area_files`.
- `TScene` : constructeur 8C031358, destructeur 8C0313E4, `render` 8C0316EC.
- Tables `.tam` : `scene_validate_texture_anims`, `scene_find_uv_scroll_entry`,
  `scene_find_texture_anim_entry`, `TEF_PvrWave_create`.
- Dessin : `TScene_draw_sections`, `TScene_draw_sections_with_lod`,
  `scene_draw_direct_objects`, `scene_draw_static_objects`, `scene_draw_motion_objects`.
- Visibilité et animation : `scene_section_set_visible`, `scene_point_within_distance`,
  `scene_point_near_camera`, `scene_section_in_view_cone`, `scene_update_motion_frames`,
  `scene_update_texture_anims`.
- Texture déformée : mise à jour 8C03063C (impasse de la phase 3 levée, voir plus bas).

Formes utiles :

- Chaînes : pool du fichier en `scene_strings` 8C2F3E80 (+0x6 "c.rel", +0xC message, +0x30
  "n.rel", +0x36 "d.rel", +0x3C "t.rel", +0x42 ".tam", +0x47 "..") ; confirme P8.122.
- `!(scene_get_file_size(name) > limite)` et non `<=` (famille P8.684).
- `switch` à deux `case` pour `zone == 1 || zone == 2` (P8.1241).
- Recherche dans la table `.tam` : drapeau lu dans un `long` (P8.1240) ; `p[1] / 2` passe par
  `__l_divs` (P3.10) ; copie d'entrée de 20 octets par `*uv = *e` (structure alignée sur 4).
- `scene_compile_direct_objects` : locales en tête dans l'ordre des registres (P8.406), `j` et la
  taille sur la pile (P8.30), second test de boucle par `if (i > n - 1) break;` (P8.126), `dst++`
  dans chaque branche (P8.1246).
- `scene_section_in_view_cone` : `NjsLine l;` déclaré avant `Vec3f cp;` (P8.30).
- `|= 0x4000U`, `|= 0x2000U` (P8.1242).
- Arguments `short` de `cnk_scroll_uv_by_texture_id` : pas d'extension chez l'appelant (P2.4).

Texture déformée 8C03063C : `unsigned short oy = dy[idx];`, `unsigned short u = dx[idx] + x;`,
pointeur de pixels déclaré avant le tampon mais affecté après lui, `dst += w` dans l'incrément de
la boucle. `tools/permute.py` a donné les deux premières formes (33 → 10 octets), le reste à la
main. Elle est écrite en fonction libre au nom neutre (`wave_texture_update_8C03063C`, paramètre
`void *`) : voir les points à vérifier.

## TQuestThread (`units/TQuestThread.cpp`)

Aucun nom ni type n'est tiré des dumps (quêtes, dumps patchés) ; tout vient du désassemblage.
Les noms des `@addr` sont ceux de `symbols/functions.csv`, en `extern "C"` sauf les méthodes dont
la vtable est connue (`class-hierarchy.csv`).

Fonctions prouvées :

- Registres et données : `quest_data_destroy_for_area`, `quest_get_register`,
  `quest_set_register`, `memset_wrap_8C173860`, `quest_get_title`, `sub6x77_handler` (P8.1243),
  `quest_clear_registers`, destructeur de `TQuestData` 8C1737B4.
- Gestionnaires d'étage : `quest_floor_handlers_reset`, `quest_floor_handlers_release`,
  `quest_set_floor_handler`, `quest_clear_floor_handler` (blocage `for (;;)` si l'index dépasse 17).
- Fils : constructeur de `TQuestThread` 8C173954 (copie de l'état de 0x84 octets, compteur pris
  dans la table d'étiquettes), `TQuestThread_create`, `TQuestThread_create_stage`.
- Tableau : destructeur de `TQuestThreadBoard` 8C173FB4, `TQuestThreadBoard_create`.
- Fenêtres d'objet : destructeurs de `TObjItemNameEntry` et `TObjItemOKWindow`, trois `create`,
  `award_item_set_recipient_name`, `award_item_get_name`, `TQuestThread_get_menu_choice`,
  `TQuestThread_is_list_confirmed` (`return c ? 1 : 0;`, confirme P8.255/P8.284),
  `TQuestThread_get_list_value`.

Formes utiles : `operator new` de classe qui bloque (P8.1245) ; `if (t) { …; return t; } else {
for (;;) ; }` ; état de fil `QuestThreadState` à +0x28 de `TQuestData` (registres en +0x30 =
état +8).

## Impasses

- `TScene_update_section_visibility` 8C031C98 (668 octets, near à 19 octets) : tout correspond
  sauf le rangement d'un bloc. L'image place le bloc « invisible » du second cône après le bloc
  « visible » du produit scalaire. Formes essayées : `sec++` dans la boucle, en fin de corps, dans
  chaque branche (de 381 à 19 octets) ; test `ip` écrit `ip < 0 || ip >= 0.5f` puis
  `!(ip < 0.0f) && ip < 0.5f` ; `continue` contre `else`. `tools/permute.py` : 3 000 essais, 11
  octets au mieux (drapeaux lus dans une locale, rien d'exploitable).
- `TQuestThread_create_floor_handler` 8C173B54 (near, 18 octets) : r12/r13/r14 permutés entre
  l'étage, les données de quête et l'objet neuf. Essais : locale `floor`, sans locale (deux
  lectures de `current_floor`), `return 0` anticipé, étiquette en locale, objet en locale déclarée
  en tête.
- `scene_update_texture_anims` : la décrémentation se lit `value--; if (value < 0)` (l'image relit
  le champ après l'écriture) et non `--value < 0`.

Non tentées : `TScene_update_section_visibility_with_lod` 8C031F34 (1 130 octets, statiques
locales gardées) ; dans TQuestThread les trois constructeurs de `TQuestData`,
`quest_script_create`, `quest_data_create_for_area`, les deux `run_task`, le constructeur de
`TQuestThreadBoard`, les constructeurs de `TObjItemNameEntry`, `TObjItemNameSelect`,
`TObjItemOKWindow` et `quest_keyboard_read_recipient_name`.

## tools/permute.py

Quatre appels (`--jobs 2 --max-minutes 3`) :

- 8C032748 `scene_update_motion_frames` : MATCH en 330 essais par `|= (unsigned long)0x4000` ;
  forme ordinaire retenue `0x4000U` (P8.1242), qui lève aussi 8C03280C.
- 8C03280C `scene_update_texture_anims` : 10 octets, rien (levé à la main par `0x2000U`).
- 8C031C98 : 19 → 11 octets, non retenu.
- 8C03063C : 33 → 10 octets, puis MATCH à la main.

## Points à vérifier par l'agent principal

- 8C03063C est nommée `TEF_PvrWave_update_texture` (this `TEF_PvrWave` dans signatures.csv), mais
  son seul appelant, le slot 1 de la texture déformée (8C0306F0), lui passe son propre `this`. La
  classe est `TPvrWaveTexture` (vt8C26C9D0). Renommage proposé : `TPvrWaveTexture_update_texture`.
  La preuve l'écrit en fonction libre au nom neutre pour ne pas ouvrir de contradiction.
- `TQuestThread_get_menu_choice` 8C174820, `TQuestThread_is_list_confirmed` 8C174B68,
  `TQuestThread_get_list_value` 8C174B8C lisent une fenêtre en +0x20 ou +0x64 de `this`. Dans
  `TQuestThread`, +0x20 est le début de l'état de fil copié : le préfixe `TQuestThread_` est
  douteux (classes des fenêtres d'objet, voisines en adresse). Les preuves passent par des
  structures neutres en `extern "C"`.
- `scene_point_within_distance` / `scene_point_near_camera` : le second flottant (fr5, 100.0 aux
  sites) n'est pas lu ; signatures à deux et trois flottants gardées.
- Le passage du fichier TScene à `r3ide` est un choix de compilateur par fichier : à confirmer
  dans `proofs.csv`.

## Auto-contrôle (graine 2026)

20 fonctions tirées au hasard parmi les 59 nouvelles (`random.seed(2026)`), relues contre le
désassemblage et recompilées : 8C03063C, 8C030ACC, 8C030B94, 8C030C28, 8C031358, 8C0313E4,
8C0316EC, 8C0324B0, 8C032648, 8C03280C, 8C173798, 8C173850, 8C173860, 8C173878, 8C17389C,
8C1738C4, 8C173904, 8C1744B8, 8C174520, 8C174B68. Résultat : 20/20 MATCH, relocations vérifiées
contre l'image (`@sym`). Une remarque de nommage en sort (8C03063C, ci-dessus).
