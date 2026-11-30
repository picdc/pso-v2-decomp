# Phase 85, lot 3 : états de TBoss1Dragon

Point d'étape : lot arrêté après onze états et une ancienne near, pour garder de l'usage pour la
documentation. Cinq fonctions restent non tentées ou lues seulement (voir « Restes »).

Contrôles : `tools/run_proofs.sh` complet 1 284 fichiers, 0 échec, 13 600 fonctions recompilées ;
`check_proofs_symbols.py -v` : 0 contradiction.

Fichiers : `tests/mwshc/units/TBoss1Dragon.cpp` (`@unit-partial`), `docs/45-codegen-patterns.md`
(P8.1580 à P8.1588), ce document. `symbols/proofs.csv` n'est pas touché.

| Unité | Avant | Après | Nouvelles (octets réels) | Near |
|---|---|---|---|---|
| TBoss1Dragon | 84/104 | **96/104** | 12 (20 772) | 3 restantes (8C0655B4, 8C06718C, 8C065928) |

Tailles réelles = adresse de la fonction suivante (les tailles de `functions.csv` sont trop
courtes, comme en docs/187).

## Fonctions prouvées (du plus petit au plus grand)

- `init_hp_threshold` 8C067144 (72). Ancienne near de docs/187 (13 octets), levée en passant :
  `long d = max_hp / 10; long t = max_hp - d;` (P8.1580). `state_flinch` la déplie.
- `state_fly` 8C069F00 (1 504). Virage par le profil `accel_b` (+0x634) puis translation par
  `accel_a` (+0x610), `accel_profile_*` appelées. Champs nouveaux : `target_distance` +0x3C8,
  `saved_target_dir` +0x604, `turn_sign` +0x678. Correspond du premier coup.
- `state_flinch` 8C06BB8C (1 616). `check_half_hp` définie après l'état (P8.1581) ; tables de
  reprise 8C3087B0 / 8C3087F8 déclarées à part (P8.1584) ; glissade par `rider_slide_scale`
  (P8.1588).
- `state_walk` 8C068C18 (1 716). `send_current_actions` remontée avant `state_idle` ; aide
  `target_near_front` (deux `Vec3f` sous le paquet, déclarés `p` puis `d`) ;
  `target_distance < *reach` (P8.1586). Champs `target_entity` +0x3AC, `retarget_counter` +0x3CC,
  `retarget_period` +0x3D0.
- `state_pilot_hover` 8C0704DC (1 732). Huit paquets ; aide `dive_requested` et membre
  `second_half()` (P8.1583) ; placé après le pragma `inline_depth(2)` (P8.1582).
