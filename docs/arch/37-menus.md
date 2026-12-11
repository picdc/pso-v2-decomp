# 37 — Menus, fenêtres, texte et HUD

_Lot 3 de la phase 138 (US3). Vue d'ensemble du jeu : [30-jeu.md](30-jeu.md). Rendu bas niveau (Ninja,
quads, FPSCR) et arbre des tâches : lot 1, [10-moteur.md](10-moteur.md). Contenu des boutiques et de
l'inventaire : [33-objets.md](33-objets.md). Messages et tableaux de quête : [36-quetes.md](36-quetes.md)._

Niveaux : **prouvé** = fonction recompilée à l'octet (listée dans `symbols/proofs.csv`, source dans
`tests/mwshc/`) ; **analyse certaine** = lu dans le code ou une table sans doute ; **probable** ;
**hypothèse**. Le nom d'une fonction prouvée reste celui de `symbols/` (confiance souvent « probable ») :
le comportement est prouvé, le nom est une lecture.

## 1. Rôle

Le sous-système des fenêtres affiche tout ce qui est en 2D au-dessus de la scène :

- les fenêtres génériques (`TWindowBase` et ses filles) : cadre texturé, ouverture et fermeture
  animées, parties (texte, jauges, icônes, nombres) ;
- les menus à curseur (`TWindowMenu`, `TWindowMenuIconLine`, `TWindowMenuInfomation`) ;
- le menu principal (bouton Start) et ses sous-fenêtres (`TWindowMainMenu`, `TWindowSub*`) ;
- le HUD : état du joueur, coéquipiers, palette d'actions, verrouillage, minuterie, nom de zone, radar ;
- le texte : police, codes de couleur, textes de la langue, messages, bulles, journal ;
- les saisies : chat, clavier, word select, symbol chat ;
- les écrans du frontend (titre, options, connexion : classes `TAd*`).

Tout est fait de `TObject` (arbre des tâches, lot 1). Une fenêtre est une tâche ordinaire : son
`run_task` (slot 1) met à jour l'état, son `render` (slot 2) dessine.

## 2. Schéma d'appel

```
area_create_common_objects 8C122F68            (chaque zone, docs/arch/35-cartes.md)
├─ new TWindowCtrlMain(tl_01)   8C1BF204        crée TWindowCtrlMainKiller, qui crée les 2 racines
│    run_task 8C1BF2CC  : mark_overlapped_windows 8C0DCBE8, bornes écran 8C1BF388,
│                         window_root->run_tasks, hud_window_root->run_tasks
│    render   8C1BF30C  : alpha, clip caméra, window_root->render_nodes, hud_window_root->render_nodes
└─ new TWindowCtrl(tl_00)       8C0DCD10        window_ctrl 8C480920 (singleton)
     ├─ crée : TWindowMainMenu (window_main_menu 8C4EC8E0), infos, BreakIn, Status,
     │         3 SimpleStatus, ActionPalette, Chat ; en bataille TWindowArea("Battle")
     └─ run_task 8C0DD13C : show_hud_staggered 8C0DD160 puis update_hud_windows 8C0DD274
          └─ 15 mises à jour : statut, coéquipiers, palette, verrouillage, chat, carte,
             bulles, bouton Start (menu principal), infos, option du salon, liste courte,
             zone, délai d'objet, minuterie, couleur pulsée

Toute fenêtre TWindowBase (enfant de window_root ou hud_window_root) :
  run_task (slot 1) 8C0DB600 : update_open_close 8C0DB670, animate_rect 8C0DB794, window_parts_update 8C0E1F6C
  render   (slot 2) 8C0DB630 : get_draw_rect (slot 5, vtable+0x1C), contour, draw_frame 8C0DB938,
                               window_parts_render 8C0E1FAC

Frontend (hors zone de jeu) :
  frontend_mode_run 8C1CC1F0 → (demande 8C4F3940) → frontend_screen_create_requested 8C1CC4D4
       └─ switch frontend_next_screen 8C334B78 : new TAd<écran>  (24 écrans)
```

## 3. Objets racines et création

| Adresse | Nom | Rôle | Preuve | Niveau |
|---|---|---|---|---|
| 8C122F68 `area_create_common_objects` | crée `TWindowCtrlMain` (0x20 octets, parent tl_01) puis `TWindowCtrl` (0xB8, parent tl_00), le radar `TRaderMapCore` (0x1C4, parent tl_05) | `tests/mwshc/units/areas_8C122EC8.cpp` | prouvé |
| 8C1BF204 `TWindowCtrlMain_ctor` | crée le gardien sous tl_particle, rangé en 8C4F36BC `window_ctrl_killer` | `tests/mwshc/units/TWindowCtrlMain.cpp` | prouvé |
| 8C1BF3D8 `TWindowCtrlMainKiller_ctor` | crée les racines absentes : `new TObject(0)` pour 8C4F36A0 `window_root` et 8C4F36A4 `hud_window_root` | idem | prouvé |
| 8C1BF468 `TWindowCtrlMainKiller_dtor` | détruit les deux racines (hud puis window) | idem | prouvé |
| 8C1BF2CC `TWindowCtrlMain_run_task` | marque les fenêtres recouvertes, met à jour les bornes d'écran, fait tourner les deux racines | idem | prouvé |
| 8C1BF30C `TWindowCtrlMain_render` | 8C0C5690 `blend_mode_set_alpha`, 8C0A3094 `camera_screen_save_disable_clip`, rendu des deux racines, 8C0A30E4 `camera_screen_restore` | idem | prouvé |
| 8C1BF368 `window_roots_exist` | 1 si les deux racines existent | idem | prouvé |
| 8C1BF388 `window_update_screen_bounds` | bornes 8C4F36A8 `window_screen_limit_x` à 8C4F36B4 = vue caméra 8C47FAD4 `camera_screen` (+0x14..+0x20) × 32 | idem | prouvé |
| 8C0DCCB4 `window_ctrl_system_init` | vide le menu principal, 8C2259EC `message_log_init`, `window_ctrl` = 0 | `tests/mwshc/units/window_ctrl_system.cpp` | prouvé |
| 8C0DCCDC `window_ctrl_system_release` | détruit `window_ctrl`, 8C225A44 `message_log_release`, 8C18C048 `window_main_menu_destroy` | idem | prouvé |

Les racines ne sont pas des enfants de l'arbre principal : seul `TWindowCtrlMain` les fait tourner et
les dessine. Une fenêtre créée avec le constructeur court va sous `window_root` ; les fenêtres du HUD et
les bulles sont créées sous `hud_window_root` (constructeur à parent explicite) (prouvé,
`tests/mwshc/units/TWindowBase.cpp`, `tests/mwshc/units/TWindowStatus.cpp`).

## 4. `TWindowBase` : la fenêtre de base

Vtable 8C272C30 (classe TWindowBase), fille de `TObject` (8C26CAA4), 0x68 octets (`build/src/include/types.h`).
Unité entière prouvée : `tests/mwshc/units/TWindowBase.cpp` (8C0DB534-8C0DCBE8, compilateur r3ide).

### 4.1 Structure (offsets)

Source : `symbols/field-names.csv` (classe TWindowBase) et la preuve.

| Offset | Champ | Rôle |
|---|---|---|
| +0x00..+0x1F | `TObject` | nom +0x00, drapeaux de tâche +0x04, liens, vtable +0x18 |
| +0x20 | priority (f32) | priorité d'affichage ; règle la profondeur |
| +0x24 | transition_frames | compteur de l'effet de fermeture (écrasement) |
| +0x28 | f_0028 | copie de def+0x18 ; décale l'ouverture de 7,5 trames |
| +0x2C | part_count | nombre de parties |
| +0x30 | amount (parts) | tableau de pointeurs de parties (`new[]`) |
| +0x34 | window_flags (u32) | état ; voir 4.2 |
| +0x38..+0x44 | target_x, target_y, target_width, target_height | rectangle cible |
| +0x48..+0x54 | rect_x, rect_y, rect_width, rect_height | rectangle courant (animé) |
| +0x58 | rect_anim_frames | pas restants de l'animation du rectangle |
| +0x5C | depth | profondeur Z calculée |
| +0x60 | f_0060 | ordre entre fenêtres qui se recouvrent |
| +0x64 | open_frames | trames depuis l'ouverture ; 7,5 = ouverture finie |

### 4.2 Drapeaux `window_flags` (+0x34)

