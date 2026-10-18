# 68 — Rôles des champs, suite (phase 15, chantier US2)

_2026-10-18. Chantier US2 de `specs/014-islands-fields-feedback/` (SC-002). Copie Ghidra réservée :
`build/ghidra-p15-2` (non utilisée : tout le travail se fait sur l'export versionné et le
désassemblage)._

Suite de [26](26-field-roles.md), [33](33-field-roles-2.md), [38](38-field-roles-3.md),
[44](44-field-roles-4.md) et [54](54-field-roles-5.md). Même méthode : lecture du code, fusion
comme source `analysis`, clé de classe = nom de l'export ou `vt8CXXXXXX`, résolution par vtable.
L'export de la phase 14 (convention FPSCR, [62](62-fpscr-render.md)) rend la plupart des accès
lisibles ; il reste des branches dédoublées dans quelques grosses fonctions
(`TParticleCtrl_run_task`, états de De Rol Le), laissées de côté quand le rôle n'était pas net.

| Fichier | Rôle | Écrit |
|---|---|---|
| `symbols/analysis-fields.csv` | 1 930 → **2 453** lignes (+523) | à la main, assemblé par `build/p15-us2/mk.py` |
| `symbols/field-names.csv`, `class-fields.csv`, `types/classes.h` | régénérés, format inchangé | **générés** |
| `tools/field_names.py`, `tools/class_layouts.py` | inchangés | — |
| `docs/45-codegen-patterns.md` | P2.14 : un second cas observé (8C08AECC) | à la main |

## Résultat

