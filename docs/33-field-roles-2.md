# 33 — Rôles des champs, suite (phase 8, chantier US3)

_2026-10-16. Tâche T006 de `specs/007-reading-at-scale/tasks.md` (US3, R3, SC-003)._

Suite de [26](26-field-roles.md) : même méthode (lecture des accès dans l'export Ghidra, puis
fusion comme source `analysis`), appliquée à l'export de la phase 7, beaucoup plus lisible
(prototypes typés, 1 296 fonctions nommées par lecture, `this` typé dans 6 057 méthodes).

| Fichier | Rôle | Écrit |
|---|---|---|
| `symbols/analysis-fields.csv` | 186 → **594** lignes, provenance `analysis` | à la main (lecture du code), assemblé par `build/p8-us4/mk.py` |
| `tools/class_layouts.py` | un type entier `u32`/`s32` proposé par `analysis` remplace `f32` (champ de bits copié par `fmov.s`) | modifié (5 lignes) |
| `symbols/field-names.csv`, `class-fields.csv`, `types/classes.h` | régénérés, format inchangé | **générés** |

`tools/field_names.py` n'a pas eu besoin de correction : les deux défauts de point fixe de la
phase 7 (alias, classes résolues par vtable, noms concurrents) suffisent pour les 408 nouveaux
noms (vérifié au § 5).

## Résultat

| Mesure | Avant (HEAD ddb29a8) | Après |
|---|---|---|
| champs nommés (`field-names.csv`) | 558 | **966** (+408) |
| dont provenance `analysis` | 186 | **594** |
| noms d'autres sources perdus ou changés | — | **0** |
| `class_layouts.py` : noms appliqués / refusés | 558 / 0 | **966 / 0** |
| types précisés par les noms | — | 173 (`u32` → `f32` des positions copiées en entier, `u32` → `void *` des modèles, `f32` → `u32` de `TWindowBase.window_flags`) |
| `class_layouts.py --check` | 0 erreur | **0 erreur** (75 869 assertions gcc) |
| `check_types.py`, `data_tables.py --check`, `check_globals.py` | OK | **OK** |
| accès de l'export qui deviennent un nom (estimation, `rank.py`) | — | **3 660** accès dans 1 080 fonctions |

SC-003 : **+408 champs nommés (objectif +300), 966 au total (objectif 850)**.

## 1. Méthode

Outils (non versionnés) dans `build/p8-us4/`, repris de `build/p6-us3/` :

- `rank.py` : classement des 6 116 champs encore anonymes par nombre d'accès (même parseur et
  même résolution des classes que `field_names.py`) ; `pat.py` / `show.py` : motifs d'accès ;
  `dv.py` : valeurs dans les 23 dumps ; `fn.sh` / `body.sh` : une fonction de l'export ;
  `vt.py` : créneaux d'une vtable (indice Ghidra `vtable[k]` = mot k depuis l'adresse de la vtable).
- `sdkctx.py`, `gen.py`, `gen2.py` : **arguments des fonctions Ninja/Katana dont le rôle est fixé
  par le SDK**. Pour chaque champ anonyme passé directement (`this->f_XXXX`) à
  `njTranslateEx(&v)`, `njRotateX/Y/Z(0, a)`, `njScaleEx(&v)`, `njSetConstantMaterial(&argb)`,
  `njSetTexture(tl)`, `njCnk*DrawObject/Model(obj)`, `njCnk*DrawMotion(obj, mot, frame)`,
  `snd_play_se(id, &pos)` ou `njSetQuadTexture(tex, a << 24 | 0xFFFFFF)`, un nom est proposé
  (`pos_x/y/z`, `angle_x`, `scale_x/y/z`, `color_a/r/g/b`, `texlist`, `model`, `motion`, `alpha`),
  seulement si les composantes voisines sont libres et de largeur 4. Les propositions dont le nom
  existe déjà dans la chaîne (ancêtres ou descendants) sont soit renommées par rôle après lecture
  (§ 3), soit abandonnées. Chaque ligne cite l'appel et la fonction.
