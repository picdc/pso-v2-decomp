# Phase 73, lot 1 : TRaderMapCore et TObjCMAssignMenu (reprises), TObjEneNanoDrago (neuve)

## Point d'étape (fin du lot)

- **TRaderMapCore** : **36/36, unité complète** (`// @unit`, 33 `@confirms`). +2 fonctions :
  `rader_map_draw_cnk_model` (8C101214) et le constructeur (8C1014F4).
- **TObjCMAssignMenu** : **40/42** (+1 : `TObjCMAutoMkData::run_task`, 8C099AE4). Restent
  `TObjCMHairMenu::render` (8C099360, 1 426 octets, non tentée) et `TObjCMProportion::render`
  (8C09A294, quasi-correspondance passée de 66 à 23 octets).
- **TObjEneNanoDrago** (neuve) : `tests/mwshc/units/TObjEneNanoDrago.cpp` créé (`@unit-partial`),
  **+30 fonctions**, **37/38** (7 déjà prouvées ailleurs). Reste le constructeur (8C0BFBC8, premier
  jet sans `@addr`).
- Total : **+33 fonctions**, une unité complétée. Patterns : **P8.660 à P8.663** (docs/45), P8.28 et
  P8.135 complétés (preuves de phase 73).
- Suite complète et contrôle preuves ↔ symboles : voir « Vérifications ».

## TRaderMapCore (8C101208-8C103698)

- **8C101214** `rader_map_draw_cnk_model` : `n = m->vlist[1] >> 16;` (`long`, décalage
  arithmétique) écrit **avant** `v = nj_texture_buffer;` (P8.660). La forme de phase 72
  `(short)((unsigned long)m->vlist[1] >> 16)` passait par un temporaire.
- **8C1014F4** constructeur : les trois modèles du `TBinModel` lus par un inline
  `bin_model_object(m, k)` (P8.28). Le `#pragma opt_propagation off` trouvé par `permute.py`
  (phase 72 et ici, 4 octets) indiquait une copie non propagée : c'est l'argument de l'inline.
- Fichier passé en `// @unit TRaderMapCore` avec un `@confirms` par `@addr` (33 ; les trois autres
  fonctions sont prouvées dans dtors.cpp, families_p8.cpp, families_p14.cpp).

## TObjCMAssignMenu (8C098750-8C09AA90)

- **8C099AE4** `TObjCMAutoMkData::run_task` : les cinq fondus du `case 3` écrits
  `x += (cible - x) * t;` (P8.135). La forme `x = (cible - x) * t + x` laissait 117 octets.
- **8C09A294** `TObjCMProportion::render` (quasi-correspondance, sans `@addr`) : 23 octets.
  Gains : second jeu de barres écrit sans `lo`/`hi` (66 → 37 octets) ; l'icône par un inline
  `draw_icon_a(id, a, pos)` (sans changement de taille) ; copie `float yy = y;` pour les points 5 et 7
  (trouvée par `permute.py`, 37 → 23 octets).
- **8C099360** `TObjCMHairMenu::render` : non tentée (1 426 octets : couleur ARGB écrite octet par
  octet sur la pile puis recopiée sur quatre sommets, trois boucles, trame de 124 octets).

### Impasses (8C09A294)

- Restent deux écarts d'ordonnancement : `mov r6,r0` placé avant les deux `fmov` de la première
  barre et `mov #4,r5` après le `mova` de 330.0 ; pour l'icône, `panel_fade` lu **avant** la copie de
  `cm_menu_icon_pos`.
- Formes essayées : inline `cm_proportion_set_bar(m, o, v, c0, c1)` pour les deux barres (66) ;
  pointeur local `float *p` (66) ; `[3] = 150; [1] = 150;` séparés (66) ; premier bloc sans locales
  (37) ; `lo`/`hi` initialisés à la déclaration (37) ; `hi` avant `lo` (42) ; icône par `draw_icon`
  (46), par une locale `f2 = panel_fade * panel_fade` avant la copie (46), copie dans une virgule
  (37), dans un bloc (37).

## TObjEneNanoDrago (8C0BFBC8-8C0C26B4)

- Classe : `TObjEnemyCustom` (slots `is_in_view3` 14, `can_attack` 22, `get_node_position` 78,
  `init_from_set_entry` 90), 0x444 octets. Champs propres : `grow_count` +0x3A8 (short), point de vol
  +0x3AC, bouches +0x3B8/+0x3C4 (noeuds 0x55 et 0x54), cibles du laser +0x3D0 (nombre) et +0x3D4
  (12 `u16`), angle parcouru +0x3EC, distance +0x3F0, vitesse +0x3F4, délai de secousse +0x3F8,
  bascule d'attaque +0x3FC, enfoncement de mort +0x400, `ColorFade` +0x404, hauteur de vol +0x420,
  vitesse de descente +0x424 (`float`, mort en vol), `CameraFade` +0x428. Paramètres de variante
  +0x36C : portée de vue +0, vitesse +4, virage +8.