- `state_fireballs_synced` 8C06AD48 (1 764). Graine réseau `rng` +0x744 (`PSOV2Encryption`), aide
  `rand_unit` (P8.1587) ; `0x2000 < *pitch` (P8.1586) ; `long a = angle_x & 0xFFFF` (comparaisons
  signées). Champs `angle_x` +0x60, `motion_frame_count` +0xFC, `target_angle` +0x840. Le second
  tirage du cas « joueur absent » réécrit `v.x` (l'image ne touche pas `v.z`).
- `state_pilot_stand` 8C06F3C8 (1 848). Aide `stand_dive_requested` qui garde le `jsr` du masque :
  état placé avant le pragma (P8.1582) ; premier paramètre de `pad_mask_if_window_locked` passé à
  `void *` (reçoit `this`). Correspond du premier coup.
- `state_land` 8C06B42C (1 888). Aide `landing_hit` (AttackDesc 8C29018C sous le `Vec3f` de
  `motion_root_y`), indices de jeu de paramètres n° 2 (`(&TBoss1Dragon_bp_stats_slot)[2]`, tables de
  5 mots), état placé après le pragma pour déplier `attack_collider_hit2` ;
  `body_world_y < pos.y + *root` (P8.1586) ; `switch (phase)` avec `case 8: default:`.
- `state_dying` 8C06EB3C (1 944). Aide `hud_lock(on)` (fenêtres et radar), caméra de démo
  (`DemoCamParams` : `flag` écrit avant `kind`), deux coups `d1`/`d2` et un `p` commun déclarés en
  tête du `case 0`. Slot 81 (+0x14C) : `v81(0)` (décalage = (n + 2) × 4 dans la numérotation `V(n)`).
- `state_intro_demo` 8C07228C (1 976). Deux variantes (normale, Ultimate), deux `Rot3` en tête du
  `case 0`, `new TBoss1DragonDemo(tl_01, 0.5f, &demo_active)` (+0x838). Correspond du premier coup.
- `state_pilot_fly_move` 8C070BA0 (2 188). Comme `state_pilot_burrow_move` (renvoi du cap toutes les
  30 frames, `if (pad->stick <= 0.1f)` d'abord) ; `rider_slide_scale(s, c, 2.0f)`.
- `state_pilot_walk` 8C06FB00 (2 524). Avant le pragma (comme `state_pilot_stand`) ;
  `motion_speed = k * (float)0.6` (P8.1585) ; fenêtres de frames `(f > 4 && f < 9) || (f > 24 &&
  f < 30)` en sortie anticipée.

Ordre du fichier : `state_fly`, `landing`… ne suivent plus les adresses. Avant le pragma :
`state_fly`, `state_fireballs_synced`, `state_flinch`, `check_half_hp`, `state_dying`,
`state_intro_demo`, `state_pilot_stand`, `state_pilot_walk`. Après : `state_land`,
`state_pilot_hover`, `state_pilot_fly_move`.

## Impasses et formes essayées

- `init_hp_threshold` dépliée dans `state_flinch` : `t -= d` (6 octets), `short t, d` + `d * 2`
  (23), boucle `for` (8) ; seule la forme de P8.1580 correspond, et elle lève aussi la near.
- `state_flinch` : `tab[i + 8]`, `(tab + 8)[i]` (littéral de base + `add`) ; locale `Vec3f` de bloc
  (en haut du cadre) ; `float k` dans l'aide sans locale de l'appelant (pas de rechargement).
- `state_pilot_hover` : `&& !first_half()` (3 octets), locale `ok` (registre sauvegardé en plus,
  784 octets), `!not_defeated()` (897).
- `state_fireballs_synced` : tirage écrit en ligne (31 octets), aide `rand_spread(k)` (31),
  `unsigned short a` (`cmp/hs`), `*pitch = *pitch + 0x40`, `>= 0x2001`.
- `state_land` : `pos.y + *root > body_world_y` (11 octets), deux formes `<=` / `>=` inversées.
- `state_pilot_walk` : `k * 0.6f`, `0.8f * 0.6f`, `(float)(0.8f * 0.6f)` (1 octet), `k * 0.6` (224).
- `state_dying` : `v83` (slot faux, 1 octet du pool) puis `v81`.

## permute.py

Aucun appel : chaque écart restant a été levé à la main en 1 à 5 essais ciblés (script
d'essais de variantes textuelles dans le brouillon, 3 à 6 compilations par point).

## Restes (non tentés ou lus seulement)

- `render` 8C072C74 (1 816) : lu (globales de capture 8C47947C.., ombre portée par
  `njSetConstantMaterial`, quatre tests d'occultation `boss1_dragon_point_occludes_player`, fondu
  +0x704). Nombreuses globales à déclarer ; non écrit.
- `state_fireballs` 8C06A4E0 (2 152) : lu ; profil de virage à deux phases (+0x67C..+0x694, champs
  non nommés) probablement en aide inline, `pick_fireball_target` (near) appelée. Non écrit.
- `TBoss1Dragon` 8C065F80 (constructeur, 2 132) : non tenté.
- `state_emerge` 8C06E1EC (2 384) : lu ; code à paires de flottants (`fschg`, Ghidra en `double`),
  non écrit.
- `state_fly_to_dive_point` 8C06C5D8 (2 936) : non tenté dans ce lot.

## Points à vérifier (agent principal)

1. `symbols/proofs.csv` : 12 adresses nouvelles (8C067144, 8C068C18, 8C069F00, 8C06AD48,
   8C06B42C, 8C06BB8C, 8C06EB3C, 8C06F3C8, 8C06FB00, 8C0704DC, 8C070BA0, 8C07228C) ; la near
   8C067144 de docs/187 disparaît.
2. Globales nouvelles sans ligne dans `symbols/globals.csv` : `boss1_dragon_land_attack` 8C29018C
   (AttackDesc, rayon 30 remplacé par `fparam[3]`), `action_script_8C3087B0` et
   `action_script_8C3087F8` (reprises après le recul), `boss1_dragon_dying_point_a/b` (8C2901E4 /
   8C2901F0, déjà `boss1_dragon_dying_vec_*_x` dans `globals.csv` : même adresse, nom de vecteur).
3. Champs nouveaux du dragon : `turn_sign` +0x678, `saved_target_dir` +0x604, `rng` +0x744 (taille
   supposée jusqu'à +0x82C), `demo_active` +0x838, `target_angle` +0x840 ; de `TObjEneDD_ST` :
   `angle_x` +0x60, `angle_z` +0x68, `motion_frame_count` +0xFC, `target_entity` +0x3AC,
   `target_distance` +0x3C8, `retarget_counter` +0x3CC, `retarget_period` +0x3D0.
4. `pad_mask_if_window_locked` : premier paramètre passé en `void *` (inutilisé ; `this` à un site).
5. Slot virtuel 81 (+0x14C) appelé avec 0 à la mort : rôle non identifié.

## Auto-contrôle (graine 2026)

20 des 37 lignes `@sym` ajoutées, tirées par `random.seed(2026)` : les 20 adresses figurent comme
littéraux du pool d'au moins une des onze fonctions écrites (désassemblage de l'image). 15 noms sont
identiques à `symbols/` ; 3 sont des variantes du même symbole (`TBoss1DragonDemo::__ct` =
`TBoss1DragonDemo_ctor`, `TBoss1DragonEffBullet::__ct` = `TBoss1DragonEffBullet_ctor`,
`njAddVector` = `r11.libninja.a._njAddVector`) ; 2 sont des globales nouvelles
(`boss1_dragon_land_attack`, `action_script_8C3087B0`, point 2). 0 erreur.
