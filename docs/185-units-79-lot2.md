# Phase 82, lot 2 : grandes fonctions de TBoss1Dragon

Spec : `specs/081-shc-1/`. Fichier : `tests/mwshc/units/TBoss1Dragon.cpp` (`@unit-partial`,
`@compiler r3ide`, `-O4`). Suite de docs/182 (phase 79, lot 1). Patterns versés : P8.1460 à
P8.1465 (docs/45).

## Bilan

- Unité `TBoss1Dragon` (8C065468-8C073530, 104 fonctions) : 71 prouvées avant le lot.
- **13 fonctions nouvelles recompilées à l'octet** (13/13 MATCH). L'unité passe à 84/104.
- Octets : 9 816 octets de code selon `symbols/functions.csv`, 13 308 octets avec les pools
  et les tables de sauts (écart entre deux adresses de fonctions).
- Fichier : 66/66 fonctions balisées en MATCH.
- `tools/run_proofs.sh` complet : 1 231 fichiers, 0 échec, 13 212 fonctions recompilées.
- `check_proofs_symbols.py -v` : 0 contradiction. `symbols/proofs.csv` n'est pas modifié.

Fonctions prouvées (adresse, taille du CSV, octets avec le pool) :

| Adresse | Fonction | Taille | Avec pool | Essais |
|---|---|---|---|---|
| 8C068318 | `release_pilot` | 442 | 692 | 3 |
| 8C067B90 | `draw_model` (ligne de coups au sol) | 472 | 556 | 5 |
| 8C0689BC | `state_idle` | 478 | 604 | 1 |
| 8C07142C | `state_pilot_underground` | 544 | 708 | 3 |
| 8C071E74 | `state_burrow_cross_arena` | 686 | 920 | 3 |
| 8C071ABC | `state_burrow_circle` | 694 | 952 | 1 |
| 8C0716F0 | `state_pilot_burrow_move` | 776 | 972 | 2 |
| 8C066910 | `run_task` | 780 | 1 080 | 2 (déclarations) |
| 8C069AA8 | `state_take_off` | 788 | 1 112 | 2 |
| 8C06D150 | `state_burrow_travel` | 1 058 | 1 436 | 1 |
| 8C06D6EC | `state_burrow_chase` | 1 024 | 1 416 | 2 |
| 8C06DC74 | `state_burrow_travel_ultimate` | 1 016 | 1 400 | 1 |
| 8C0692CC | `state_fire_breath` | 1 058 | 1 460 | 2 |

Remarque : les tailles du brief (colonne « Taille ») sont celles du CSV. Pour 8C06D6EC, la
fonction va en fait jusqu'à 8C06DC74 (table de sauts suivie jusqu'à 8C06DC56).

## Formes utiles

