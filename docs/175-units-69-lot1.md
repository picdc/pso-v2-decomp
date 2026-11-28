# Phase 72, lot 1 : TObjCMAssignMenu et TRaderMapCore (neuves), TObjCMSprCharSelBG et TObjEneLappy (reprises)

## Point d'étape (fin du lot)

- **TObjCMAssignMenu** (neuve) : `tests/mwshc/units/TObjCMAssignMenu.cpp` créé, **+33 fonctions**,
  **39/42** (6 déjà prouvées ailleurs). Restent `TObjCMHairMenu::render` (8C099360, 1 426 octets, non
  tentée) et deux quasi-correspondances sans `@addr` (8C099AE4, 8C09A294).
- **TRaderMapCore** (neuve) : `tests/mwshc/units/TRaderMapCore.cpp` créé, **+31 fonctions**,
  **34/36** (3 déjà prouvées ailleurs). Restent deux quasi-correspondances sans `@addr` (8C101214,
  12 octets ; constructeur 8C1014F4, 24 octets).
- **TObjCMSprCharSelBG** (reprise, 32/33) : rien de neuf ; 8C196CA4 (1 324 octets) non tentée.
- **TObjEneLappy** (reprise, 29/31) : rien de neuf ; `on_death` (8C0516EC) : quatre formes de plus,
  sans succès ; constructeur (8C04FE4C) non tenté.
- Total : **+64 fonctions**, aucune unité complétée. Patterns : **P8.600 à P8.607** (docs/45), P8.172
  passé à « prouvé », P3.17 complété.
- Suite complète : 1 189 fichiers, 0 échec. `check_proofs_symbols -v` : 0 contradiction.

## TObjCMAssignMenu (8C098750-8C09AA90)

- Contenu : actions du menu principal (`cm_main_menu_open_*`, pointeurs de membres de
  `TObjCMMainMenu` écrits en fonctions C sur le menu), `chara_making_confirm_name`,
  `dressing_room_pay_fee`, puis cinq sous-écrans : `TObjCMAssignMenu` (choix d'une pièce),
  `TObjCMHairMenu`, `TObjCMAutoMkData`, `TObjCMProportion`, `TObjCMName` ; enfin les lectures de
  manette de la création (structure 8C47A998 : `repeat_buttons` +4, `repeat_count` +8, `on` +0xC,
  `pressed` +0x10, `repeat` +0x14 ; remise à zéro par copie de 8C2905FC).
- Les `create` des sous-écrans déplient leur constructeur (défini dans la classe) ; le constructeur
  de `TObjCMAssignMenu` (8C09894C) reste une fonction (appelé par 8C098A58, prouvé ailleurs).
- Formes notables :
  - icône : `static inline void draw_icon(long id, Vec2f pos, float a)` (structure par valeur,
    P8.600) ;
  - `if (!(t < 0.33f)) t = 1.0f; else t /= 0.33f;` pour le bloc `1.0` placé avant la division ;
  - `!(idx >= 7)` (P7.28) ; `0.33999997f` écrit tel quel (P8.542) ;
  - fin d'un `else if` de fondu : `{ if (…) { …; m_flags |= 1; } return; }` (P8.172, prouvé ici) ;
  - écritures `cm_camera_state = 1; cm_character_rot_y = 0;` dans l'ordre inverse de l'image (P8.606) ;
  - copie de `cm_screen_params` (11 flottants, `CmScreenParams p = …`) puis `p.f[3]`.
- Champs : `TObjCMAssignMenu` +0x20 visuel, +0x24 armé, +0x28 pièce, +0x2C valeur, +0x30 nombre,
  +0x34 rang, +0x38 options, +0x3C masque, +0x40 compteur, +0x44 ouvert, +0x48 fondu ;
  `TObjCMAutoMkData` +0x24 étape, +0x28 trame, +0x2C couleurs cibles, +0x34 proportions cibles,
  +0x3C fondu ; `TObjCMProportion` +0x24 armé, +0x28 actif, +0x2C fondu ; `TObjCMName` +0x24 clavier
  créé, +0x28 clavier, +0x2C compteur, +0x30 ouvert, +0x34 fondu.

### Impasses

- **8C099AE4** `TObjCMAutoMkData::run_task` (117 octets, `case 3`) : formes essayées : locale `c`
  par composante, sans locale, `(target - c) * t + c`, inline `blend()`. `permute.py` : MATCH en 159
  essais, mais seulement avec `#pragma opt_common_subs off` et `#pragma scheduling off` (ne compte
  pas, P8.326 ; les mêmes changements sans pragma gardent 117 octets). La fin `else if (blend_frame
  >= 120) return;` reproduit la comparaison morte de l'image (P7.15), non vérifiée au-delà de l'écart.
- **8C09A294** `TObjCMProportion::render` (66 octets) : `lo`/`hi` locaux (de 75 à 66 octets), icône
  par inline, par copie directe, inline à arguments permutés. `permute.py` : 75 octets au mieux
  (3 002 essais).
- **8C099360** `TObjCMHairMenu::render` (1 426 octets) : non tentée (couleur ARGB construite octet par
  octet puis copiée sur quatre sommets, deux boucles de polygones, trame de 124 octets).

## TRaderMapCore (8C101208-8C103698)

- Contenu : chargement (rel de la zone `"r.rel"` et texture `"r"`, `RaderMapFrame.pvm`, modèle
  `obj_f_enemy.bml`), libération, constructeur (quatre `TRaderPlayer` dépliés), `run_task`, `render`,
  carte du coin et carte pleine, orientation, marqueurs de joueurs et d'objets, cadres, `update`,
  pièces révélées, ajout de marqueurs (64 × 20 octets), défilement et zoom de la carte, couleur ARGB,
  états des pièces par étage (THeap de 0x1000 octets, 18 tampons).
- Options du fichier : `-O4 -cw_inline noauto` : `rader_map_set_min_depth` (8C101208), définie en tête,
  reste appelée partout (P3.17 complété) ; les méthodes définies dans la classe restent dépliées.
- Pool de chaînes : les données de l'unité sont écrites dans l'ordre de l'image (noms des modèles,
  descripteur BML, `TRaderPlayer_name`, `TRaderMapCore_name` après `release_assets`), plus une variable
  sans lecteur pour `"RaderMapFrame.pvm"` (P8.601, hypothèse).
