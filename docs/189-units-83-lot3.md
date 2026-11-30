# Phase 86, lot 3 : TBoss1Dragon et TBoss2DeRolLe

Point d'étape : lot arrêté après sept fonctions prouvées et deux near nouvelles. Cinq fonctions
restent non tentées (voir « Restes »). La reprise après la levée de la limite d'usage a continué le
même worktree.

Contrôles : `tools/run_proofs.sh` complet 1 291 fichiers, 0 échec, 13 704 fonctions recompilées ;
`check_proofs_symbols.py -v` : 0 contradiction.

Fichiers : `tests/mwshc/units/TBoss1Dragon.cpp`, `tests/mwshc/units/TBoss2DeRolLe.cpp` (toujours
`@unit-partial`), `docs/45-codegen-patterns.md` (P8.1620 à P8.1627), ce document.
`symbols/proofs.csv` n'est pas touché.

| Unité | Avant | Après | Nouvelles (octets réels) | Near nouvelles |
|---|---|---|---|---|
| TBoss1Dragon | 96/104 | **98/104** | 2 (3 968) | 8C065F80 (constructeur, 24 octets) |
| TBoss2DeRolLe | 84/96 | **89/96** | 5 (11 172) | 8C149ED4 (laser, 947 octets) |

Tailles réelles = adresse de la fonction suivante. Total : 7 fonctions, 15 140 octets.

## Fonctions prouvées (de la plus petite à la plus grande)

- `TBoss1Dragon::render` 8C072C74 (1 816). Modèle cloné (capture des points par nœud) si
  `fade.v10()` (+0x28 du fondu) rend 0, sinon ombre aplatie (`njSetConstantMaterial`, couleur
  8C308D90 copiée en structure), test d'occultation de la caméra (quatre points, puis en phase 9 un
  point à 25 devant et les sphères des pièces 1 et 2 par l'aide inline `parts_occlude`), fondu
  `camera_fade_start/stop/update/is_active`, modèle normal. Points captures `captured[3]` +0x408.
  Placée avant `boss1_dragon_point_occludes_player` (sinon dépliée, P8.1622) ; locales de pile en
  ordre inverse (P8.1620) ; `void *m` unique pour les deux sauvegardes du modèle (P8.1621) ;
  `floor_dist` écrit après les deux vecteurs (locale `d`) ; ordre des quatre écritures de capture
  `count, out, index, cursor` (24 permutations essayées par script).
- `TBoss2DeRolLe::state_intro` 8C145AF8 (1 900). Attente de 55 frames, saut (mouvement 1) avec
  gerbes à trois fenêtres de frames, nage vers le point de couloir 0, fin de la caméra de démo (deux
  `DemoCameraParams` : Ultimate ou non). Champs `cur_motion` +0x130, `target_point/dir/distance`
  +0x3B0..+0x3C8, `intro_offset` +0x744. Correspond du premier coup.
- `TBoss2DeRolLe::state_leap_lane3_to_lane1` 8C147A70 (1 948). `dont_inline` (P8.1622) ;
  `switch (*q)` pour les gerbes (`case 2: case 3:`) ; `*t >= 2` ; tests flottants inversés
  (`if (*dvz <= 0.0f)`, `if (*vz <= 0.0f)`) ; pas de frame `0.105000004f` (P8.1626).