Lus dans `TWindowBase_init`, `open`, `close`, `update_open_close`, `find_overlapping` (prouvé,
`tests/mwshc/units/TWindowBase.cpp`).

| Bit | Sens |
|---|---|
| 0x001 | ouverte (état visé) |
| 0x002 | transition en cours (ouverture ou fermeture) |
| 0x004 | inversion demandée pendant la transition |
| 0x008 | rectangle intérieur plein écran (0, 0, 640, 480) |
| 0x010 | détruire après fermeture (pose `TO_QUEUE_DESTRUCTION` sur la tâche) |
| 0x020 | muette : pas de son d'ouverture (0x50003) ni de fermeture (0x50004) |
| 0x040 | marge de bord (8C0DEADC `window_rect_apply_border_inset`) |
| 0x080 | décalage d'en-tête (8C0DEB04 `window_rect_apply_header_offset`) |
| 0x100 | participe au test de recouvrement |
| 0x200 | prioritaire dans le recouvrement |
| 0x400 | recouverte (calculé chaque trame par 8C0DCBE8 `TWindowCtrlMain_mark_overlapped_windows`) |

Une fenêtre fermée reçoit aussi le bit `TObject` 0x10 (pas de rendu). Les fenêtres du HUD sont créées
avec le bit `TObject` 4 (pas de `run_task`) puis montrées par `TWindowCtrl` (§7).

### 4.3 Vtable (slots)

La vtable a un en-tête de deux mots : le slot n est à vtable + 8 + 4 × n (`TWindowBase_render` appelle
`vtable[7]`, soit le slot 5 à +0x1C ; `symbols/method-names.csv`).

| Slot | Offset | Base | Rôle |
|---|---|---|---|
| 0 | +0x08 | 8C0DB5A8 `TWindowBase_dtor` | détruit les parties, rend la profondeur |
| 1 | +0x0C | 8C0DB600 `TWindowBase_run_task` | ouverture/fermeture, rectangle, parties |
| 2 | +0x10 | 8C0DB630 `TWindowBase_render` | contour, cadre, parties |
| 3, 4 | +0x14, +0x18 | hérités de `TObject` | ombres, etc. (lot 1) |
| 5 | +0x1C | 8C0DC9A0 `TWindowBase_get_draw_rect` | rectangle de dessin ; 8C1196B0 `TWindowAddition_get_draw_rect` le décale |

`run_task` et `render` de base sont prouvés dans `tests/mwshc/families_p12.cpp`.

### 4.4 Fonctions

| Adresse | Nom | Rôle | Niveau |
|---|---|---|---|
| 8C0DB534 `TWindowBase_ctor` | parent `window_root`, puis `init(def)` | prouvé |
| 8C0DB570 `TWindowBase_ctor2` | parent donné (souvent `hud_window_root`), puis `init(def)` | prouvé |
| 8C0DC770 `TWindowBase_init` | copie la définition (§5), rectangle, priorité, drapeaux, profondeur, parties ; son 0x50003 si déjà ouverte | prouvé |
| 8C0DB670 `TWindowBase_update_open_close` | machine d'ouverture (7,5 trames) et de fermeture (4,5 trames d'écrasement) ; vitesse lue dans les options (8C209C58 `char_options_get_window_speed`) | prouvé |
| 8C0DB794 `TWindowBase_animate_rect` | rapproche le rectangle courant de la cible, 1/n par trame | prouvé |
| 8C0DCA74 `TWindowBase_open` | pose 1 et 2, son 0x50003, efface le bit `TObject` 0x10 | prouvé |
| 8C0DCB00 `TWindowBase_close` | efface 1, pose 2, son 0x50004 | prouvé |
| 8C0DCB58 `TWindowBase_close_and_destroy` | `close` puis bit 0x10 (destruction) ; ~660 sites d'appel dans `build/src/` | prouvé |
| 8C0DCBB8 `TWindowBase_snap_rect` | rectangle courant = cible | prouvé |
| 8C0DC974 `TWindowBase_set_priority` | change la priorité et recalcule la profondeur | prouvé |
| 8C0DCAE4 `TWindowBase_is_open_anim_done` | `open_frames >= 7.5` | prouvé |
| 8C226D14 `TWindowBase_move_to` | nouvelle cible (x, y) | prouvé (`tests/mwshc/units/TWindowMessageInfomation.cpp`) |
| 8C0E285C `TWindowBase_assign_depth` | profondeur -1,3, -0,3 par pas ; les fenêtres de priorité plus haute reculent | prouvé (`tests/mwshc/units/TWindowBase_8C0E285C.cpp`) |
| 8C0E2930 `TWindowBase_release_depth` | à la destruction, les fenêtres plus en avant avancent d'un pas | prouvé |
| 8C0DB938 `TWindowBase_draw_frame` | cadre texturé (texture de cadre 8C480900, hauteur arrondie à 4) | prouvé |
| 8C0DC508 `window_draw_cursor_quads` | surbrillance d'une ligne (curseur de menu, mode additif) | prouvé |
| 8C0DE898 `window_rect_info_get` | contexte de dessin (position, échelle, clip) d'une fenêtre | prouvé (`tests/mwshc/units/unit_8C0DE788.cpp`) |
| 8C0DE9C8 `window_clip_and_scale_rect` | découpe un quad par le rectangle intérieur, mise à l'échelle | prouvé (`tests/mwshc/units/window.cpp`) |

## 5. Définition de fenêtre et parties

### 5.1 `WindowDef` (0x20 octets, données statiques)

Lue par 8C0DC770 `TWindowBase_init` (prouvé). Chaque classe a sa définition en `.data`.

| Offset | Champ |
|---|---|
| +0x00, +0x04 | x, y (f32, écran 640 × 480) |
| +0x08, +0x0C | largeur, hauteur |
| +0x10 | priorité (f32) |
| +0x14 | définition des parties (pointeur, 0 = aucune) |
| +0x18 | décalage d'ouverture (copié en +0x28) |
| +0x1C | drapeaux initiaux (`window_flags`) |