- Lecture directe pour les classes les plus instanciées (fenêtres, base des entités, ennemis,
  joueur, objets) : constructeurs, accesseurs nommés par les lecteurs de la phase 7, et
  **structures newserv** recopiées en boucle (que `handler-flow` ne voit pas : il ne suit que les
  copies membre à membre).
- `mk.py` assemble `dec0.csv` (les 186 lignes de la phase 6, inchangées) et `dec1..3.csv` en
  `symbols/analysis-fields.csv` trié, en signalant doublons de décalage et de nom.

Règles inchangées : pas de nom vague (`state`, `flags`, `timer`, `value`…) ; nom unique le long
de chaque chaîne de classes (ancêtres et descendants, vérifié par `class_layouts.py`) ; largeur
compatible ; `probable` par défaut ; la note cite fonctions et adresses. Clé de classe : nom
actuel, ou `vt8CXXXXXX` pour une classe anonyme (résolue par vtable si elle reçoit un nom).

## 2. Familles lues dans le code (73 champs)

**Fenêtres `TWindowBase`** (59 classes dérivées) : `priority` +0x20 (`TWindowBase_set_priority`),
`part_count` +0x2C et `parts` +0x30 (conteneur `{nombre; tableau}` de `window_parts_create`),
`window_flags` +0x34 (bits 1 ouverte, 2 animation, 4 ouverture, 0x20 muette ; typé `u32`, voir § 4),
rectangle cible `target_x/y/width/height` +0x38..+0x44 et rectangle courant
`rect_x/y/width/height` +0x48..+0x54 (`TWindowBase_animate_rect` interpole l'un vers l'autre en
`rect_anim_frames` +0x58 images ; dumps : 456/324/176/133 pour la palette d'actions, 650 pendant
l'animation), `depth` +0x5C (`TWindowBase_assign_depth` : −1,3 puis −0,3 par fenêtre),
`open_frames` +0x64 (≥ 7,5 : ouverture terminée).

**Base des entités** `vt8C26C7FC` / `vt8C26D6EC` : `effect_pos_x/y/z` +0x78 (renvoyé par le
créneau virtuel 10 `vt8C26C7FC_v10` et passé à `TParticleCtrl_create` ; `center` pour les
ennemis, `pos` pour les portes — impasse de la phase 6 résolue), `collision_spheres` +0xDC et
`collision_sphere_count` +0xE0 (tableau de sphères de 0x2C octets, `entity_alloc_collision_spheres`).
**Objets de carte** `vt8C2735A0` (72 classes) : `cull_distance` +0xF8 (800) et `cull_radius`
+0xFC (30), arguments du test de visibilité `vt8C26C7FC_v12` appelé par `vt8C2735A0_render`.

**Ennemis `TObjEnemy`** : arbre de groupe `group_parent/prev/next/child` +0x35C..+0x368
(détachement par 8C012630), `variant_params` +0x36C (ligne d'une table statique choisie par
`variant`). **Base joueurs/ennemis `vt8C26D23C`** : les quatre premiers `StatusEffectState` de
newserv (`permanent_/temporary_/attack_/defense_status_type/multiplier/frames` +0x2C0..+0x2EC,
recopiés en bloc par le constructeur de 6x70 8C026B18 ; `attack_status_multiplier` module
`cur_atp`, `defense_status_multiplier` `cur_dfp`), `bonus_hp/tp_from_materials` +0x19C/+0x19E,
pointeurs de paramètres de combat `bp_attack` +0x33C et `bp_resist` +0x340
(`TObjEnemy_set_battle_params` ; `AttackData`/`ResistData` de newserv), `base_atp_range` /
`cur_atp_range` +0x1A4/+0x1AC (max_atp − min_atp), résistances `efr/eic/eth/elt/edk`
+0x1CA..+0x1D2. **`TObjPlayer`** : `hold_expiration_frames` +0x6B0, `hold_x/z` +0x6BC/+0x6C0
(`PlayerHoldState`), `telepipe_owner_client_id/floor/room_id/pos_x/y/z/angle_y` +0x7B8..+0x7CC
(`TelepipeState`, même constructeur de 6x70).

**Objets `TItem`** (177 classes) : `owner_id` +0xE6 (`get_player_by_id`), octets
`item_data1_0/1/2` +0x134/+0x136/+0x138 (`ItemData.data1[0..2]` recopiés par le ctor) et
`encoded_item_code` +0x130 (ces trois octets combinés puis chiffrés par l'adresse du champ,
`TItem_init`). **`TParticleCtrl`** : `entry`, `particle_flags`, `emit_delay`, `emit_count`,
`pos_x/y/z` (`TParticleCtrl_set_position`), `angle_x/y/z` (`set_rotation`).

## 3. Familles tirées des appels du SDK (335 champs)

| Famille | Champs | Exemples |
|---|---|---|
| couleur `NJS_ARGB` (`njSetConstantMaterial`) | 120 (30 classes × a/r/g/b) | portes et clés de carte (`TODoorCave01..`, `TOKey*`), photons (`TPhoton*`), `TSlicerHistory`, `TObjBoss1Rock` |
| positions (`njTranslateEx`, `snd_play_se`) | 72 | effets (`TEneEffHamon`, `TObjBoss2Dust`, `vt8C27824C..`), `TAdRicoRing`, `TSlicerHistory` |
| pièces mobiles des armes (méthode 57) | 68 | `part_angle_x/y/z` (`TItemWpnRay`, `TItemWpnDoubleCanon`…), `part_scale_x/y/z` (éventails, parapluies, `TItemWpnHarisen`), `part_pos_x/y/z` (`TItemWpnYasu*`) |
| modèles, textures, mouvements | 34 | `model`, `texlist`, `motion` des petites classes ; `anim_model`/`anim_motion` (second modèle animé des téléporteurs et barrières : `TObjAreaWarp*`, `TObjLazerFence*`, `TObjWarpBoss`, `TOBind`) |
| angles | 25 | `TSlicerHistory`, `vt8C271234`, `vt8C27BAB8`… |
| `spin_angle` | 11 | angle incrémenté d'une constante à chaque image puis passé à `njRotateY` (`TOMine` +0x666, `TOHealGeneral`, capteurs, clés, `TItemShootFast`) |
| `alpha`, échelle | 10 | `njSetQuadTexture(tex, a << 24 \| 0xFFFFFF)` |

## 4. Correction d'outil

`class_layouts.py` (fusion des noms) n'acceptait de remplacer un type `f32` que par un pointeur
proposé par `analysis`. `TWindowBase+0x34` est copié par `fmov.s` (d'où `f32`) mais tous ses accès
sont `(uint)f & masque` : un type `u32`/`s32` proposé par `analysis` remplace désormais `f32`
(un seul cas, `window_flags`). Format de `classes.h` inchangé (le chantier US4 le lit).

## 5. Impasses

- **Noms déjà pris dans la chaîne** : 183 propositions du SDK portaient un nom existant
  (`pos_x`, `angle_y`, `model`, `texlist`… des ancêtres `vt8C26C7FC`). Gardées seulement quand un
  rôle distinct est lisible (`part_*`, `spin_angle`, `anim_model`) ; abandonnées sinon :
  positions propres de `TObjDFDemo*`, `TBoss4Type3`, `TOSoulDF`, `TObjContainerIdo`,
  `TObjEneDarkGunner` (doublons de `pos` comme en phase 6), modèles multiples de
  `TObjGoalWarpAncient`, `TObjMapWarpAncient`, `TPhotonRainbow` (il aurait fallu `model2`).
- **Rôle non sûr** : `TObjEnemy`+0x356/+0x358 (compte à rebours et rechargement), `TObjMotion`+0xE8
  (drapeaux), `vt8C26E5CC`+0x1E0..+0x1E3 (octets par arme), +0x1FC (drapeaux d'arme), +0x230
  (rappel d'effet), `TShopWindowBase`+0x24 (état d'une machine à états), `TParticleCtrl`+0x44..+0x4C
  (1,3/1,3/1,8 pour Ra Barta : échelle probable, non prouvée), `TCameraCtrl` (export illisible :
  paires de flottants du mode double précision), cinquième `StatusEffectState` +0x2F0 (inconnu
  chez newserv), `TBoss2DeRolLe` et `TObjEneDD_ST` (beaucoup d'accès, peu de fonctions).
- Trois mots de `TObjPlayer` sans nom newserv (`unknown_a6` +0x7B0, `unknown_a4` du télépipe
  +0x7D0, `PlayerHoldState.unknown_a2/a3`) : laissés.

## 6. Vérifications et auto-contrôle

```text
python3 tools/field_names.py && python3 tools/class_layouts.py     # x3
  field-names 1603ba15..  classes.h 6db05a55..  class-fields 015ae1c0..   (identiques aux 3 tours)
python3 tools/class_layouts.py --check   -> 75 869 assertions, 0 erreur ; redefinitions 0 erreur
python3 tools/check_types.py             -> OK (0 erreurs)
python3 -I tools/data_tables.py --check  -> OK ; python3 tools/check_globals.py -> OK
```

**Indépendance vis-à-vis de l'export** (leçon de la phase 7) : `build/p8-us4/rename_export.py`
copie `build/decomp` et y remplace, dans chaque méthode dont `this` est typé, `this->f_XXXX` par
le nouveau nom (3 477 accès dans 964 fonctions) ; `field_names.py --decomp <copie> --out
build/p8-us4/fn-named.csv` donne un fichier **identique à l'octet** à `symbols/field-names.csv`.

**Auto-contrôle** (20 nouveaux noms tirés au hasard, graine 8) : 20/20 fondés sur un appel ou une
copie visible. Noms les plus fragiles, à relire en priorité :

- `effect_pos_x/y/z` (vt8C26C7FC+0x78) : rôle déduit des appelants du créneau 10 (création de
  particules) et des valeurs écrites ; pourrait être un point de visée plus général ;
- `cull_distance` / `cull_radius` (vt8C2735A0+0xF8/+0xFC) : export du test de visibilité très
  bruité (paires de flottants) ;
- `variant_params` (TObjEnemy+0x36C), `group_parent/prev/next/child` (sens parent/fils déduit
  du seul 8C012630) ;
- `permanent_status_*` / `temporary_status_*` : ordre des cinq emplacements pris de newserv
  (copie en bloc vers 6x70), mais l'usage observé (paralysie dans le premier, gel dans le second)
  ne correspond pas à l'intuition « permanent/temporaire » ;
- `item_data1_0/1/2` et `encoded_item_code` (TItem) ;
- `emit_delay` / `emit_count` (TParticleCtrl) ;
- `anim_model` / `anim_motion` et `spin_angle` : nommés par la forme du dessin, pas par l'objet
  représenté ;
- `pos_x/y/z` issus de `snd_play_se(id, &v)` seuls (`vt8C271468`, `vt8C27B620`) : position du son,
  qui est aussi celle de l'effet dans les cas lus.

## Commandes

```bash
python3 build/p8-us4/rank.py                      # classement (build/p8-us4/rank.txt, access.pkl)
python3 build/p8-us4/pat.py "Classe+0xOFF;..." 10 # motifs d'accès
python3 build/p8-us4/sdkctx.py; python3 build/p8-us4/gen.py; python3 build/p8-us4/gen2.py   # famille SDK -> dec2.csv
python3 build/p8-us4/mk.py                        # dec*.csv -> symbols/analysis-fields.csv
python3 tools/field_names.py --stats && python3 tools/class_layouts.py && python3 tools/class_layouts.py --check
python3 build/p8-us4/rename_export.py && python3 tools/field_names.py --decomp build/p8-us4/decomp-named --out build/p8-us4/fn-named.csv
```

(`build/p8-us4/` n'est pas versionné ; `analysis-fields.csv` est la source de vérité.)
