# Phase 85, lot 4 : TNpcPlayer, TObjPlayer (8C01E5C0), TObjAction (8C043774)

Point d'étape : lot arrêté par économie d'usage. TNpcPlayer est bien avancée. Les fonctions de
TObjPlayer et de TObjAction (toutes de 872 à 4 566 octets) n'ont pas été tentées.

## Bilan par unité

| Unité | Avant | Après | Nouvelles (octets, functions.csv) | Proches |
|---|---|---|---|---|
| TNpcPlayer (8C10C220-8C11133C) | 42/67 | 56/67 | 14 (7 588) | 3 (8C10DB58, 8C110984, 8C10FCD4) |
| TObjPlayer (8C01E5C0) | 385/419 | 385/419 | 0 | 0 (non tentées) |
| TObjAction (8C043774) | 78/92 | 78/92 | 0 | 0 (non tentées) |

Aucune unité n'est complète : TNpcPlayer reste `@unit-partial`.
`tests/mwshc/units/TNpcPlayer.cpp` : 53/53 fonctions marquées `@addr` correspondent (`mw_compare`).

### TNpcPlayer (`tests/mwshc/units/TNpcPlayer.cpp`)

Prouvées (de la plus petite à la plus grande) :

- 8C10D234 `npc_update_anchor_from_leader` (290) : `if` imbriqués, le cas complexe en premier
  (`!(dist > fd * fd)`) ; `v.z` avant `v.y = 0`. Champs `ai_param_flags` (+0x38), `follow_distance`
  (+0x58).
- 8C10F70C `npc_enemy_spheres_touching` (290) : `return 0` anticipé sur le collisionneur nul ;
  `c->hit = *s` (sphère de 0x2C octets en +0xD8 du contrôleur). Champs Entity +0x64, NpcCtrl +0x98.
- 8C10DD1C `TNpcPlayer_cast_technique` (346) : paquet 6x47 à constructeurs inline (en-tête 0x1A,
  puis 0x3D, puis octets 4..7), cibles `IdEntryB[10]` par `__construct_array` ;
  `(unsigned long)(k - 15) <= 1`.
- 8C10D090 `TNpcPlayer_pick_visible_enemy_target` (356) : méthode inline `set_target(id, sphere)`
  (P8.1601) ; compteur +0x6C dans une aide inline ; flottant calculé après l'appel.
- 8C10FB2C `npc_side_step_point` (376) : vecteurs locaux déclarés dans l'ordre inverse de la pile
  (P8.30).
- 8C10DFCC `TNpcPlayer_watch_self` (436) : `TNpcPlayer_check_target_in_range(c, float r,
  unsigned short id)` (P8.1600) ; `prev_pos` de NpcCtrl en `Vec3f` (+0x9C).
- 8C10D7F4 `TNpcPlayer_execute_mode` (478) : `switch (*(unsigned long *)&ai_mode)` (P8.1605) ;
  `(long)wait_frames >= 0x1518` (P8.1606) ; prédicat `subc` (P3.2).
- 8C10F8C4 `npc_find_wall_bypass_point` (560) : `NjsLine` local, six vecteurs en pile.
- 8C10F3A8 `npc_target_list_quicksort` (638) : récursion simple dépliée trois fois sous
  `auto_inline on` + `inline_depth(3)` locaux (P8.1604).
- 8C10C220 et 8C10C53C, constructeurs (678 chacun) : `this` sur la pile (P3.5), virtuel v75
  (+0x12C) déclaré dans Entity (P8.1602) ; `TNpcPlayer_create_collider(NpcCtrl *, long)` pour
  l'`extu.w` (P8.1603) ; paramètres `(unsigned short, unsigned short, long[, long], TObject *)` ;
  copie de 0x28 octets de `npc_ai_params_table` en +0x34. Le second constructeur ne diffère que par
  `busy = pk` (corps recopié, P8.155).
- 8C110290 `npc_path_segment_clear` (708) : flottants en tête dans l'ordre fr15..fr12 (P8.1607).
- 8C10CA18 `TNpcPlayer_decide_mode` (844 ; 1 204 réels) : `switch (f_0020)` ; chaque `if` écrit
  dans le sens de l'image (bloc « alors » en chute). Taille réelle plus grande que dans
  functions.csv (point à vérifier).
- 8C10D384 `TNpcPlayer_decide_combat_state` (910) : `unsigned char st` (bits 1 et 2), trois blocs
  `if (st == 3/2/1)` écrits en entier, aide inline `npc_engage_due` (seuil 30).

Proches :