- **Aides inline et pile (P8.1462)**. Les locales de la fonction sont en haut du cadre, la
  dernière déclarée la plus basse. Les locales des fonctions dépliées sont dessous, le dernier
  dépliage le plus bas. Une locale de l'image placée sous le paquet d'un `send_actions` déplié
  vient d'une aide inline. Aides écrites (toutes dépliées, aucune n'existe seule dans l'image) :
  `rumble_local_player` (vibration selon la distance, 4 états), `burrow_hit` (coup du monticule,
  5 états), `send_current_actions` (paquet 6x12 de la phase courante, sans `run_phase`),
  `motion_root_y` (hauteur du noeud racine, deux fois dans l'envol), `clamp_hp_after_hit` (quatre
  fois dans `run_task`), `place_on_circle`, `release_breath_emitters` (paramètres pointeurs : les
  pointeurs locaux r10/r11 de l'appelant sont réutilisés).
- **`#pragma inline_depth(2)`** avant `burrow_hit` pour déplier `attack_collider_hit` dans l'aide
  (P8.1464). Le pragma reste actif jusqu'à la fin du fichier ; les 66 fonctions restent en MATCH.
- **Paramètre `unsigned short`** de `player_send_change_hp` (P8.1460).
- **Prédicat inline** `first_half()` (`battle_stage_flag < 50`) : `cmp/gt ; movt ; tst ; bf`
  (confirme P8.868).
- **Paramètres modifiés sur place** dans `draw_model` (P8.1461) ; invariant écrit dans la boucle
  (P8.1463) ; `from -= w;` écrit avant `njPushMatrixEx()` pour finir dans le délai du `jsr`.
- **Cible de `angle_approach` dans une locale** (P8.1465).
- **`switch` à un cas** `switch (*stage) { case 0: if (…) {…} break; }` : `tst ; bt ; bra`
  (confirme P7.26 et P7.42). `switch (*cnt) { …; case 2: break; }` reproduit les `bra fin` vides.
- **`>=` flottant** : `if (d >= 700.0f) power = 1; else …` place le bloc `else` du source en
  second (confirme P8.70) ; `if (stick <= 0.1f) done = 1; else …` de même.
- `run_task` : `if (net_role != 1) {…} else {…}` (le cas 1 en fin de fonction) ; appels
  virtuels aux emplacements 41 (`took_damage`, rend un `long`), 50, 51, 94 et 110 (ajoutés à
  `TObjEneDD_ST`).
- Cas des `switch` d'état dans l'ordre des blocs de l'image (P7.13), cas vides énumérés.

Champs ajoutés (offsets prouvés par les octets) : `TObjEneDD_ST` +0xF8 `motion_frame`, +0x100
`motion_speed`, +0x130 `cur_motion`, +0x3B0 `target_point`, +0x3BC `target_dir` ;
`TBoss1Dragon` +0x42C `mouth`, +0x438 `mouth_dir`, +0x444 `breath_fx`, +0x5E8 `aim_dir`, +0x5F4
`aim_distance`, +0x6F8 `burrow_count`, +0x6FC `net_locked`, +0x734 `circle_angle`, +0x830
`state_counter_b`, +0x834 `breath_timer`, +0x83C `angle_step`, +0x844 `travel_speed`, +0x848
`travel_dist`, +0x84C `travel_radius`, +0x858 `fly_origin`, +0x874/+0x878 émetteurs du souffle,
+0x87C `leader_takeover_pending`. Pad du pilote `PilotPad` (+0x08 boutons, +0x18 angle du stick,
+0x1C amplitude). Noms de travail.

## Impasses et fonctions non tentées

- Aucune fonction tentée n'est restée en `near`.
- `state_fly_to_dive_point` 8C06C5D8 : lue (export Ghidra illisible, calculs en double
  précision mal décodés), non tentée faute de temps.
- Non tentées (17) : `state_fly` 8C069F00, `load_assets` 8C065928, `state_flinch` 8C06BB8C,
  `state_walk` 8C068C18, `state_emerge` 8C06E1EC, `state_pilot_hover` 8C0704DC, `render`
  8C072C74, `state_fireballs_synced` 8C06AD48, `state_pilot_stand` 8C06F3C8, `state_land`
  8C06B42C, `state_intro_demo` 8C07228C, `state_dying` 8C06EB3C, constructeur 8C065F80,
  `state_pilot_fly_move` 8C070BA0, `state_fireballs` 8C06A4E0, `state_pilot_walk` 8C06FB00, et
  `state_fly_to_dive_point`. Les aides écrites ici (`rumble_local_player`, `burrow_hit`,
  `send_current_actions`, `motion_root_y`) devraient servir aux états pilotés et à l'émergence.
- Les trois `near` connues (8C0655B4, 8C067144, 8C06718C) n'ont pas été reprises (consigne).

Formes essayées sans succès avant la forme retenue :

- 8C068318 : comparaison directe `battle_stage_flag < 50` (pas de `movt`) ; locale
  `unsigned short id` (registres r1/r5 inversés).
- 8C067B90 : locales `step` et `k` (case de pile de plus, puis ordonnancement) ; boucle `for`
  sur `t = from - w`.
- 8C07142C : vibration écrite dans le `case` (pile inversée) ; `if (d < 700.0f)` (blocs inversés).
- 8C071E74 : `AttackDesc` dans le `case` (pile) ; aide sans pragma (`jsr` vers
  `attack_collider_hit`).
- 8C0716F0 : paquet écrit dans le `case` (pile).
- 8C069AA8 : `if (*stage == 0 && …)` (`bf` court au lieu de `bt ; bra`).
- 8C06D6EC : cible en argument (lecture de `angle_y` avant le calcul).
- 8C0692CC : aide de libération sur les champs (rechargements au lieu de r10/r11).

## permute.py

Aucun appel : toutes les fonctions tentées ont été réglées à la main en 1 à 5 compilations.

## Points à vérifier

- `player_send_change_hp` (8C02A5A8) : `unsigned short id` ici, `unsigned long client` dans
  `units/gap_8C05BE44.cpp`. Les deux compilent à l'octet ; le prototype commun reste à choisir.
- 8C2FD5CC : objet Ninja dessiné par la ligne de coups (`njCnkEasyDrawObject`). Absent de
  `symbols/globals.csv` ; repris sous le nom `mine_blast_object` de `units/TBoss2Mine.cpp`
  (même adresse). Le nom paraît propre à la mine : un nom neutre serait plus juste.
- `draw_model` (8C067B90) : le nom du CSV ne décrit pas la fonction. Elle frappe une ligne de
  points devant le dragon (`AttackDesc` 8C2901A0, rayon `w - 2`) et dessine l'objet à chaque
  pas ; appelée par `state_flinch`. Renommage à étudier (par exemple `strike_ground_line`).
- `release_breath_emitters` est une aide libre (`inline`, hors classe) : rien ne dit si
  l'original était un membre.
- Slots virtuels nommés par l'usage : 41 `took_damage` (rend non nul après un coup), 50, 51,
  94, 99, 100, 110 laissés en `vNN`. Le slot 102 (`make_targetable`) est appelé à l'entrée des
  états souterrains : le sens du nom existant reste à confirmer.
- Champs `travel_speed` (+0x844) et `travel_dist` (+0x848) : rôle variable selon l'état
  (vitesse, distance, hauteur, vitesse maximale). Noms de travail.

## Auto-contrôle (graine 2026)

54 éléments nouveaux (41 `@sym` ajoutés, 13 fonctions), 20 tirés par `random.seed(2026)` puis
`random.sample` : chaque `@sym` comparé à `symbols/functions.csv` / `globals.csv`, chaque
fonction relancée par `tools/mw_compare.py`. Résultat : **20/20 conformes** (16 `@sym` au même
nom, `njCalcPoint` = `r11.libninja.a._njCalcPoint` ; 4 fonctions en MATCH : 8C06D6EC, 8C068318,
8C07142C, 8C0692CC).