Définitions nommées (`symbols/globals.csv`, analyse certaine sur l'usage) :

| Adresse | Nom | Fenêtre |
|---|---|---|
| 8C313164 `TWindowStatus_window_def` | état du joueur local |
| 8C313274 `TWindowSimpleStatus_window_def` | état d'un coéquipier |
| 8C316F28 `TWindowActionPalette_window_def` | palette d'actions |
| 8C342074 `TWindowShortCut_window_def` | aperçu d'un raccourci de chat |
| 8C342110 `TWindowTimer_window_def` | chronomètre |
| 8C341C14 `TWindowBreakIn_window_def` | fenêtre « break in » |
| 8C32A0B4 `TWindowChatSymbol_window_def` | chat par symboles |
| 8C325A18 `TWindowMainMenu_description_window_def` | ligne d'aide du menu principal |
| 8C31C080 `window_message_def_x` | x de la fenêtre de message (puis y, largeur, hauteur) |

### 5.2 Parties (`window_parts`)

Unité prouvée `tests/mwshc/units/window_parts.cpp`. La définition des parties est
{colonnes, lignes, entrées} ; chaque entrée commence par un type. 8C0E1CD0 `window_parts_create`
alloue chaque partie par 8C011ECC `syMalloc_wrap` puis la construit :

| Type | Classe | Taille | Constructeur | Avance dans la définition |
|---|---|---|---|---|
| 0 | `TWindowPartBlank` | 0x18 | 8C11AC00 | 20 |
| 1 | `TWindowPartTexture` | 0x28 | 8C0E1854 `TWindowPartTexture_ctor` | 36 |
| 2 | `TWindowPartGauge` | 0x68 | 8C0F7624 `TWindowPartGauge_ctor` | 44 |
| 3 | `TWindowPartText` | 0x2C | 8C0E2384 | 28 |
| 4 | `TWindowPartSmallText` | 0x24 | 8C0E1FE0 `TWindowPartSmallText_ctor` | 28 |
| 5 | `TWindowPartRollingNumber` | 0x30 | 8C0FCF6C | 28 |
| 6 | `TWindowPartSprite` | 0x38 | 8C104C78 `TWindowPartSprite_ctor` | 48 |
| 7 | `TWindowPartSprite` (2e forme) | 0x38 | 8C104D20 | 56 |
| 8 | `TWindowPartModel` | 0x20 | 8C17C0A0 `TWindowPartModel_ctor` | 28 |
| 9 | `TWindowPartShortcut` | 0x38 | 8C19E774 `TWindowPartShortcut_ctor` | 4 |
| 10 | `TWindowPartInfoLine` | 0x28 | 8C1DBDDC | 4 |
| 11 | ligne d'icônes (vtable 8C2823C4) | 0x14 | 8C1D5DEC | 12 |
| 12 | `TWindowPartNumber` | 0x24 | 8C1E6150 `TWindowPartNumber_ctor` | 12 |

Chaque partie a une vtable {dtor, update, draw}. 8C0E1F6C `window_parts_update` ne met à jour qu'après
l'ouverture (7,5 trames) ; 8C0E1FAC `window_parts_render` dessine les parties dont le bit 2 est nul ;
8C0E1F20 `window_parts_destroy` détruit en ordre inverse (prouvé).

Parties notables :

- Jauge 8C0F7624 `TWindowPartGauge_ctor` : valeur affichée +0x28, couleurs de hausse +0x60 et de baisse
  +0x64, délai de 36 trames avant de bouger, son 0x20025 à la fin si drapeau 0x20 (prouvé,
  `tests/mwshc/units/TWindowPartGauge.cpp`).
- Ligne de statistique 8C1E6150 `TWindowPartNumber_ctor` : étiquette +0x18, valeur +0x1C, valeur
  comparée +0x20, couleur de hausse ou de baisse pendant 30 images (prouvé,
  `tests/mwshc/units/TWindowPartNumber.cpp`).
- Texte : drapeaux +0, largeur +0x10, hauteur +0x14, caractères révélés +0x1C, chaîne +0x20, vitesse
  +0x28. 8C0E25DC `window_text_set_string` copie la chaîne si le drapeau 0x20 est demandé (bornée à
  0x400), sinon garde le pointeur ; 8C0E268C `window_text_measure` mesure (petite police 10 × 15,
  police normale 18 × 20) (prouvé, `tests/mwshc/units/window_text.cpp`).

## 6. Menus à curseur

### 6.1 `TWindowAddition` (base des menus et messages)

Vtable 8C275420, 0x80 octets, fille de `TWindowBase`. Deux constructeurs 8C1195AC `TWindowAddition_ctor`
et 8C1195E0 ; six flottants +0x68..+0x7C copiés de la définition (+0x20..+0x34) : décalage et échelle du
rectangle de dessin (prouvé, `tests/mwshc/units/TWindowAddition.cpp`).

### 6.2 `TWindowMenu` (menu de textes)

Vtable 8C27A088, 0x9C octets. Unité prouvée `tests/mwshc/units/TWindowMenu.cpp` (8C156AD4-8C157B48).

| Offset | Champ | Rôle |
|---|---|---|
| +0x30 | lignes | une ligne de texte par entrée (drapeaux +0x00, x +0x08, y +0x0C, largeur +0x10, hauteur +0x14, texte +0x20, couleur +0x24) |
| +0x80 | menu_flags (u16) | 1 sans bouclage, **2 validé**, **4 annulé**, 8 annulation interdite, 0x10 croix seule, 0x20 replié, 0x40 gelé, 0x80 sans curseur, 0x100 texte révélé, 0x200 sans clavier, 0x400 annulation muette |
| +0x82 | item_count | nombre d'entrées |
| +0x86 | item_capacity | capacité |
| +0x88 | cursor | entrée sous le curseur |
| +0x8A | marked_item | entrée marquée (clignote) ou -1 |
| +0x90 | entries | tableau {drapeaux, valeur} de 8 octets |
| +0x94 | scroll_range | barre de défilement |
| +0x98 | title_label | titre |

| Adresse | Nom | Rôle | Niveau |
|---|---|---|---|
| 8C157008 `TWindowMenu_create` | `(pos, n)` : paramètres puis `new TWindowMenu(n)` ; ~75 sites | prouvé |
| 8C157050 `TWindowMenu_create_yes_no` | menu Oui/Non (textes `language_text[11][0xC0]`, `[0xC1]`), valeurs 0 et 1 ; ~30 sites | prouvé |
| 8C156FBC `TWindowMenu_create_with_label` | `TWindowMenu_create` puis titre (`TextLabel`) et `window_flags` \|= 0x40 | prouvé |
| 8C157114 `TWindowMenu_add_item` | `(texte, drapeaux, valeur)`, couleur blanche | prouvé |
| 8C15712C `TWindowMenu_add_item_color` | idem avec couleur ARGB | prouvé |
| 8C15751C `TWindowMenu_layout_items` | mesure et centre chaque ligne (largeur cible - 18) ; les lignes sont à y = 20 × i (posé par `add_item_color`) | prouvé |
| 8C1573F0 `TWindowMenu_set_width_fit_items` | largeur selon les textes | prouvé |
| 8C156C1C `TWindowMenu_run_task` | lit la manette, déplace le curseur, valide, annule, anime | prouvé |
| 8C156EA0 `TWindowMenu_render` | cadre, parties, curseur, marqueur, titre, barre | prouvé |
| 8C1577D8 `TWindowMenu_cursor_prev` / 8C157844 `TWindowMenu_cursor_next` | son 0x50000 ; ne s'arrête que sur une ligne dont le drapeau 1 est posé ; boucle sauf `menu_flags` & 1 | prouvé |
| 8C1578B0 `TWindowMenu_confirm` | entrée refusée (drapeau 0x10) : son 0x50006 ; sinon son 0x50001 (sauf drapeau d'entrée 0x20) et `menu_flags` \|= 2 | prouvé |
| 8C157938 `TWindowMenu_cancel` | si annulation permise : son 0x50016 et `menu_flags` \|= 4 | prouvé |
| 8C1575D8 `TWindowMenu_get_selected_value` | valeur de l'entrée sous le curseur ; ~130 sites | prouvé |
| 8C1579C0 `TWindowMenu_disable_item` | couleur 0xFF686868 et drapeau d'entrée 0x10 (refusée : son 0x50006) | prouvé |

Entrées de la manette (prouvé, `tests/mwshc/units/TWindowMenu.cpp`) : 8C42D6A0 `pad_system`, manette 0
en +0x20, mot des touches pressées en +0x28 (= pad +0x08) ; clavier en +0x110. Bits : 0x10 haut,
0x20 bas, 4 valider, 2 annuler, 8 Start. Répétition par 8C01D844 `pad_check_repeat_dpad` et
8C01D858 `pad_check_repeat_dir` (délai 6, période 1). Le clavier est ignoré si `menu_flags` & 0x200.

Usage type par un appelant (analyse certaine, ex. 8C269E80 `TObjChallengeRetry_state_menu` dans
`build/src/game/units/TObjChallengeRetry.c`) :

```
m = TWindowMenu_create(pos, 3);  TWindowMenu_add_item(m, language_text[0xb][0x156], 5, 0); ...
chaque trame : si m->menu_flags & 2 → v = TWindowMenu_get_selected_value(m)
               si m->menu_flags & 4 (ou bouton 2) → annulation
fin : TWindowBase_close_and_destroy(m); m = 0;
```

### 6.3 Autres menus

| Classe | Vtable | Base | Rôle | Preuve |
|---|---|---|---|---|
| `TWindowMenuIconLine` | 8C281D98 | `TWindowAddition` | menu à lignes d'icônes (objets, cases à cocher, raccourcis, courrier) ; ctor 8C1CD2A4 `TWindowMenuIconLine_ctor` | `tests/mwshc/units/TWindowMenuIconLine.cpp` |
| `TWindowMenuInfomation` | 8C282858 | `TWindowAddition` | lignes d'information à valeur ; ctor 8C1DC288 `TWindowMenuInfomation_ctor` ; validation 0x50001, annulation 0x50016, lignes grises 0xFF686868 | `tests/mwshc/units/TWindowMenuInfomation.cpp` |
| `TWindowInputNumber` | 8C280A20 | `TWindowBase` | saisie d'un nombre chiffre par chiffre ; ctor 8C1BD5DC `TWindowInputNumber_ctor` ; drapeaux +0x68 (2 validé, 4 annulé), valeur +0x74 | `tests/mwshc/units/TWindowInputNumber.cpp` |
| `TWindowQuantity` | 8C281D3C | `TWindowBase` | choix d'une quantité ; ctor 8C1CA5F0 `TWindowQuantity_ctor` | `tests/mwshc/units/TWindowQuantity.cpp` |
| `TWindowCheckBox`, `TWindowSubItemList`, `TWindowSubEquipList` | 8C2822F4, 8C27EC74, 8C282368 | `TWindowMenuIconLine` | listes du menu principal | `symbols/class-hierarchy.csv` |

Toutes suivent le même contrat : drapeau 2 = validé, 4 = annulé, l'appelant lit puis détruit.

## 7. Contrôleur du HUD : `TWindowCtrl`

Vtable 8C272C50, 0xB8 octets, fille de `TObject`, instance unique 8C480920 `window_ctrl` (un nouveau
contrôleur marque l'ancien pour destruction). Unité prouvée `tests/mwshc/units/TWindowCtrl.cpp`
(8C0DCD10-8C0DDC68).

### 7.1 Structure

| Offset | Champ | Rôle |
|---|---|---|
| +0x20 | block_flags (u16) | blocages : 1 tout le HUD, 2 menu, 4 verrouillage, 0x10 dialogue, 0x20 palette, 0x40 statut, 0x80 coéquipiers, 0x200 menu principal maintenu |
| +0x22 | hud_show_counter | compteur d'apparition échelonnée |
| +0x24 | chat_delay | délai du chat |
| +0x26 | item_use_delay | délai d'usage d'objet |
| +0x28 | pulse_color | couleur pulsée (code texte `\tCG`) |
| +0x2C | speaker_id | orateur courant (0xFFFF = aucun) |
| +0x30 | window_break_in | `TWindowBreakIn` |
| +0x34 | window_status | `TWindowStatus` |
| +0x38..+0x40 | window_simple_status[3] | `TWindowSimpleStatus` (absentes au salon, zone 15) |
| +0x44 | window_action_palette | `TWindowActionPalette` |
| +0x48 | window_lock_on | `TWindowLockOn` |
| +0x4C | timer_window | `TWindowTimer` |
| +0x50 | area_window | `TWindowArea` (en bataille) |
| +0x54 | window_chat | `TWindowChat` |
| +0x58 | com_card_window | `TWindowGetComCard` |
| +0x5C..+0x68 | bubbles[4] | bulles de dialogue |
| +0x70 | window_message_infomation | fenêtre d'informations |
| +0x74 | main_menu_window | liste courte ouverte (`TWindowShortListCtrl`) |
| +0x78 | shortcut[0x40] | raccourci de chat en cours |

### 7.2 Fonctions

| Adresse | Nom | Rôle | Niveau |
|---|---|---|---|
| 8C0DCD10 `TWindowCtrl_ctor` | crée toutes les fenêtres du HUD (cachées, bit `TObject` 4) | prouvé |
| 8C0DD13C `TWindowCtrl_run_task` | `show_hud_staggered` puis `update_hud_windows` | prouvé |
| 8C0DD160 `TWindowCtrl_show_hud_staggered` | montre le statut à 18 trames, les coéquipiers à 24/30/36, la palette à 38 (hors salon) | prouvé |
| 8C0DD274 `TWindowCtrl_update_hud_windows` | appelle les 15 mises à jour dans l'ordre | prouvé |
| 8C0DD318 `TWindowCtrl_update_status_window` | ouvre ou ferme le statut selon le joueur local et les bits 1, 0x40 | prouvé |
| 8C0DD37C `TWindowCtrl_update_simple_status_windows` | coéquipiers ; empile en y = 103 + 43 × n ; cache les PNJ (type 6) et certains joueurs de type 3 | prouvé |
| 8C0DD4A0 `TWindowCtrl_update_action_palette_window` | palette ; fermée si menu principal ou bits 1, 0x20 | prouvé |
| 8C0DD524 `TWindowCtrl_update_lock_on_window` | crée ou met à jour la fenêtre de cible via 8C027138 `local_player_get_lock_on_target_id` et 8C0FC808 `TWindowLockOn_create` | prouvé |
| 8C0DD610 `TWindowCtrl_update_chat_input` | ferme le chat pendant un photon blast d'un autre joueur, menu, dialogue | prouvé |
| 8C0DD868 `TWindowCtrl_handle_main_menu_button` | bouton Start (bit 8) : ouvre ou ferme le menu principal, ferme la liste courte ou le chat | prouvé |
| 8C0DD9D4 `TWindowCtrl_cycle_lobby_display_option` | au salon : gâchette → option d'affichage (bits 13 à 15 des options, 0..4) | prouvé |
| 8C0DDC68 `TWindowCtrl_update_pulse_color` | couleur pulsée (cosinus sur 100 trames) | prouvé |
| 8C0DE6C0 `window_ctrl_chat_delay_elapsed` / 8C0DE718 `window_ctrl_start_item_use_delay` | délais | prouvé (`tests/mwshc/units/window_ctrl.cpp`) |

Blocages posés de l'extérieur (prouvé) :

| Adresse | Nom | Effet |
|---|---|---|
| 8C1ADF7C `hud_hide_for_event` | `block_flags` \|= 1, radar caché (bit `TObject` 0x10) ; cinématiques de Dark Falz |
| 8C26A174 `hud_show_after_event` | efface les bits 1 et 2, montre le radar |
| 8C017868 `lobby_hide_hud` | salon : `block_flags` \|= 1, radar caché |
| 8C026450 `local_player_set_window_lock` | bloque le joueur local pendant une fenêtre (masque +0x6D8, `player_flags` \|= 0x200) |
| 8C0264AC `local_player_clear_window_lock` | inverse (appelé par les destructeurs de `TWindowChat`, `TWindowMainMenu`, …) |

Les combats de boss écrivent aussi `window_ctrl->block_flags` directement (`build/src/game/units/TBoss1Dragon.c`,
`TBoss2DeRolLe.c`, `TBoss3VoloptCore.c`, `TMedicalCenterSequence.c` ; analyse certaine).

### 7.3 Fenêtres du HUD

| Classe | Vtable | Ctor | Rôle | Preuve |
|---|---|---|---|---|
| `TWindowStatus` | 8C272CE0 | 8C0E29AC `TWindowStatus_ctor` | PV, PT, niveau, chaîne de photons du joueur local ; parties 0 à 14 (chaîne 0, nom 1, PV : valeur 3, max 5, jauge 6 ; PT : 8, 10, 11 ; compteur 12 ; niveau 14) ; vert au-dessus de 20 %, sinon jaune (PV) ou orange (PT) | `tests/mwshc/units/TWindowStatus.cpp` |
| `TWindowSimpleStatus` | 8C272D00 | 8C0E35F8 `TWindowSimpleStatus_ctor` | coéquipier (local_slot + décalage +0x7C + 1) & 3 ; jauge de PV, niveau, tremblement 4 trames quand les PV baissent | `tests/mwshc/units/TWindowSimpleStatus.cpp` |
| `TWindowActionPalette` | 8C274BA8 | 8C1037EC `TWindowActionPalette_ctor` | palette (4 cases, page courante), éclat de 3 images au bouton | `tests/mwshc/units/TWindowActionPalette.cpp` |
| `TWindowLockOn` | 8C274590 | création 8C0FC808 `TWindowLockOn_create` | nom et état de la cible (joueur, objet, ennemi : 8C0FCBC0 `TWindowLockOn_build_enemy`) | `tests/mwshc/units/TOMine.cpp` |
| `TLockOnCursor` | 8C272C14 | 8C0D8FA4 `TLockOnCursor_ctor` | curseur 3D de verrouillage (4 entrées de 0xFC, candidats triés) ; créé par 8C020D1C `TLockOnCursor_create` | `tests/mwshc/units/TLockOnCursor.cpp` |
| `TWindowTimer` | 8C283B64 | 8C21E260 `TWindowTimer_create` | chronomètre (9'59"59 au plus) et compteur | `tests/mwshc/units/TWindowTimer.cpp` |
| `TWindowArea` | 8C288D7C | 8C25720C `TWindowArea_create` | nom de zone (« Area NN/NN », « Battle ») | `tests/mwshc/units/TWindowArea.cpp` |
| `TWindowShortCut` | 8C283B14 | 8C21D054 `TWindowShortCut_ctor` | aperçu d'un raccourci de chat | `tests/mwshc/units/TWindowShortCut.cpp` |
| `TWindowBreakIn` | 8C283818 | 8C217DA8 `TWindowBreakIn_ctor` | fenêtre créée par le contrôleur ; rôle exact inconnu (hypothèse : annonce d'arrivée d'un joueur) | `tests/mwshc/units/TWindowBreakIn.cpp` |
| `TRaderMapCore` | 8C274A9C | 8C1014F4 `TRaderMapCore_ctor` | radar (carte du coin et carte pleine), base `TObjBase`, pointeur global 8C4E64D8 (nommé rader_map_core dans la preuve) | `tests/mwshc/units/TRaderMapCore.cpp` |

`TWindowStatus` lit le joueur par 8C021EF8 `get_player_by_id(local_slot)` : statistiques +0x184, PV max
+0x198, PT max +0x19A, PT +0x332 (prouvé, `tests/mwshc/units/TWindowStatus.cpp` ; structure du joueur :
docs/arch/31-joueurs.md).

## 8. Menu principal (bouton Start)

`TWindowMainMenu` : vtable 8C27DB54, 0x9C octets, fille de `TObject` (pas de `TWindowBase`), instance
8C4EC8E0 `window_main_menu` créée par `TWindowCtrl_ctor` sous tl_07. Unité prouvée
`tests/mwshc/units/TWindowMainMenu.cpp` (8C18C064-8C18D344).

| Offset | Champ | Rôle |
|---|---|---|
| +0x20 | menu_flags | 1 ouvert, 2 vue caméra poussée, 4 sous-fenêtre active |
| +0x24..+0x4C | vue | vue caméra réduite pendant le menu |
| +0x52 | menu_row | profondeur (colonne) courante |
| +0x54 | cursor | ligne courante |
| +0x58 | commands[6] | `TWindowMainMenuCommand` (vtable 8C27DB70, 0x70 octets ; index +0x68, valeur +0x6A, étiquette +0x6C) |
| +0x70 | window_base | ligne d'aide |
| +0x74 | window_sub_status | sous-fenêtre ouverte |
| +0x78 | command_page | page de commandes courante |
| +0x7C | saved[4] | curseur mémorisé par colonne (8 octets) |

| Adresse | Nom | Rôle | Niveau |
|---|---|---|---|
| 8C18CBE8 `TWindowMainMenu_open` | ouvre si un joueur local existe : `TWindowSubStatus`, page racine, 8C026450 `local_player_set_window_lock`, vue caméra | prouvé |
| 8C18CCD0 `TWindowMainMenu_close` | ferme tout, rend la vue | prouvé |
| 8C18C3A0 `TWindowMainMenu_handle_confirm` | bouton 4 : sous-page ou sous-fenêtre selon la valeur de la commande (table ci-dessous) | prouvé |
| 8C18C890 `TWindowMainMenu_handle_back` | bouton 2 : colonne précédente ou fermeture ; son 0x50016 | prouvé |
| 8C18CE6C `TWindowMainMenu_create_commands` | crée les commandes d'une page jusqu'à l'identifiant 22 (fin) | prouvé |
| 8C18CED4 `TWindowMainMenu_try_create_command` | conditions : 6 et 18 grisés au salon ; 10 → 21 grisé hors quête (8C4ED300 `is_in_quest`) ; 2 absent si drapeau 0x10 du joueur, 19 en ville ; 8 → 20 grisé en ville ; texte `language_text[11][id + 0x51]` | prouvé |
| 8C18D014 `TWindowMainMenu_show_description` | aide `language_text[11][valeur + 0x67]` | prouvé |

Table des pages (lue dans `build/baserom.bin` ; analyse certaine) : 8C325BC0 (nommée main_menu_defs
dans la preuve, absente de `symbols/globals.csv`), entrées {identifiant s16, réservé s16, sous-page u32},
fin à l'identifiant 22.

| Page | Adresse | Identifiants |
|---|---|---|
| racine | 8C325BC0 | 1 (sous-page 8C325B60), 0, 2, 3 (sous-page 8C325B90), 4, 5 |
| sous-page de 1 | 8C325B60 | 6, 7, 18, 8, 10 |
| sous-page de 3 | 8C325B90 | 11, 12, 9, 13, 14 |

Sous-fenêtres créées par `handle_confirm` (prouvé) :

| Valeur | Classe | Ctor |
|---|---|---|
| 0 | `TWindowSubCustom` | 8C190830 `TWindowSubCustom_ctor` |
| 2, 19 | `TWindowSubTechnique` | 8C1A8CB8 `TWindowSubTechnique_ctor` |
| 4 | `TWindowSubOption` | 8C1A982C `TWindowSubOption_ctor` |
| 5, 17 | `TWindowSubGameEnd` | 8C198C54 `TWindowSubGameEnd_ctor` |
| 6 | `TWindowSubEquip` | 8C1D4D10 `TWindowSubEquip_ctor` |
| 7 | `TWindowSubItem` | 8C1A331C `TWindowSubItem_ctor` |
| 8, 20 | `TWindowSubAreaMap` | 8C1D5CEC `TWindowSubAreaMap_ctor` |
| 9 | `TWindowSubComCard` | 8C1D2A3C `TWindowSubComCard_ctor` |
| 10, 21 | `TWindowSubQuestBoard` | 8C21E8A0 `TWindowSubQuestBoard_ctor` |
| 11 | `TWindowSubShortCut` | 8C21A510 `TWindowSubShortCut_ctor` |
| 12 | `TWindowSubSymbolChat` | 8C1D0948 `TWindowSubSymbolChat_ctor` |
| 13 | `TWindowSubShortMail` | 8C216E00 `TWindowSubShortMail_ctor` |
| 14 | `TWindowSubLog` | 8C1DA454 `TWindowSubLog_ctor` |
| 18 | `TWindowSubMag` | 8C190C6C `TWindowSubMag_ctor` |

Ces `TWindowSub*` sont des `TObject` (parent 8C26CAA4 dans `symbols/class-hierarchy.csv`) qui possèdent
leurs fenêtres ; le contenu (objets, équipement, techniques, mag) relève de [33-objets.md](33-objets.md) et
[34-combat.md](34-combat.md).

## 9. Texte

### 9.1 Textes de la langue

8C477C80 `language_text` (`char ***`) : tableau de groupes de chaînes, chargé par 8C04C7A4
`load_language_text` (TextJapanese, English, German, French, Spanish ; prouvé,
`tests/mwshc/units/str_TextJapanese.cpp`). La langue est 8C477C88 `language`. Accès :
`language_text[groupe][indice]`. Groupes vus dans le code (analyse certaine sur les sites) :

| Groupe | Usage observé |
|---|---|
| 3 | noms d'objets de récompense (8C291B88 `award_item_text_ids`) |
| 11 (0xB) | interface : menu principal (id + 0x51, aide id + 0x67), Oui/Non (0xC0, 0xC1), invites de téléporteurs, montée de niveau (165, 232 à 236) |
| 12 | clavier (gardé à part au chargement) |
| 0x24 | salon et réseau (connexion perdue, inactivité) |

Changer un texte : modifier le fichier de texte de la langue (données du disque), pas le binaire.
Changer l'indice lu : modifier la constante dans la fonction appelante.

### 9.2 Police et dessin

| Adresse | Nom | Rôle | Niveau |
|---|---|---|---|
| 8C04B1F0 `font_init` | charge `S18all04.fon`, texture 512 × 512 et palette | prouvé (`tests/mwshc/units/TNECFontEORFunction.cpp`) |
| 8C04B5AC `draw_text` | `(s, couleur, drapeau, x, y, z)` : quads de glyphes ; saut de ligne 20, espace 9 | prouvé |
| 8C04B58C `draw_text_at` | `(s, couleur, x, y)`, z = 0,5 ; ~45 sites | prouvé |
| 8C04B578 `draw_text_at_white` | blanc | prouvé |
| 8C04BD8C `text_parse_escape_codes` | codes de tête (voir 9.3) | prouvé |
| 8C04BAF0 `sjis_to_glyph_index` | caractère Shift-JIS ou ASCII → glyphe | prouvé |
| 8C04BC0C `font_char_width` | 9 sous 0x21, 18 au-delà de 0xDF, sinon 8C2FD648 `font_char_width_table` | prouvé |
| 8C04BC38 `text_get_max_line_width` | largeur maximale des lignes | prouvé |
| 8C0876B0 `small_font_draw_string` | petite police (glyphes 8C47A820 `small_font_table`, hauteur 15) | prouvé (`tests/mwshc/units/small_font.cpp`) |
| 8C0875C4 `small_font_text_width` | largeur en petite police (espace 5) | prouvé |
| 8C087800 `status_window_draw_number` | chiffres de la fenêtre d'état | prouvé |
| 8C0EE398 `TFontSmallTask_ctor` | texte flottant projeté dans la scène (usage exact non relu : hypothèse, nombres de dégâts ou de gains) : vtable 8C273584, monte de 1,4 par image, fondu final | prouvé (`tests/mwshc/units/TFontSmallTask.cpp`) |
| 8C1ABA70 `TFontSmallHelp_ctor` | étiquette au-dessus d'un joueur (31 caractères) | prouvé |

### 9.3 Codes dans les chaînes

Lus par 8C04BD8C `text_parse_escape_codes` en tête de chaîne (prouvé) :

| Code | Effet |
|---|---|
| `\tJ` | texte japonais (Shift-JIS à deux octets) |
| `\tE` | texte à un octet |
| `\tC` + caractère c | couleur ARGB lue en 8C290020 `text_escape_value_table` + 4 × (c − '0') (le code calcule 8C290020 − 0xC0 + 4 × c) : neuf couleurs '0'..'8' (noir, bleu, vert, cyan, rouge, magenta, jaune, blanc, rose) ; '9' vaut 0, au-delà d'autres données (analyse certaine, base 0xFFFFFF40 + 8C290020 en 8C04BD90) |
| `\tCG` | couleur pulsée de `window_ctrl` (+0x28), ou 0xFFFFEA00 sans contrôleur |

Par défaut, `draw_text` passe en Shift-JIS si `language` vaut 0 (japonais).

Balises `<...>` des textes de boutique : 8C221198 `shop_text_expand_tags` et 8C221250 `shop_text_expand_tag`,
table locale de quatre balises (quest name, block space, quest title, title string) ; un `>` isolé fait
boucler à l'infini (prouvé, `tests/mwshc/units/text_tags.cpp`).

### 9.4 Libellés (`text_label`)

8C19A3B0 `text_label_setup` (position, largeur maximale, texte, état, vitesse de révélation ; immédiat si
la vitesse des options est nulle), 8C19A47C `text_label_advance_reveal`, 8C19A5AC `text_label_set_state`
(0 normal, 1 sous le curseur, 2 choisi ; lecture des appelants, probable), 8C19A5BC `text_label_update_color` (état 0 : blanc, ou gris 0xFF686868 si désactivé ; états 1 et 2 : noir)
(prouvé, `tests/mwshc/units/text_label_8C19A37C.cpp`, `tests/mwshc/units/text.cpp`).

### 9.5 Fenêtres de message

| Classe | Vtable | Taille | Rôle | Preuve |
|---|---|---|---|---|
| `TWindowMessage` | 8C275440 | 0xA0 | lignes défilantes ; 180 trames de maintien | `tests/mwshc/units/TWindowMessage.cpp` |
| `TWindowMessagePage` | 8C2843E4 | 0xA8 | message paginé (bouton 4 : page suivante), découpe dans 8C4EC940 `text_buffer` | `tests/mwshc/units/TWindowMessagePage.cpp` |
| `TWindowMessageQuest` | 8C2837F8 | 0xA0 | message de quête (docs/arch/36-quetes.md) | `tests/mwshc/units/TWindowMessageQuest.cpp` |
| `TWindowMessageLog` | 8C284030 | — | journal des messages | `tests/mwshc/units/TWindowMessageInfomation.cpp` |
| `TWindowMessageInfomation` | 8C28406C | — | fenêtre d'informations du HUD | idem |
| `TWindowFukidasi` | 8C272C6C | 0xA8 | bulle au-dessus d'un personnage | `tests/mwshc/units/TWindowFukidasi.cpp` |

| Adresse | Nom | Rôle | Niveau |
|---|---|---|---|
| 8C119A9C `TWindowMessage_create` | `(pos, taille, n lignes)` ; ~25 sites | prouvé |
| 8C119B2C `TWindowMessage_set_text` | texte (couleur par défaut) ; ~125 sites | prouvé |
| 8C119B38 `TWindowMessage_set_text_colored` | `(this, texte, drapeaux, couleur)` | prouvé |
| 8C11A0C0 `TWindowMessage_is_text_shown` | texte entièrement affiché | prouvé |
| 8C22F0F8 `TWindowMessagePage_create` | message paginé | prouvé |
| 8C0DDF34 `show_message_window` | `(id, texte, drapeaux)` : bulle au-dessus de l'orateur `id` ; drapeau 0x40 → journal aussi ; ~14 sites dont `qop_50_message` | prouvé (`tests/mwshc/units/show_message_window.cpp`) |
| 8C0DE338 `speech_bubble_show_text` | `(window_ctrl, propriétaire, drapeaux, texte)` : prend une bulle libre (ou la plus lointaine) parmi les 4 | prouvé (`tests/mwshc/units/unit_8C0DDF9C.cpp`) |
| 8C0DE29C `on_recv_chat_message` | traitant du chat reçu : cherche le joueur par numéro de carte (+0xC78), journal, bulle | prouvé |
| 8C225CD4 `message_log_add_message` | ajoute au journal | prouvé |
| 8C0DDECC `window_ctrl_set_message_text` | texte de la fenêtre d'informations (+0x70) | prouvé (`tests/mwshc/units/gap_8C0DDD50.cpp`) |
| 8C220FC8 `shop_message_window_open` / 8C221014 `shop_message_show` | message de boutique (fenêtre unique 8C516728 `shop_message_window`, texte 8C516520 `shop_message_text`) | prouvé |

Bulle `TWindowFukidasi` (prouvé) : état +0x80 (0..2 ouverture, 3..4 affichage, 7..8 fermeture,
9 destruction), contenu +0x82 (0 texte, 1 symbol chat), durée +0x84 = longueur × 3,3 + 55,5 (90 pour un
symbole), propriétaire +0x86, nom +0x88 (24 caractères). Placement dans les bornes 8C4F36A8..8C4F36B4.

## 10. Saisie : chat, clavier, word select, symbol chat (aperçu)

| Classe | Vtable | Ctor | Rôle | Preuve |
|---|---|---|---|---|
| `TWindowChat` | 8C282878 | 8C1DD000 `TWindowChat_ctor` | fenêtre de saisie du chat (TObject) : drapeaux +0x22 (2 fermé, 0x10 raccourci, 0x20 saisie), claviers +0x24/+0x28/+0x2C, symboles +0x30, mots +0x34 | `tests/mwshc/units/TWindowChat.cpp` |
| `TWindowKeyBoardBase` | 8C282998 | 8C1E1490 `TWindowKeyBoardBase_ctor` | zone de saisie, conversion kana-kanji (0xC0 octets) | `tests/mwshc/units/TWindowKeyBoardBase.cpp` |
| `TWindowKeyBoardSoft` / `TWindowKeyBoardHard` | 8C282958 / 8C282978 | 8C1DE6A0 `TWindowKeyBoardSoft_ctor` / 8C1E02A8 `TWindowKeyBoardHard_ctor` | clavier à l'écran / clavier USB | `tests/mwshc/units/TWindowKeyBoardSoft.cpp` |
| `TWindowDD` | 8C283740 | 8C210FF0 `TWindowDD_ctor` | word select (0x108 octets, 8 mots) | `tests/mwshc/units/TWindowDD.cpp` |
| `TWindowChatSymbol` | 8C27FADC | 8C1A6810 `TWindowChatSymbol_ctor` | aperçu d'un symbol chat | `tests/mwshc/units/TWindowChatSymbol.cpp` |
| `TWindowChatSymbolCtrl` | 8C280CA4 | 8C1C03F8 `TWindowChatSymbolCtrl_ctor` | choix d'un symbol chat | `tests/mwshc/units/TWindowChatSymbolCtrl.cpp` |

8C04C324 `text_input_insert_char` et 8C04BF50 `text_buffer_ctor` gèrent le tampon u16 de saisie (prouvé,
`tests/mwshc/units/text_8C04BF50.cpp`). 8C1DDB94 `TWindowChat_is_input_active` est lu par le HUD pour
fermer le verrouillage pendant la saisie. L'envoi réseau du chat : [20-reseau.md](20-reseau.md).

## 11. Frontend : écrans `TAd*` (aperçu)

8C1CC1F0 `frontend_mode_run` est la boucle des modes de jeu 2, 8 et 10 à 13 (lot 1). Une demande
d'écran (8C4F3940 `frontend_screen_request` : 1 détruit l'écran courant 8C4F3944 `frontend_screen`,
2 crée le suivant) appelle 8C1CC4D4 `frontend_screen_create_requested`, qui fait `new` de la classe
choisie par 8C334B78 `frontend_next_screen` (prouvé, `tests/mwshc/units/unit_8C1CC0B0.cpp`). Les
`frontend_screen_goto_*` (8C1CCA04 `frontend_screen_goto_vt8C26D0DC` et suivantes, 0x18 octets chacune)
écrivent l'indice puis la demande (prouvé, `tests/mwshc/units/frontend_screen_goto.cpp`).

| Indice | Classe | Ctor |
|---|---|---|
| 0 | `TAdTitleMenu` | 8C03F510 `TAdTitleMenu_ctor` |
| 1 | `TAdVmuSpace` | 8C0E91A0 `TAdVmuSpace_ctor` |
| 2 | `TAdOverwriteNotice` | 8C1F1AA4 `TAdOverwriteNotice_ctor` |
| 3 | `TAdStartMenu` | 8C1CA7A4 `TAdStartMenu_ctor` |
| 4 | `TAdNetModeSelect` | 8C0EBABC `TAdNetModeSelect_ctor` |
| 5 | `TAdDifficultySelect` | 8C0EC750 `TAdDifficultySelect_ctor` |
| 6 | `TAdIspNotFound` | 8C1DDC98 `TAdIspNotFound_ctor` |
| 7 | `TAdOnlineFeeNotice` | 8C1E5DCC `TAdOnlineFeeNotice_ctor` |
| 8 | `TAdIspPassword` | 8C1E3E8C `TAdIspPassword_ctor` |
| 9 | `TAdLoginPassword` | 8C2186D4 `TAdLoginPassword_ctor` |
| 10 | `TAdSerialEntry` | 8C1E6C64 `TAdSerialEntry_ctor` |
| 11 | `TAdHardwareRegister` | 8C23CD20 `TAdHardwareRegister_ctor` |
| 12 | `TAdServerNotice` | 8C23D260 `TAdServerNotice_ctor` |
| 13 | `TAdServerRules` | 8C260F10 `TAdServerRules_ctor` |
| 14 | `TAdIspSelect` | 8C23DB30 `TAdIspSelect_ctor` |
| 15 | `TAdPSOPlay` | 8C265FE8 `TAdPSOPlay_ctor` |
| 16 | `TAdSerialRegister` | 8C2668F0 `TAdSerialRegister_ctor` |
| 17 | `TAdPSOConv` | 8C269778 `TAdPSOConv_ctor` |
| 18 | `TAdGuildCardSave` | 8C23B1A8 `TAdGuildCardSave_ctor` |
| 19 | `TAdGuildCardLoad` | 8C26A4C8 `TAdGuildCardLoad_ctor` |
| 20 | `TAdHunLicence` | 8C26A918 `TAdHunLicence_ctor` |
| 21 | `TAdFlashRegClear` | 8C26AE98 `TAdFlashRegClear_ctor` |
| 22 | `TAdPasswordEntry` | 8C26B7E4 `TAdPasswordEntry_ctor` |
| 23 | `TAdOptions` | 8C0EA3EC `TAdOptions_ctor` |

Ces écrans utilisent les mêmes `TWindowMenu` et `TWindowMessage` (ex. `TAdIspPassword`, `TAdServerRules`
appellent `TWindowMenu_create` ; analyse certaine par grep dans `build/src/game/units/`).

## 12. Tables de référence

### 12.1 Globales clés

| Adresse | Nom | Type | Rôle | Source |
|---|---|---|---|---|
| 8C4F36A0 `window_root` | `TObject *` | racine des fenêtres ordinaires | `symbols/globals.csv` |
| 8C4F36A4 `hud_window_root` | `TObject *` | racine du HUD et des bulles | idem |
| 8C4F36BC `window_ctrl_killer` | `void *` | gardien des racines | idem |
| 8C480920 `window_ctrl` | `TWindowCtrl *` | contrôleur du HUD (confiance certaine) | idem |
| 8C4EC8E0 `window_main_menu` | `TWindowMainMenu *` | menu principal (certaine) | idem |
| 8C480924 `com_card_window_flags` | u16 | bit 2 : ouvrir la fenêtre de carte | idem |
| 8C477C80 `language_text` | `char ***` | textes de la langue | idem |
| 8C477C88 `language` | u32 | langue (0 japonais) | idem |
| 8C290020 `text_escape_value_table` | u32[9] | couleurs des codes `\tC` ('0'..'8') ; corrigée en phase 139 (avant : 8C28FF60 u32[36], base calculée par Ghidra) | analyse certaine |
| 8C2FD648 `font_char_width_table` | u32[191] | largeurs des glyphes | idem |
| 8C47A820 `small_font_table` | `void *` | glyphes de la petite police | idem |
| 8C4EC940 `text_buffer` | u8[256] | tampon de composition de texte | idem |
| 8C42D6A0 `pad_system` | `PadSystem` | manettes (+0x20) et clavier (+0x110) | idem |
| 8C428D48 `local_slot` | u32 | joueur local (certaine) | idem |
| 8C334B78 `frontend_next_screen` | u32 | écran suivant du frontend | idem |
| 8C4F3940 `frontend_screen_request` | u32 | demande d'écran | idem |
| 8C4F3944 `frontend_screen` | `void *` | écran courant | idem |
| 8C4F3A8C `quest_bgm_ctrl` | `TQuestBgmCtrl *` | musique de quête (dans l'unité des infos) | idem |

### 12.2 Vtables et tailles

| Classe | Vtable | Parent | Taille | Ctor | Dtor |
|---|---|---|---|---|---|
| `TWindowBase` | 8C272C30 | `TObject` | 0x68 | 8C0DB534 | 8C0DB5A8 |
| `TWindowAddition` | 8C275420 | `TWindowBase` | 0x80 | 8C1195AC | 8C119614 |
| `TWindowMenu` | 8C27A088 | `TWindowAddition` | 0x9C | 8C156AD4 | 8C156BA0 |
| `TWindowMessage` | 8C275440 | `TWindowAddition` | 0xA0 | 8C119838 | 8C119904 |
| `TWindowCtrl` | 8C272C50 | `TObject` | 0xB8 | 8C0DCD10 | 8C0DCF74 |
| `TWindowCtrlMain` | 8C280B60 | `TObject` | 0x20 | 8C1BF204 | 8C1BF270 |
| `TWindowMainMenu` | 8C27DB54 | `TObject` | 0x9C | 8C18C064 | 8C18C178 |
| `TWindowStatus` | 8C272CE0 | `TWindowBase` | 0x7C | 8C0E29AC | 8C0E2A9C |
| `TWindowSimpleStatus` | 8C272D00 | `TWindowBase` | 0x84 | 8C0E35F8 | 8C0E3670 |
| `TWindowActionPalette` | 8C274BA8 | `TWindowBase` | 0x7C | 8C1037EC | 8C1038A0 |
| `TWindowFukidasi` | 8C272C6C | `TWindowAddition` | 0xA8 | 8C0DEB98 | 8C0DED24 |
| `TWindowChat` | 8C282878 | `TObject` | 0x3C | 8C1DD000 | 8C1DD0D4 |

Source : `symbols/class-hierarchy.csv` (colonnes ctor, dtor) et les en-têtes des preuves (tailles).

## 13. Points d'accroche

1. **Ajouter une commande au menu principal.** Les pages sont des données : 8C325BC0, 8C325B60, 8C325B90
   (8 octets par entrée, fin à 22). Une nouvelle valeur demande aussi un cas dans le `switch` de
   8C18C3A0 `TWindowMainMenu_handle_confirm` (sinon la commande ne crée rien) et des textes
   `language_text[11][id + 0x51]` et `[id + 0x67]` existants. Les conditions de grisage sont dans
   8C18CED4 `TWindowMainMenu_try_create_command`. Une page n'a que 6 lignes (`commands[6]`).
2. **Ouvrir une fenêtre à soi.** Copier le motif de `TWindowCtrl_ctor` : 8C122AC8 `THeap_heap_alloc`
   (obj_heap 8C4EA2E0 `obj_heap`, taille), puis 8C0DB534 `TWindowBase_ctor` ou 8C0DB570 `TWindowBase_ctor2`
   avec une `WindowDef` de 0x20 octets en mémoire libre (lot 4). Fermer par 8C0DCB58
   `TWindowBase_close_and_destroy`.
3. **Menu Oui/Non ou à choix.** 8C157050 `TWindowMenu_create_yes_no` ou 8C157008 `TWindowMenu_create` +
   8C157114 `TWindowMenu_add_item`, puis sonder `menu_flags` (+0x80) & 2 / & 4 et lire 8C1575D8
   `TWindowMenu_get_selected_value`.
4. **Afficher un message.** 8C0DDF34 `show_message_window` (bulle au-dessus d'un orateur) ou
   8C119A9C `TWindowMessage_create` + 8C119B2C `TWindowMessage_set_text`. Pour du texte brut sans
   fenêtre : 8C04B58C `draw_text_at` dans un `render` (contexte de quads, lot 1).
5. **Déplacer ou redimensionner une fenêtre du HUD.** Modifier sa `WindowDef` (§5.1, ex. 8C313164
   `TWindowStatus_window_def`). Les coéquipiers sont replacés chaque trame (y = 103 + 43 n) par 8C0DD37C
   `TWindowCtrl_update_simple_status_windows` : changer les constantes là.
6. **Cacher ou montrer le HUD.** Poser ou effacer les bits de `window_ctrl` +0x20 comme 8C1ADF7C
   `hud_hide_for_event` / 8C26A174 `hud_show_after_event`. Bit 1 = tout ; bits 0x40, 0x80, 0x20 =
   un seul élément.
7. **Couleurs du texte.** Changer un mot de 8C290020..8C290043 (ARGB, couleurs '0'..'8' ;
   8C290020 `text_escape_value_table`) change toutes les chaînes qui
   utilisent ce code `\tC`. Les couleurs des jauges sont des constantes dans
   8C0E31FC `TWindowStatus_update_value_colors`.
8. **Méthode virtuelle d'une fenêtre.** Remplacer l'entrée de vtable (slot n à vtable + 8 + 4 n) : par ex.
   slot 2 (`render`) de 8C272CE0 pour redessiner l'état du joueur. Attention : les filles qui héritent
   du slot partagent la fonction, mais pas l'entrée de leur propre vtable.
9. **Écran du frontend.** Insérer un écran : changer l'indice écrit par une `frontend_screen_goto_*`
   ou un cas de 8C1CC4D4 `frontend_screen_create_requested`.

## 14. Pièges

- **En-tête de vtable.** Le slot n est à vtable + 8 + 4 n ; Ghidra écrit `vtable[n + 2]`
  (`TWindowBase_render` appelle `vtable[7]` pour le slot 5).
- **Ouverture asynchrone.** `TWindowBase_open` ne fait que poser des drapeaux : la fenêtre n'est
  utilisable qu'après 7,5 trames (`is_open_anim_done`). Les parties ne se mettent pas à jour avant.
  Si l'option de vitesse des fenêtres est nulle, `open_frames` vaut 0x1000000 d'emblée.
- **Destruction différée.** `close_and_destroy` ne libère rien tout de suite : la tâche est marquée
  après l'animation. Toujours remettre à 0 son pointeur à la fenêtre (comme `TWindowCtrl`) et tester
  `all_parents_unqueued_for_destruction` avant de réutiliser un pointeur gardé.
- **Validation lue une seule fois.** Le drapeau 2 de `TWindowMenu` reste posé : l'appelant doit fermer
  ou effacer le drapeau, sinon il relit la même validation à la trame suivante.
- **Noms trompeurs.** `TWindowMainMenu`, `TWindowChat`, `TWindowCtrl`, `TWindowSub*` (sauf quelques-uns)
  et `TWindowSetLevelUp` sont des `TObject`, pas des `TWindowBase` : pas de `window_flags` en +0x34.
  Vérifier le parent dans `symbols/class-hierarchy.csv`.
- **Fichiers d'unité.** Le code d'une classe n'est pas toujours dans le fichier du même nom :
  8C0FC710 `TWindowLockOn_run_task` est dans `build/src/game/units/TOMine.c` (preuve
  `tests/mwshc/units/TOMine.cpp`) ; 8C225CD4 `message_log_add_message` est prouvé dans
  `tests/mwshc/units/TWindowMessageInfomation.cpp`. Chercher par adresse dans `build/src/index.csv`.
- **Deux racines.** Une fenêtre du HUD est enfant de `hud_window_root` : elle ne tourne que par
  `TWindowCtrlMain`, pas par l'arbre de la scène. Le recouvrement (bit 0x400) ne compare que les enfants de
  `hud_window_root`.
- **Profondeur partagée.** La profondeur (+0x5C) est relative : ouvrir ou fermer une fenêtre décale les
  autres (`assign_depth`, `release_depth`). Écrire +0x5C à la main est écrasé au prochain changement.
- **Flottants.** Les arguments flottants vont dans les registres fr4 et suivants, à part des entiers
  (probable pour `draw_text` : x, y, z en fr4, fr5, fr6 ; ABI : docs/arch/40-patch-sh4.md). `TWindowCtrl_update_pulse_color` appelle `njCos` :
  FPSCR simple précision attendu (lot 1, lot 4).
- **Sons codés en dur.** 0x50001 valider, 0x50016 annuler, 0x50006 refus, 0x50003 ouverture,
  0x50004 fermeture : dispersés dans chaque classe de menu, pas dans une table.
- **Shift-JIS.** En japonais, un octet 0x80..0x9F ou 0xE0..0xFF commence un caractère à deux octets ;
  insérer un octet seul dans une chaîne japonaise décale la suite.
- **Balise `>` isolée.** Dans un texte de boutique, `>` sans `<` bloque 8C221198 `shop_text_expand_tags`
  (boucle infinie).
- **Appels multiples.** `TWindowBase_close_and_destroy` (~660 sites), `TWindowMessage_set_text`
  (~125), `TWindowMenu_get_selected_value` (~130) : patcher leur corps touche tout le jeu.

## 15. Modifier X → regarder Y

- Modifier le menu Start → 8C325BC0 (pages), 8C18C3A0 `TWindowMainMenu_handle_confirm`, 8C18CED4
  `TWindowMainMenu_try_create_command`.
- Modifier un menu à choix (Oui/Non, liste) → 8C157008 `TWindowMenu_create`, 8C1578B0
  `TWindowMenu_confirm`, `menu_flags` +0x80.
- Modifier le HUD (PV, PT, coéquipiers) → 8C0DD274 `TWindowCtrl_update_hud_windows`, 8C0E31FC
  `TWindowStatus_update_value_colors`, `WindowDef` 8C313164.
- Modifier la couleur ou la police du texte → 8C04BD8C `text_parse_escape_codes`, 8C290020
  `text_escape_value_table` (couleurs '0'..'8'), 8C04B5AC `draw_text`.
- Modifier un message ou une bulle → 8C0DDF34 `show_message_window`, 8C119B2C `TWindowMessage_set_text`.

## 16. Inconnues

- Rôle exact de `TWindowBreakIn` (hypothèse : annonce d'un joueur qui rejoint) ; sa tâche appelle une
  fonction non nommée.
- Sens de l'identifiant 3 de la racine du menu (sous-page de communication : raccourcis, symbol chat,
  carte, courrier, journal — déduit des valeurs, probable) et des identifiants 15 et 16 (jamais vus
  dans les pages).
- Contenu des groupes de `language_text` au-delà de ceux cités : demande de lire le fichier de texte
  du disque (hors binaire).
- Signification de `TWindowBase` +0x60 (ordre de recouvrement ; écrivain non identifié).
- Détails du radar (`TRaderMapCore`, pièces de « r.rel ») : seule la structure de tête est lue ici.
- Écrans `TAd*` : seul l'enchaînement est décrit ; chaque écran a sa machine d'états (non lue).

## 17. Auto-contrôle

Tirage de 20 couples (adresse, nom) distincts du document, graine 2026 (`random.sample`), relus contre
les preuves et `build/src/` :

- 20/20 noms conformes à `symbols/` (arch_check : 0 erreur).
- 19/20 affirmations exactes telles quelles. 1 précisée : 8C1577D8 `TWindowMenu_cursor_prev` saute les
  lignes inactives (bit 1 de la ligne), pas « les entrées désactivées » ; elle joue aussi le son 0x50000.
- Vérifiés notamment : 8C0DB570 `TWindowBase_ctor2` (3 sites sur 5 passent `hud_window_root`),
  8C18C3A0 `TWindowMainMenu_handle_confirm` (switch des sous-fenêtres), 8C0DD868
  `TWindowCtrl_handle_main_menu_button` (bit 8), les ctors `TAd*` contre le switch de 8C1CC4D4
  `frontend_screen_create_requested`, 8C0875C4 `small_font_text_width` (espace 5).

Avant le tirage, relecture de cinq lignes douteuses corrigées : `create_with_label`, `layout_items`,
`disable_item`, états de `text_label`, parties de `TWindowStatus`.