- 8C10DB58 `TNpcPlayer_choose_attack` : 24 octets. La technique est en r14 (r13 dans l'image) ;
  l'image convertit `tp - coût` avant `max_tp`. Essais : 6 ordres de locales en tête, rapport en
  ligne, locale `long d`, aide `npc_frac` (21 octets), aides inline lisant les champs, `t > r`.
  permute.py 3 min : 10 octets (copie temporaire de `f2`, forme non naturelle, non gardée).
- 8C110984 `sub6x69_handler` : 24 octets. Le paquet est en r11 (r13 dans l'image), les constantes
  de la boucle en r13/r12 (r12/r11). Essais : joueur déclaré en tête ou par bloc, `id` local.
  permute.py 3 min : 24 octets. Indice : dans l'image, le joueur du dernier `else` est en r11,
  distinct des autres.
- 8C10FCD4 `npc_find_detour` : 131 octets (registres flottants de la fin). Trouvé : `float r = rr;`
  après l'appel de 8C110290 (500 → 229 octets), `long st = n->stuck`, coin `c3` complet avant `c4`.
  Essais sans effet : coordonnées en locales, trois formes de la condition. La condition de l'image
  teste `kind == 0` deux fois (écrit tel quel). permute.py 2 × 3 min : 28 puis 125 octets avec des
  temporaires non naturels (non gardés).

Non tentée (usage) : 8C10E1E8 `TNpcPlayer_navigate_to_anchor` (1 476).

Déclarations ajoutées : virtuels `v06`..`v75` d'Entity ; `NpcAiParams` (copie brute) ;
`Entity::CollSphere` (`r1` +0x0C, `r2` +0x10, `kind` +0x14) ; globales `npc_attack_techs`
(8C291290), `npc_detour_point_c`/`_d` (8C31B538, 8C31B544), `npc_player_name` (8C31B51C).
Aucun nom ni type tiré des dumps.

### TObjPlayer et TObjAction

Non tentées (usage) : 8C01F4F0 `TObjPlayer_ctor3` (872), 8C01EF50 `TObjPlayer_ctor2` (950),
8C02B2D8 `battle_rules_apply_to_players` (994), 8C01E920 `TObjPlayer_ctor` (1 028) ;
8C0477B8 `take_physical_damage` (1 190), 8C047E80 `receive_attack` (3 276), 8C048F80
`receive_player_attack` (4 566). 8C04A718 est un fragment (sans prologue, atteint par `jmp`
depuis 8C048F80, registres r12/r13/r14 et fr14 hérités) : non compilable seul. Relevé pour
`battle_rules_apply_to_players` : boucle sur 12 joueurs, une vingtaine d'accesseurs
`battle_rules_get_*` et quatre remises à zéro d'état (`status[k]`) qui ressemblent à une aide inline.

## permute.py

Cinq appels (`--jobs 2 --max-minutes 3`) :
- 8C10DB58 : 24 → 10 octets (variante non naturelle) ;
- 8C10DFCC : premier appel mal visé (`--def` sur un prototype) ; la fonction a ensuite été
  prouvée à la main (P8.1600) ;
- 8C110984 : 24 → 24 octets ;
- 8C10FCD4 : 500 → 28 octets (temporaires ; la copie de `rr` en a été tirée), puis 227 → 125
  octets (ordre de `c3.z` repris).

## Patterns versés dans docs/45

P8.1600 à P8.1607 (plage P8.1600-P8.1619) : flottant dans le prototype et ordre d'évaluation,
méthode inline à paramètres, virtuel de rang élevé, `extu.w` vers un paramètre `long`, récursion
dépliée par `inline_depth(3)` local, `switch` par `unsigned long *`, `(long)` sur un compteur
`short`, flottants en tête dans l'ordre des registres.

## Points à vérifier par l'agent principal

- `symbols/globals.csv` : 8C291274 `TWindowActionPalette_slot_link_table` est typé `u32[8]`,
  mais 8C291290 (dans cette plage) est une table distincte `long[3][2]` = {0,1},{3,4},{6,8}
  (techniques d'attaque du PNJ, lue par 8C10DB58). Taille de 8C291274 à revoir.
- `symbols/functions.csv` : 8C10CA18 mesure 1 204 octets (844 listés) ; 8C10D384 ~1 136.
- 8C10EC88 `TNpcPlayer_check_target_in_range` : prototype source `(NpcCtrl *, float, unsigned
  short)` ; 8C10EEE4 `TNpcPlayer_create_collider` : second paramètre `long`. Signatures à reporter.
- La forme P8.1605 pourrait lever la proche 8C110E3C `TNpcPlayer_set_mode` (non essayé).
- `npc_segment_is_clear` (8C110580) reçoit le `TNpcPlayer` dans 8C10FCD4 (cast vers `NpcCtrl *`) :
  type du premier paramètre à revoir.

## Auto-contrôle (graine 2026)

20 éléments tirés parmi 44 (14 fonctions, 19 champs, 8 patterns, 3 proches) : 8C10F8C4,
`attack_rate` +0x57, `CollSphere.kind` +0x14, proche 8C10DB58, 8C10D7F4, `ai_param_flags` +0x38,
P8.1602, `heal_kind` +0x96, P8.1604, `NpcCtrl.prev_pos` +0x9C, `Entity.f_0064`, `search_range`
+0x3C, 8C10D234, `action_rate` +0x56, 8C10DD1C, 8C10D090, 8C10C220, P8.1603, P8.1600, P8.1605.
Relus contre `mw_compare` et le désassemblage (`add #87` pour +0x57, `@(0xC0)` = 0xAC + 0x14,
`@(56,r12)`, littéral 0x96, `mov #100` pour +0x64, `add #60` pour +0x3C…) : 20/20 conformes.
