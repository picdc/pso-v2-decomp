# Phase 75, lot 3 : TObjEneRe7Berura et TBoss4Type1 (fin) ; TBoss3VoloptP02 (unité neuve)

**Bilan** : **+40 fonctions** prouvées, aucune unité complétée. TObjEneRe7Berura 36/42 → 40/42,
TBoss4Type1 42/52 → 44/52, TBoss3VoloptP02 1/42 → 35/42. Patterns P8.860 à P8.874 (docs/45).
`run_proofs.sh` complet : 0 échec ; `check_proofs_symbols.py -v` : 0 contradiction.

## Bilan par unité

| Unité | Avant | Ajoutées | Après | Fichier |
|---|---|---|---|---|
| TObjEneRe7Berura | 36/42 | +4 | 40/42 | `tests/mwshc/units/TObjEneRe7Berura.cpp` (2 `near`) |
| TBoss4Type1 | 42/52 | +2 | 44/52 | `tests/mwshc/units/TBoss4Type1.cpp` (6 `near`, 2 non tentées) |
| TBoss3VoloptP02 (neuve) | 1/42 | +34 | 35/42 | `tests/mwshc/units/TBoss3VoloptP02.cpp` (nouveau, `@unit-partial`) |

La souche 8C154D90 de TBoss3VoloptP02 (families_p9.cpp) n'est pas recopiée.

## TObjEneRe7Berura (8C0D1594-8C0D45B4)

Prouvées (4) : `berura_punch_node_matrices_rec` 8C0D2158, `state_approach` 8C0D2C58,
`state_slap` 8C0D3584, `TObjEneRe7Berura_render` 8C0D40C4.

Formes réglées :

- Champs de TObjEneDD_ST ajoutés : cible +0x3AC, point de cible +0x3B0, direction +0x3BC,
  distance +0x3C8. Slots 22/24/27 typés (`can_be_hit`, `take_hit` flottant, `take_damage`) et 12
  (`is_in_view_online`). `ColorFade` : slot 8 (+0x28) `is_active`.