| Mesure | Avant (début du chantier) | Après |
|---|---|---|
| champs nommés (`field-names.csv`) | 2 332 | **2 855** (+523) |
| dont nouveaux champs de provenance `analysis` | — | **+523** |
| noms `pointee-type` remplacés | — | 0 (une ligne retirée, § 4) |
| classes touchées | — | 170 |
| noms perdus | — | **0** (ensembles avant / après : 2 332 clés toutes présentes, aucune renommée) |
| `class-fields.csv` | 6 976 champs ; 2 345 nommés | 6 976 champs ; **2 868** nommés |
| `class_layouts.py --check` | 0 erreur | **0 erreur** (75 289 assertions gcc ; redéfinitions 0 erreur) |
| noms refusés par `class_layouts.py` | 0 | **0** |
| conflits signalés par `field_names.py` | 165 | 166 (le nouveau : l'accesseur propose `state` pour `TODecorBase`+0xE4, retenu `decor_state`, même sens) |

SC-002 : **+523 champs (objectif ≥ 400)** ; auto-contrôle **18/20 conformes, 2 imprécis
corrigés** (§ 6) ; point fixe au premier tour ; indépendance vérifiée (§ 5).

## 1. Méthode

Outils non versionnés dans `build/p15-us2/`, repris de `build/p12-fields/` (chemins changés) :
`rank.py`, `clsx.py`, `pat.py`, `body.sh`, `combo.py`, `notescan3.py`, `getters.py`,
`counters.py`, `idscan.py`, `drawscan.py`, `argall.py`, `accessor.py`, `chk.py`, `mk.py`,
`rename_export.py`. Deux ajouts :

- `add.py` : saisie rapide `Classe|décalage|nom|note` vers un lot `decN.csv` ;
- un balayage des **triplets incomplets** (champ `*_x` nommé, `+4` / `+8` anonymes), écrit dans
  `triples.txt` ; chaque complément a été relu (§ 2).

Règles inchangées (docs 26 à 54) : pas de nom vague seul, nom unique le long des ancêtres et des
descendants (`chk.py`), largeur compatible, `probable`, note citant fonctions et adresses. Une
note de lecteur n'est reprise qu'après lecture des accès ; trois notes ont été contredites (§ 4).

## 2. Familles et part mécanique

| Source | Lignes | Exemples |
|---|---:|---|
| lecture des classes prioritaires (phases 11 à 14) | 129 | `TParticle` (position, vitesse, `life_step`, `fade_in_rate`, `spin_angle`, `color`), `TParticleCtrl` (`emit_accum`, `size_scale_x/y`, `particle_parent`), `TParticleOrbit`, `TTec*Eff` (Deband, Sifta, Jelin, Zarua, Grants, GiFoie, Zonde), sphères de `TTecTargetPointBase` / `TTecProjectileBase`, `TScreenFade*` (`alpha`, `fade_mode`, `on_done`), `TItemTimer` (`frames_left`, `callback`, `callback_target`), `TOQuestTriggerBase` (`activation_mode`, `active`, `quest_label`), `TCameraModeDemo` |
| notes des lecteurs relues dans le code | 325 | Dark Falz (`state_timer`, `turn_weight`, `facing_angle`, `move_duration`, mains de Type3), Zako (`move_velocity_*`, `move_speed`), De Rol Le (`swim_motion`, `sink_motion`, `shell_resistance`), Dragon (`body_center_*`, `se_pos_*`, `attack_collider`), loups (`leader_id`, `pack_center_*`, `pack_flags`), fenêtres et clavier (`input_flags`, `conversion_segments`, `remaining_capacity`, `page`), création de personnage (`TObjCMMainMenu`, `TObjCMCamera`), portes, interrupteurs, `TObjMotion.motion_ctrl_flags` |
| compteurs d'images (`run_task` += 1, constructeur = 0) | 15 | `frame_count` de `TDelayedSe`, `TLightFlash`, `TPhotonPilla`, `TRadPtcl`… |
| compléments de triplets | 41 | `TODragonfly.destination_y/z`, `TObjEneDubLaser.head_y/z`, `TItemMagSub.follow_pos_y/z` |
| identifiants et listes de cibles | 13 | `TTecRaFoie.targets`, `TObjHotEyeLine.hit_targets`, `vt8C27144C.owner_id`, `TObjEneNanoDragoBeam.owner_id` |

| Nature de l'indice | Lignes |
|---|---:|
| lu dans le code : automates, comparaisons, vecteurs, notes relues | ~440 (84 %) |
| part mécanique : compteurs, compléments de triplets, listes d'identifiants | ~83 (16 %) |

Les compléments de triplets ne sont retenus que si le `+4` / `+8` est écrit avec le `x` (copie de
`pos_y`, troisième mot d'un vecteur, remise à zéro groupée). Écartés : `TBoss1Dragon`+0x6BC
(compteur), `TFontSmallTask`+0x28 (échelle), `TObjPlayer`+0x6C4 (u16), `TObjEneDD_ST`+0x3C0
(lu par d'autres classes), angles `z` sans écriture lisible. Deux faux triplets ont été nommés à
part : `TItemWpnWindCane` / `TItemWpnOnWindCane`+0x238 est la **vitesse** de rotation
(`angle16_add_wrap(&part_angle_x, f_0238)`), pas un angle `y` ; `TBoss2Tentacle`+0x128 / +0x12C
sont `swing_speed` / `swing_phase`.

## 3. Lectures notables

- **`TParticle`** (8C0AB720, 8C0A99BC, 8C0AA3C8, 8C0AA020) : la description de particule (+0x24)
  fournit frottement (+0x50), gravité (+0x54), durée de fondu (+0x58 / +0x5C, inversées dans
  +0x54 / +0x58 de l'objet). La couleur +0x84 est recalculée à chaque image (`alpha; r; g; b`
  × 254) à partir de `life_progress`.
- **`TScreenFadeCtrl`** (8C0C50EC) : mode 1 = vers 0 par pas de 8, 2 = vers 255, 3 = vers 128
  par pas de 1 ; le rappel +0x2C est appelé en fin de fondu. Même rappel en +0x28 dans
  `TScreenFadeIn/Out/Half` (la preuve `tests/mwshc/units/vt8C271CD0.cpp` l'appelle `done`).
- **`TTecDebandEff` / `TTecSiftaEff`** (8C0B0994, 8C0BADC8) : deux points ; le premier (+0x28)
  reçoit les particules de charge, le second (+0x34) l'éclat final ; +0x24 est le niveau d'effet
  (0..2) qui choisit la durée (0x11 / 0x14 / 0x15) et la liste 8C290850 / 8C290CA8.
- **`TObjEneBm5Wolf`**+0x41C / +0x420 (8C0623C8) : +0x420 rejoint +0x41C par pas de 0,05 ; c'est
  donc la vitesse courante et la vitesse visée. La note de lecteur « +0x420 id du chef » est
  fausse (le chef est +0x3FC).
- **`TeneFakeTecThunderEff`**+0x2C (8C08AE88) : reçoit le point d'arrivée **puis**
  `fin − début` par `njSubVector` dont Ghidra omet le premier argument (P2.14, second cas versé
  dans [45]). D'où `bolt_vec_x`, pas `end_x`.

## 4. Impasses

- **Triplet `TObjAction` +0x2F0..+0x2F8** : la fonction s'appelle maintenant
  `TObjAction_update_paralysis` (8C045A00) ; le triplet ne décompte que pour les ennemis
  (id ≥ 0x1000) sous `game_flags & 0x4000`. L'effet reste incertain : laissé (voir [54]).
- **`TObjAction` +0x134..+0x154** : remis à 0.0 par `TObjAction_reset` ; les notes qui citent
  ces décalages parlent d'entrées de vtable. Laissés.
- **Notes contredites par les accès** : `TWindowMenu`+0x84 (« curseur », mais le curseur est
  +0x88 ; +0x84 est autre chose) ; `TWindowDD`+0x68 / +0x6C (« sélecteur », mais
  `TWindowDD_open_list` les traite comme des `TWindowDD_WS_String *`) ;
  `TObjEneBm3FlyNest`+0x3B0 (« intervalle », mais `update_spawn_request` le lit comme un total) ;
  `TItemEffCane`+0x28 (arme ou cible selon la fonction de création).
- **Restés ambigus** : `TAdRicoRing` +0x20..+0x2C et `TAdTitle` +0x94 / +0x98 (déjà en [54]) ;
  `TBoss2DeRolLe` +0x69C / +0x6BC (progression et profondeur de nage, branches FPSCR) ;
  `TNpcPlayer` +0x98..+0xE8 (vecteurs de navigation, structure imbriquée) ; `TAdGuildCardLoad`
  +0x418..+0x420 (sens des octets 0x3204..0x3207 inconnu) ; `TItemWeapon` +0x200 / +0x204 ;
  `TTecProjectileBase`+0x114 et `TTecTargetPointBase`+0xD4 (indice de partie touchée ?).
- **Paires symétriques** : `TObjEnePanBARA` +0x3A0 / +0x3A4, `TItemEffShield` +0x2C / +0x30
  (deux compteurs), `TObjFogCollisionPoison` +0xA4 / +0xA8, `TObjBoss2Tunnel` +0xBC / +0xC0.
- **Nom pris** : `TObjEneSaver` +0x3B0 / +0x3B4 complèteraient `effect_pos_x` (+0x3AC), mais
  `effect_pos_y/z` appartiennent à `TObjBase` (+0x7C / +0x80). Laissés.
- **Union** : `TScreenFade`+0x24 (couleur dont l'octet +0x27 est l'alpha) reste `union`.
- **Nom de type gardé** : `TTecRestaEff`+0x2C reste `player` (`pointee-type`) ; la ligne
  `target` a été retirée (même objet).

## 5. Vérifications

```text
python3 build/p15-us2/chk.py                 # rows 523 bad 0
python3 build/p15-us2/mk.py                  # 2453 lignes
cp build/p15-us2/field-names.before.csv symbols/field-names.csv   # départ = début du chantier
python3 tools/field_names.py && python3 tools/class_layouts.py   # x3
  field-names ee3bb9a7  class-fields 8f6a8f63  classes.h 1b8f7529  (identiques aux 3 tours)
python3 tools/class_layouts.py --check       # 75 289 assertions, 0 erreur ; redéfinitions 0
python3 tools/check_types.py                 # OK (0 erreur)
```

**Indépendance vis-à-vis de l'export** : `rename_export.py` copie `build/decomp` et y remplace,
dans chaque méthode à `this` typé, `this->f_XXXX` par le nom nouveau (523 noms, 5 512 accès dans
1 376 fonctions) ; `field_names.py --decomp build/p15-us2/decomp-named` donne un fichier
**identique à l'octet** à `symbols/field-names.csv` (md5 ee3bb9a7…).

**Aucun champ perdu** : les 2 332 clés de départ sont toutes présentes avec le même nom ; les
523 lignes nouvelles sont toutes appliquées en provenance `analysis` ; `class-fields.csv` garde
ses 6 976 champs et ses 2 345 noms de départ.

## 6. Auto-contrôle

20 lignes nouvelles tirées par `random.seed(2026); random.sample(lignes, 20)` sur les lots
`dec1..dec3`, relues contre l'export et, pour l'éclair, le désassemblage : **18/20 conformes,
2 imprécis corrigés** (nom changé, champ bien identifié).

| Classe | Champ | Verdict |
|---|---|---|
| `TTecZaruaEff` +0x28 | `pos_x` | ✔ 8C0BB2D4 : `TParticleCtrl_spawn_once_flags(&f_0028, 0x2B, 0x10)` |
| `TObjEneBm5Wolf` +0x41C | `run_speed` → **`target_speed`** | ✎ 8C0623C8 : +0x420 rejoint +0x41C par pas de 0,05 ; ajouté `current_speed` (+0x420) |
| `TObjEneNanoDragoBeam` +0x120 | `ground_point_x` | ✔ 8C0C7064 : copie de la tête puis `snap_point_to_floor_below(&f_0120)` |
| `TTecSiftaEff` +0x20 | `frame_count` | ✔ 8C0BADC8 : seuils 0x11 / 0x14 / 0x15 selon +0x24 |
| `TEffFreeze` +0x354 | `target_scale` | ✔ 8C178B10 : `scale_x` += 0,1 jusqu'à `f_0354` puis état 1 |
| `TWindowKeyBoardBase` +0xA4 | `conversion_segments` | ✔ 8C1E1938 : `pcVar4 = f_00A4` puis comparaison au segment courant +0xA8 |
| `TObjEneSlimeOne` +0x394 | `home_pos_y` | ✔ 8C0FB048 : `f_0394 = pos_y` entre `home_pos_x` et `home_pos_z` |
| `TeneFakeTecThunderEff` +0x33C | `start_point` | ✔ 8C08AE88 : trois mots copiés en +0x20..+0x28 (a fait corriger +0x2C, § 3) |
| `TMainCursor` +0x24 | `cursor_flags` | ✔ 8C0DAE20 : `(f_0024 & 4) == 0` |
| `TParticle` +0x28 | `spawn_flags` | ✔ 8C0AA020 : bits 4 / 8 / 0x10 ; 8C0AA3C8 : bit 2 |
| `TScreenFadeCtrl` +0x2C | `on_done` | ✔ 8C0C50EC : `(*f_002C)()` dans les trois modes |
| `TTecSiftaEff` +0x40 | `owner_id` | ✔ 8C0BADC8 : `TParticleCtrl_set_owner_id(p, f_0040)` |
| `TObjCityAirCar_Car` +0x94 | `path_pos` | ✔ 8C1C18FC : `f_0094 += f_0098` ; fenêtres 15,5..35,5 |
| `TTecDebandEff` +0x30 | `charge_pos_z` | ✔ 8C0B08EC : `f_0030 = p[2]` |
| `TItemReverseTechPart2` +0x154 | `frame_count` | ✔ 8C2689AC : `+= 1` et `_l_mods(f_0154, 0x168)` |
| `TParticle` +0x48 | `velocity_z` | ✔ 8C0AA3C8 : `f_0048 *= entrée+0x50` avec `f_0040` |
| `TObjEneBm3Fly` +0x444 | `fly_flags` | ✔ 8C057794 / 8C057184 : bits 1 et 2 |
| `TCameraModePlayer` +0x70 | `look_offset_x` → **`eye_offset_x`** | ✎ 8C0A6B00 : le point tourné s'ajoute à la position du joueur dans `eye_x..z` |
| `TPlayerBattleCtrl` +0x270 | `ready_state` | ✔ 8C24FD74 : `= 2` puis `return f_0270 == 2` ; 8C24FD9C : `= 0` |
| `TOKurage` +0x138 | `state` | ✔ 8C123FCC = 0 ; 8C1240E4 = 4 ; 8C124110 = 3 |

**Noms fragiles**, à relire en priorité :

- `TObjEnemyCustom.custom_flags` (+0x3A4, 163 accès) et `state_timer` (+0x3A0) : partagés par
  Dark Gunner, Nano Dragon, Vol Opt, Bal Claw ; chaque classe y range ses propres bits ;
- `TODecorBase.decor_state` (+0xE4, 107 accès, 72 descendants) : état de l'automate de chaque
  décor, valeurs propres à chaque classe ;
- `TShopWindowBase.window_state` (+0x24, 281 accès) : idem pour les comptoirs ;
- `TObjMotion.motion_ctrl_flags` (+0xE8) : bits 1, 4, 0x10, 0x100, 0x400 de sens différents ;
- `TBoss4Type3.left_hand_slot` / `right_hand_slot` : gauche et droite déduites de l'ordre des
  tables 8C333670 / 8C333664, non vérifiées au rendu ;
- `TCameraModePlayer.behind_offset_*` : point derrière le joueur, peut-être un but de l'œil.

## Commandes

```bash
python3 build/p15-us2/rank.py                     # access.pkl, rank.txt
python3 build/p15-us2/notescan3.py symbols/analysis-names.csv > build/p15-us2/notescan.txt
python3 build/p15-us2/combo.py build/p15-us2/notescan.txt 0 600 > build/p15-us2/combo.txt
python3 build/p15-us2/clsx.py TParticle,TParticleCtrl 4
python3 build/p15-us2/add.py build/p15-us2/dec2.csv < lot.txt
python3 build/p15-us2/chk.py && python3 build/p15-us2/mk.py
python3 tools/field_names.py && python3 tools/class_layouts.py && python3 tools/class_layouts.py --check
rm -rf build/p15-us2/decomp-named && cp -r build/decomp build/p15-us2/decomp-named
python3 build/p15-us2/rename_export.py
python3 tools/field_names.py --decomp build/p15-us2/decomp-named --out build/p15-us2/fn-named.csv
```

(`build/p15-us2/` n'est pas versionné ; `analysis-fields.csv` est la source de vérité.)