- Demande de phase par l'inline `nd_request_phase` (bit 0 de +0x3A4), comme `TObjEneDarkGunner`.
- Formes notables :
  - ordre des `case` du source = ordre des blocs (P7.13) : `case 7` en dernier dans
    `dispatch_phase`, `case -1` en dernier dans `state_appear`, `state_grow`, `state_flinch`,
    `state_fly_approach` ;
  - `x--; if (x <= 0)` (relecture) contre `if (--x <= 0)` (P8.161), selon la fonction ;
  - appelées définies **après** leurs appelantes (sinon dépliées, P8.574) : `collect_laser_targets`
    avant `try_add_laser_target`, `state_breath`/`state_laser` avant `capture_node_matrices`,
    `fire_laser`, `spawn_breath_particle` ;
  - ombre : `(1.0f - hover * 0.01f) * (scale * 5.0f)` ;
  - `prev_hp - hp > prev_hp / 4` (P8.662) ; `0.0016000001f` écrit tel quel ;
  - `pick_approach_point` : `if (!h) return;` sans `njPopMatrixEx` (P8.661) ; vecteurs locaux
    initialisés `{200.0f, 0, 0}` et `{best, 0, 0}` (P8.78) ;
  - `state_fly_approach` : booléen par l'inline `nd_motion_at` (P8.663), branches dans l'ordre de
    l'image (`if (flag) … else …`, `if (hover < 50) … else …`, `if (hover <= 0) … else if …`).
- `load_movement_params` reçoit `this` (`mov r14,r4` dans `run_task` et le constructeur) : la
  signature `void f(void)` de signatures.csv est à revoir (le corps n'utilise pas l'argument).

### Impasse : constructeur (8C0BFBC8)

- Premier jet sans `@addr` (ordre de Ghidra, comme celui de `TObjEneGyaranzo`) : 221 lignes
  d'écart dès la copie `dest = pos` (registres et ordre des littéraux) ; `this` est gardé sur la pile
  (`mov.l @r15,rN` avant chaque accès, P3.5). `permute.py` : 506 octets au mieux (3 000 essais).

## permute.py

- 8C1014F4 (TRaderMapCore) : 4 octets au mieux en 3 000 essais, avec `opt_propagation off` ; la
  forme ordinaire (inline, P8.28) a été trouvée à la main.
- 8C09A294 : depuis 66 octets, 66 au mieux (3 001 essais) ; depuis 37 octets, **23** (3 002 essais,
  copie `float yy = y;`, sans pragma, gardée dans le fichier).
- 8C0BFBC8 (NanoDrago) : 506 octets au mieux (3 000 essais).

## Points à vérifier

- `symbols/signatures.csv` : `TObjEneNanoDrago_load_movement_params` est `void f(void)` ; l'image
  passe `this` en r4 (deux appelants). La preuve déclare `(TObjEneNanoDrago *e)`.
- `enemy_acquire_target_confused` (8C0C34E8) : son retour est testé dans `state_chase` (`tst r0,r0`) ;
  la preuve le déclare `long`.
- `entity_list` (8C477D40) déclaré tableau de pointeurs d'entités, `num_players`/`num_enemies` en
  `long` ; `nano_drago_motion_table` 8C3116FC, `nano_drago_spheres` 8C3117D8, `nano_drago_params`
  8C3117BC (portée, vitesse, virage), `TObjEneNanoDrago_name` 8C311830, `nano_drago_files` 8C3116EC :
  noms posés par `@sym`.
- `TRaderMapCore` complète : à reporter dans `symbols/proofs.csv` et translation-units.csv.

## Vérifications

- `tools/run_proofs.sh` (worktree, avant la dernière retouche de 8C09A294) : 1 194 fichiers, 0 échec,
  10 855 fonctions recompilées. `check_proofs_symbols.py -v` : 0 contradiction.

## Auto-contrôle (graine 2026)

- 20 fonctions tirées parmi les 33 `@addr` du lot (`random.seed(2026)`, `random.sample`) : toutes
  MATCH, nom et taille cohérents avec `functions.csv` (`state_fly_approach` 1 192,
  `pick_approach_point` 282, `rader_map_draw_cnk_model` 98, `TRaderMapCore_ctor` 722, etc.) :
  **20/20**.