- Formes notables : `if (p) { if (hidden(p)) return; } else return;` (P8.602) ; locales initialisées
  déclarées au point d'usage pour l'ordre de pile (P8.603) ; inline `1 / -1` (P8.604) ;
  `!((unsigned long)(area - 13) <= 1)` (P8.605) ; sauvegarde de l'état Ninja dans l'ordre drapeau,
  matériau, `and`, `or`, puis `|= 0x810` (comme `TBoss2Tentacle`) ; inlines `RaderMapMarker::clear()`
  et `set(p)` (la copie de `client_id` hors de l'inline) ; branches écrites dans l'ordre de l'image
  (`if (p) {…} else clear`, `else if (team) {…} else clear`) ; second indice `j` dans le constructeur.

### Impasses

- **8C101214** `rader_map_draw_cnk_model` (12 octets) : ordre des trois premières lectures. Essayés :
  quatre ordres d'instructions, `n` en deux temps, `unsigned long *`, `short n`, locale initialisée.
  `permute.py` : 11 octets au mieux (3 000 essais).
- **8C1014F4** constructeur (24 octets) : ordre des lectures des modèles du `TBinModel`. Essayés :
  pointeur `BinModelEntry *e`, `(models + 2)->object`. `permute.py` : 4 octets au mieux, avec
  `#pragma opt_propagation off` (ne compte pas).

## TObjCMSprCharSelBG et TObjEneLappy (reprises)

- **8C196CA4** (1 324 octets) : non tentée (tables statiques initialisées au premier appel, P4.17 ;
  textes, polygones, deux boucles).
- **8C0516EC** `on_death` : essayés en plus de la phase 71 : `if (f & 4) return;` puis `return;` en fin
  de branche, `return;` dans le `if` interne, `else { return; }` interne (125 octets), `else { if
  (phase == 5) return; … }`. Restent 82 octets (P8.469).
- **8C04FE4C** constructeur : non tenté. La classe du fichier dérive de `TObject` avec des remplissages ;
  le constructeur demande une base `TObjEnemy` déclarée (constructeur 8C012008, slot 90), donc une refonte
  de la classe qui touche les 22 fonctions du fichier.

## permute.py

- 8C099AE4 : MATCH en 159 essais, avec deux pragmas (ne compte pas).
- 8C09A294 : 75 octets au mieux (3 002 essais, 160 s).
- 8C101214 : 11 octets au mieux (3 000 essais).
- 8C1014F4 : 4 octets au mieux (3 000 essais), avec `opt_propagation off`.

## Points à vérifier

- `symbols/signatures.csv` donne `this` = `TRaderMapCore` à 8C101284 (`TRaderMapCore_draw_node_tree`) :
  c'est un `NJS_CNK_OBJECT` (drapeaux +0, modèle +4, position +8, angles +0x14, échelle +0x20, enfant
  +0x2C, frère +0x30 ; récursion sur les deux). La preuve passe le nœud en `void *` (avec un `#define`)
  pour ne pas ouvrir de contradiction ; le nom `TRaderMapCore_` est trompeur (P4.29).
- `cm_main_menu_open_*` et `chara_making_confirm_name` agissent sur `TObjCMMainMenu` (pointeurs de
  membres de `cMMainMenu_states`) : écrites en fonctions C sur le menu, noms de `functions.csv` gardés.
- Globales posées par `@sym` ou définies : `cm_assign_menu_bar_widths` 8C290540 (f32[10]),
  `cm_assign_menu_option_sprites` 8C290568, `..._mode1` 8C290584, `cm_auto_make_hints` 8C30CC50
  (paire), `chara_making_input` 8C47A998 (structure, 6 mots), `chara_making_input_init` 8C2905FC,
  `chara_making_pad_keys` 8C30CCAC, `chara_making_pad_key_bits` 8C30CCBC, `chara_making_repeat_masks`
  8C30CCCC, `cm_name_sprite_pos` 8C30CCA0, `cm_proportion_bg_colors` 8C47A958, `..._bar_points`
  8C47A968, `..._bar_colors` 8C47A988, polygones 8C30CC7C et 8C30CC8C, `radar_markers` 8C4E5F48
  (64 × 20 octets), `radar_camera` 8C4E6458 et `area_map_camera` 8C4E6498 (NJS_CAMERA),
  `rader_map_part_color` 8C316A64 (NjsArgb), `area_map_default_center` 8C316AE4,
  `rader_map_highlight_flag` 8C4E644C (octet) et `rader_map_highlight_value` 8C4E6450.
- `rader_map_frame_pvm_name` : variable supposée (P8.601), absente de l'image.
- `-cw_inline noauto` sur `TRaderMapCore.cpp` : à garder si d'autres fonctions de l'unité sont ajoutées.

## Auto-contrôle (graine 2026)

- 20 fonctions tirées parmi les 64 `@addr` du lot : toutes MATCH, nom et taille cohérents avec
  `functions.csv` (`TRaderMapCore_update` 986, `rader_map_draw_corner_map` 584,
  `dressing_room_pay_fee` 80, etc.) : **20/20**.