- `state_approach` / `state_slap` : cinq ou quatre pointeurs locaux en tête ; `case 0` qui tombe
  dans `case 1` ; aides inline `turn_done()` et `punch_ready()` (P8.868) ; `if (dist >= 30) … else
  if (turn_done())` (bloc `set_phase(4)` d'abord).
- `render` : visibilité comme Bringer ; ordre `active_0, active_1, render_obj` et `node_index = 0;
  saved = 0;` avant `fist_point` (P8.871) ; `specular & 0xFFFF` et `(specular >> 16) & 0xFFFF` ;
  compteur `j` propre à la boucle de remise des drapeaux.
- `BeruraArm` : mouvement +0x0C, image de fin +0x10, image de lancement +0x14, nœuds +0x18/+0x1C,
  objet Ninja +0x20 (pos, ang, scl, child, sibling).

Gardées en `near` (2) :

| Adresse | Fonction | Écart | Formes essayées |
|---|---|---|---|
| 8C0D1594 | `load_assets` | délai d'un `bra` (puis décalage du réservoir) | `for`/`while`, `t + i`, pointeur en tête, `i = 0` déplacé ; `permute.py` 3 000 essais |
| 8C0D30A0 | `state_launch_punches` | 15 octets (r8 contre r10/r11) | `j` partagé, déclarations dans les deux ordres, aide inline de création (pire) ; `permute.py` 3 000 essais : 14 |

`load_assets` a demandé deux réglages prouvés au passage : table `MotionDef` typée et
`BinModel::motions` en `MotionEntry *` (P8.873), pointeur `NjCnkObject *ob = &a->object`.

## TBoss4Type1 (8C1B3B48-8C1B6B90)

Prouvées (2) : `update_ra_techniques` 8C1B64D8, `update_tenchu_furu` 8C1B67EC.

- Points d'effet `ra_points[2]` +0x484 (indexés par `action_id - 8`) ; effets 8 à 12.
- `if ((*p = TParticleCtrl_create(…)) != 0)` (P8.861) ; `pt` déclaré avant `p`.
- Boucle des 64 frappes : `for (i = 0; i < 64; i++, sp++)` (P8.862).
- Fin par `if (--state_timer < 0) set_action(1);` (aide inline existante).

Non tentées (2) : constructeur 8C1B3BAC (764 octets), `push_players_from_points` 8C1B46CC (696,
pile mal lue par Ghidra). Les 6 `near` de la phase 74 ne sont pas retentées.

## TBoss3VoloptP02 (8C151FAC-8C155A30)

Modèle : `units/TBoss3VoloptP01.cpp` (base TObjEnemyCustom, vtable 8C279E84, 0x52C octets).

Prouvées (34) : `init`, destructeur, `create`, `release_assets`, `run_task`, `dispatch_phase`,
`render`, `net_request_phase_2/9/10/11/12`, états `return_to_idle`, `flinch`, `idle`, `appear`,
`death`, `spawn_death_particles`, `cage_player`, `reset_colors`, `collect_players_behind`,
`find_player_most_behind`, `push_players_away`, `destroy_target_effects`,
`create_target_effects`, `collect_players_in_front`, `count_parts_at_zero`,
`take_physical_damage`, `receive_attack`, `volopt_phase2_send_actions_6x85`,
`volopt_phase2_recv_actions_6x85`, `create_aux_objects`, `release_aux_objects`, `send_part_hp`.

Formes réglées :

- Membres : cibles derrière +0x3A8 (4 `short`, compte +0x3B0), devant +0x3B8 (compte, ids
  +0x3BA, points +0x3C4), origine laser +0x3F4, effets de cible +0x400, secousse +0x488, sous-état
  sauvé +0x48C, particules +0x490/+0x494, pulsation +0x498 (angle) / +0x49C (vitesse, `long`) /
  +0x4A0 (couleur), fondu +0x4AC, PV des parties +0x4C8 et max +0x4D0, points auxiliaires +0x4E4,
  objets auxiliaires +0x514, rayon +0x524.
- `request_phase(p)` inline partagé par les demandes 9 à 12 (forme de P01).
- `dispatch_phase` : `case 7` après `case 11` (P8.867).
- `state_flinch` : `phase = requested_phase = prev_phase;` ; `init` : `t[0] = t[1] = t[2] = 0;`
  (P8.860).
- `find_player_most_behind` : macro `ABS` (P8.864), retour et identifiant `unsigned short` (P8.865).
- Sortie de boucle `!(e->id < 0x1000)` (P8.866).
- `send_part_hp` : `for (long j …)` pour la seconde boucle (P8.863), `x > 0 ? x : 0`.
- `send_actions_6x85` : paquet de 0x14 octets, `range`/`base` lus avant `rand`, tirage en locale
  (P8.869).
- `cage_player` : paramètre `unsigned short` du constructeur de la cage (P8.872).

Non tentées (7, grandes) : `load_assets` 8C15231C (628), `state_pillar_attack` 8C152DB4 (1 158),
`state_cage_attack` 8C15345C (1 348), `state_rear_attack` 8C153BAC (634), `state_regenerate`
8C153EEC (702), `sub6x18_handler` 8C154AB8 (636), `state_pillar_spiral` 8C155308 (1 144).

## tools/permute.py

| Adresse | Résultat |
|---|---|
| 8C0D30A0 `state_launch_punches` | 15 → 14 octets, 3 000 essais (variante `_t123` non naturelle) |
| 8C0D1594 `load_assets` | aucun gain (score faussé par le décalage du réservoir), 3 000 essais |

## Points à vérifier

- `TObjEneRe7BeruraPunch::launch_to` reçoit un troisième argument (`&target_pos`, +0x3B0) dans
  `state_launch_punches` (r7 = this + 0x3B0) ; sa définition prouvée n'a que deux paramètres.
- Le bloc `TObjEneRe7Berura_state_launch_punches_data_8C31294C` (globals.csv) est en réalité
  `berura_motions[3].speed` et `[4].speed` (8C312914 + 0x38 / + 0x48).
- `@sym` nouveaux ou en désaccord avec `globals.csv` : `berura_bml` 8C312904, `berura_strings`
  8C3129B4, `berura_node_offset` 8C480760 (`TObjEneRe7Berura_load_assets_data_8C480760`),
  `berura_punch_plist_a/b` 8C480860/64 (dans `berura_punch_work`), `berura_render_shadow_size`
  8C31299C, `berura_motion_defs` 8C312914 (alias typé de `berura_motions`) ;
  `df2_bringer_view_online_r/dist` 8C2900F4/F8 servent aussi à Berura (globals.csv :
  `TObjEneRe7Berura_render_data_8C2900F4`, f32[6]) : nom commun à donner.
- `TBoss3VoloptP02_state_cage_attack_data_8C3219C4` est un `long` (vitesse de pulsation), pas un
  `f32`. `TObjEnemyCustom::take_physical_damage` / `receive_attack` (8C0477B8 / 8C047E80) sont
  nommés `TObjEnemy::…` ailleurs. `vt8C27BE3C` est alloué sur 0x2C octets ici (0x28 dans son unité).
- TBoss4Type1 : paramètres de mouvement 54, niveaux Foie +0x18 et Barta +0x1C.

## Auto-contrôle (graine 2026)

20 fonctions tirées parmi les 42 nouvelles ou `near` du lot, relues contre `mw_compare.py` et
`symbols/functions.csv` : 20/20 en MATCH et de nom cohérent (8C1528EC, 8C154740, 8C15510C,
8C155970, 8C152674, 8C152CA8, 8C154848, 8C1550E4, 8C154EA0, 8C155A30, 8C0D2158, 8C152624,
8C0D3584, 8C0D40C4, 8C152ADC, 8C155174, 8C1551EC, 8C154ED0, 8C1547C8, 8C152D60).