- `TBoss1Dragon::state_fireballs` 8C06A4E0 (2 152). Virage en deux phases (35 puis 25 frames) en
  deux aides inline `turn_profile_init(long *)` / `turn_profile_step()` ; champs `turn_base`
  +0x67C, `turn_v0/v1/d1` +0x688..+0x690 ; `case 0` qui tombe dans le `case 1` (P8.1623) ;
  `long g = *goal` avant l'écriture de `turn_rate` (P8.1627) ; trois boules en éventail (`p = pos;
  p.x = r.x * dist + p.x`).
- `TBoss2DeRolLe::state_ram_tunnel` 8C14820C (2 288). Treize pointeurs d'état déclarés dans l'ordre
  des adresses (six vont en pile) ; deux `case 6: break;` (P8.1624) ; `*c >= 2` ;
  `a.x -= *side * (rand * 50.0f)` ; branche « 24..30 » écrite en positif. Champs `ram_accel/speed/
  base_z/spin` +0x72C..+0x738, `node_point7/8` +0x46C/+0x478.
- `TBoss2DeRolLe::state_swim_lanes` 8C1466C4 (2 324). `dont_inline` et macro `TRAPEZOID_SETUP`
  (huit profils, P8.1622) ; chaînes sur `lane_target` et `f_067C` en `switch` (P8.1625) ;
  `done = f_067C == 2;` avant `pos.z = …` (P8.1627) ; ordre des locales `p, q, x0, z0`.
- `TBoss2DeRolLe::state_cross_lanes` 8C146FD8 (2 712). `switch (*p)` à deux cas, `*t >= 3`,
  macro `BODY_OFFSET_DECAY`, boucle des segments en `for` + `break` (P8.1543) placée après le
  test (la copie suit le test).

## Near nouvelles

- `TBoss1Dragon::TBoss1Dragon` 8C065F80 : taille exacte, 24 octets d'écart sur le seul appel
  `TObjEnemy_init_battle_params` (this relu tôt dans l'image, dans le délai du `jsr` chez mwshc).
  Formes essayées : trois locales (deux ordres), pointeur local `e`, arithmétique de pointeur,
  aide `extern "C" inline`, méthode membre. permute.py : 1 816 essais, 24 octets au mieux. Le
  reste du constructeur correspond (membres `child_root(0)`, `AccelProfile()`, `TMaterialFade()`,
  `PSOV2Encryption()` ; `TBoss1DragonDamage` à constructeur inline ; `map_enemy_state_load`).
- `TBoss2DeRolLe::state_laser` 8C149ED4 : 2 516 octets contre 2 484, 947 octets d'écart. Registres
  des pointeurs d'état permutés, calcul du rayon (v, w, k) ordonné autrement. Formes essayées :
  quatre ordres des locales, branche `motion_frame > 12` inversée (gain), point de bouche par
  pointeur `dd` (taille exacte une fois, registres faux), aide `laser_light_follow` (trois formes).
  permute.py : 2 053 essais, 636 octets au mieux. Le source reste dans le fichier, sans `@addr`.

## permute.py

Deux appels (`--jobs 2 --max-minutes 3`) : constructeur 8C065F80 (24 octets, inchangé) et laser
8C149ED4 (947 → 636 octets, sans correspondance ; la variante n'est pas reprise). Les autres écarts
ont été levés à la main par un petit script de variantes textuelles (brouillon), 2 à 24
compilations par point.

## Restes (non tentés)

- TBoss1Dragon : `state_emerge` 8C06E1EC (2 384) et `state_fly_to_dive_point` 8C06C5D8 (2 936) :
  l'export Ghidra est illisible (paires de flottants vues comme `double`) ; il faut écrire depuis le
  désassemblage. Aucun `fschg` dans 8C06E1EC (vérifié) : la remarque de docs/188 vient de Ghidra.
- TBoss2DeRolLe : constructeur 8C143A54 (2 596), tâche du tunnel `TObjBoss2Tunnel_run_task`
  8C14BFE8 (2 792).
- Near connues non reprises (consigne) : TBoss1Dragon 8C0655B4, 8C06718C, 8C065928 ;
  TBoss2DeRolLe 8C144FA8, 8C145068, 8C1452E0, 8C145718.

## Points à vérifier (agent principal)

1. `symbols/proofs.csv` : 7 adresses nouvelles (8C072C74, 8C06A4E0, 8C145AF8, 8C1466C4, 8C146FD8,
   8C147A70, 8C14820C).
2. Globales nouvelles sans ligne dans `symbols/globals.csv` : `boss1_dragon_particle_ids` 8C2901FC
   et `_ultimate` 8C29021C (tables de particules du dragon), `TBoss1Dragon_variant_params` 8C3088F0,
   `TBoss1Dragon_spheres` 8C30890C, `TBoss1Dragon_motion_table` 8C308ACC, `TBoss1Dragon_name`
   8C308C7C, `boss2_laser_attack` 8C2918A0 (descripteur de coup du laser, rayon 16),
   `__vt__18TBoss1DragonDamage` 8C26E4B0 (vtable déjà nommée dans class-hierarchy).
3. Champs nouveaux : TBoss1Dragon `captured[3]` +0x408, `turn_rate` +0x674, `turn_base` +0x67C,
   `turn_accel_a/b` +0x680/+0x684, `turn_v0/v1/d1` +0x688..+0x690, `turn_frame` +0x694 ;
   TObjEneDD_ST (dans l'unité) `set_index` +0x30, `stats` +0x184, `variant_params` +0x36C,
   `wall_margin` +0x398 ; TMaterialFade : slots +0x20 (`v08`, rendu en fondu) et +0x28 (`v10`,
   0 = rendu par le clone) ; TBoss2DeRolLe `cur_motion` +0x130, `target_point/dir/distance`
   +0x3B0..+0x3C8, `node_point7/8` +0x46C/+0x478, `ram_*` +0x72C..+0x738, `intro_offset` +0x744
   (aussi direction du laser), `laser_end` +0x750.
4. `render_edit_mode` de TBoss1Dragon déclaré virtuel (slot 111, +0x1C4) : vérifier que les autres
   preuves de l'unité restent vertes (elles le sont ici).
5. Pragmas `dont_inline` sur trois états de TBoss2DeRolLe : l'origine réelle de l'appel à
   `trapezoid_motion_plan` (ordre du fichier d'origine ?) reste inconnue.

## Auto-contrôle (graine 2026)

20 des 80 lignes `@sym` ajoutées, tirées par `random.seed(2026)` : les 20 adresses figurent comme
mots du pool d'au moins une des neuf fonctions écrites (désassemblage de l'image). 15 noms sont
identiques à `symbols/` ; 2 sont des variantes du même symbole (`reset__12AccelProfileFv` =
`accel_profile_reset`, `njCalcPoint` = `r11.libninja.a._njCalcPoint`) ; 3 sont des globales
nouvelles (`boss1_dragon_particle_ids`, `TBoss1Dragon_variant_params`,
`__vt__18TBoss1DragonDamage`, point 2). 0 erreur.

## Usage

Environ 230 appels d'outils sur deux sessions (une interruption pour limite d'usage).
