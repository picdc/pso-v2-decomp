# 76 — Rôles des champs, suite (phase 17, chantier US1)

_2026-10-19. Chantier US1 de `specs/016-fields-types-units-states/` (SC-001). Copie Ghidra réservée :
`build/ghidra-p17-1` (non utilisée : tout le travail se fait sur l'export versionné et le
désassemblage)._

Suite de [26](26-field-roles.md), [33](33-field-roles-2.md), [38](38-field-roles-3.md),
[44](44-field-roles-4.md), [54](54-field-roles-5.md) et [68](68-field-roles-6.md). Même méthode :
lecture du code, fusion comme source `analysis`, clé de classe = nom de l'export, résolution par
vtable pour les clés `vt8C…`.

| Fichier | Rôle | Écrit |
|---|---|---|
| `symbols/analysis-fields.csv` | 2 453 → **2 908** lignes (+455 ; 2 lignes corrigées) | à la main, assemblé par `build/p17-us1/mk.py` |
| `symbols/field-names.csv`, `class-fields.csv`, `types/classes.h` | régénérés, format inchangé | **générés** |
| `tools/field_names.py`, `tools/class_layouts.py` | inchangés | — |
| `docs/45-codegen-patterns.md` | P7.8 : piège de nommage, cas 8C14BFE8 | à la main |

## Résultat

| Mesure | Avant | Après |
|---|---|---|
| champs nommés (`field-names.csv`) | 2 856 | **3 303** (+447) |
| lignes `analysis` nouvelles | — | **455** (dont 8 remplacent un nom `pointee-type`) |
| noms changés | — | 10 : 8 `pointee-type` (§ 3), 2 corrections (§ 4) |
| noms perdus | — | **0** (les 2 856 clés de départ sont toutes présentes) |
| `class-fields.csv` | 7 024 champs ; 2 869 nommés | 7 024 champs ; **3 316** nommés (+447) |
| `class_layouts.py --check` | 0 erreur | **0 erreur** (75 383 assertions ; redéfinitions 0) |
| noms refusés par `class_layouts.py` | 0 | **0** |
| `check_types.py` | OK | **OK** |

SC-001 : **+447 champs nommés (objectif ≥ 400)** ; auto-contrôle **19/20 conformes, 1 note
imprécise corrigée** (§ 6) ; point fixe au premier tour ; indépendance vérifiée (§ 5).

## 1. Méthode

Outils non versionnés repris de `build/p15-us2/` dans `build/p17-us1/` (chemins changés) :
`rank.py`, `clsx.py`, `pat.py`, `show.py`, `body.sh`, `add.py`, `chk.py`, `mk.py`,
`rename_export.py`. `dec0.csv` reprend `analysis-fields.csv` de départ ; `dec1.csv` porte le lot.

Règles inchangées : pas de nom vague seul (« étape », « compteur » partagés entre états
refusés), nom unique le long des ancêtres et descendants (`chk.py`), largeur compatible,
confiance `probable`, note citant fonctions et adresses. Un conflit relevé par `chk.py`
(`TObjEneMe3Shinowa` +0x3F8 `base_evp`, pris par `TObjAction` +0x1A6) a été renommé
`saved_evp`.

Choix des classes : mesure par classe des champs accédés anonymes (`rank.py`) ; priorité aux
classes nommées ou typées en phases 15–16 (portes, clés, interrupteurs, caméras, PNJ,
`TObjViewCulled`), puis aux grosses classes pauvres en noms dont les méthodes sont lisibles.

## 2. Classes traitées (53)

| Famille | Lignes | Exemples |
|---|---:|---|
| ennemis | 94 | Canadin (`glow_mode`, motif de clignotement, `beam_target_*`, hauteurs de vol), Bm3Fly (vol ondulé : `heading_*`, `weave_*`, `fly_speed`), loups (listes `wolf_list_node`, `leader_list_node`, `is_pack_leader`), Sorcerer (ancres des Bits, `orbit_angle`), Bringer, Berura, Shinowa, Slime (`crawl_*`, `split_velocity_*`), Pack (`sink_*`), Panarms, Dark Gunner |
| boss | 70 | Dragon (`mouth_*`, `aim_dir_*`, émetteurs du souffle, `particle_ids`), Dark Falz (`beam_*` du balayage, `resta_level`, `radar_color`), De Rol Le (`TBoss2Mine` lancer parabolique, `TBoss2PhotonBullet`, tentacule), tunnel (défilement, `strafe_*`, freinage) |
| effets | 92 | `TObjEneMe1Canadin_EffDischarge` (arc parabolique complet), `TTecRaFoieExplosion`, `TPhotonConcentrate`, `TDeadSpot` (4 sommets `NJS_TEXTURE_VTX`), `TObjEneRe2Flower_Bomb` |
| décors | 91 | `TObjLight` (lumière ponctuelle : rayon, couleurs, directions, mélange), `TOBoss4Rock`, `TOBoss4Bird`, `TOSoulDF` (`NJS_SPRITE`), `TODragonfly`, `TOKurage`, clôtures |
| portes, clés, interrupteurs | 31 | `TODoorBase.lock_mode`, `unlocked_count` / `lock_switch_count`, `TOKey.press_*`, `TOSwitchAttack` / `TOSwitchTimer`, `TObjViewCulled.cull_*` |
| caméra, interface, réseau, PNJ, joueur | 77 | `TCameraPan`, `TStaffRoll` (deux `NJS_QUAD_TEXTURE`), `TLoadingCur`, `TSocket` (blocs de `AT_apiCall`), `TWindowMainMenu`, `TObjPlayer` (`overhead_pos_*`, `blast_target_*`, `sonar_count`) |

Par classe : TDeadSpot 29, TObjLight 25, TOBoss4Bird 21, TStaffRoll 21, TObjEneMe1Canadin 20,
EffDischarge 19, TObjEneBm3Fly 17, TPhotonConcentrate 17, Flower_Bomb 16, TBoss1Dragon 15,
TObjBoss2Tunnel 14, TOSoulDF 14, TLoadingCur 13, puis 40 classes à 12 lignes ou moins.

Indices dominants : structures Ninja reconnues à leur appel (`njDrawSprite3D`,
`njDrawQuadTexture`, `njDrawTexture3DEx`, `njSetConstantMaterial`), boucles de mouvement
(vitesse, gravité, ondulation `sin`), tests de visibilité `vtable[0xD](distance; rayon)`
(nommés `cull_distance` / `cull_radius` comme `vt8C2735A0`).

## 3. Noms `pointee-type` remplacés

`TBoss1Dragon` +0x6A0 / +0x6A8 / +0x6F4 (`tail_effect`, `colli_parts`, `moko_hill`),
`TObjDoorKey` +0x12C et `TObjEneDf2Bringer` +0x48C (`particles`), `TObjEneBm5Wolf` +0x42C
(`attack_colli`), `TObjEneDf2Bringer` +0x460 / +0x468 (`damage_effect`, `laser_effect`). Même
objet, nom de rôle à la place du nom de type.

## 4. Corrections et impasses

### Corrections

- **`TObjBoss2Tunnel` +0x20 / +0x28** : `profile_distance` / `profile_end_distance` venaient des
  fonctions `TObjBoss2Tunnel_profile_*` (8C042EB4, 8C043088), qui reçoivent en fait
  `tunnel + 0x6C` (une structure de profil trapézoïdal), typé `TObjBoss2Tunnel *` par erreur.
  Dans le tunnel, +0x20 est la distance dans le segment (`segment_distance`, modulo 600) et
  +0x28 l'état du défilement (`scroll_state`, `switch` sur 0..4 lu en dénormaux, P7.8).
  Leurs accès comptés pour `TObjBoss2Tunnel` +0x20..+0x28 mêlent donc deux structures.

### Impasses

- **`TMaterialFade*`** : les méthodes prennent `void *` ; aucune disposition de classe n'existe
  dans `class-fields.csv`. Rien à nommer tant que `this` n'est pas typé (US2).
- **Compteurs partagés entre états** : `TObjEneMe1Canadin` +0x48C, `TBoss1Dragon` +0x82C /
  +0x830, `TObjEneBm5Wolf` +0x438..+0x474, `TObjEneDf2Bringer` +0x44C / +0x454 / +0x458 :
  chaque état y range autre chose. Laissés.
- **Calculs dédoublés (FPSCR)** : `TBoss1Dragon` +0x5F8..+0x600, +0x848..+0x860 (états
  d'enfouissement et d'émergence). Laissés.
- **Structures imbriquées** : `TCameraCtrl` +0x40..+0x60 (déjà en [54]), `TWindowMainMenu`
  +0x24..+0x4C (cadre passé à `camera_screen_update_viewport` ; seuls largeur, hauteur et les
  deux pas nommés), `TCameraModeBase` +0x5C..+0x6C.
- **Tableaux de quads** (`TDisplayTest`, 144 champs, une écriture chacun) : laissés, comme en [54].
- **Points de nœuds capturés** : `TObjGrass` +0x390..+0x3B0, `TBoss1Dragon` +0x438..+0x44C
  (rôle de chaque nœud inconnu ; seul `mouth_*` nommé).
- **Paires** : `TObjEnePanarms` +0x400 / +0x404 (Hidoom ou Migium : ordre de création seul
  connu) ; `TOKeyGenericSw` +0x120..+0x12C (écrits, jamais lus).
- **`TObjEneMe1Canadin` +0x3FC**, `TObjEneRe4Sorcerer` +0x42C et autres pointeurs vers des
  tables de fonctions (`(**(code **)(p + 0x10))()`) : type inconnu.

## 5. Vérifications

```text
python3 build/p17-us1/chk.py                 # rows 455 bad 0
python3 build/p17-us1/mk.py                  # 2908 lignes
cp build/p17-us1/field-names.before.csv symbols/field-names.csv   # départ = début du chantier
python3 tools/field_names.py && python3 tools/class_layouts.py   # x3, md5 identiques
python3 tools/class_layouts.py --check       # 75 383 assertions, 0 erreur ; redéfinitions 0
python3 tools/check_types.py                 # OK
```

**Indépendance vis-à-vis de l'export** : `rename_export.py` réécrit, dans une copie de
`build/decomp`, les accès `this->f_XXXX` des méthodes à `this` typé avec les noms nouveaux
(457 noms, 2 052 accès dans 306 fonctions) ; `field_names.py --decomp` sur cette copie donne un
fichier **identique à l'octet** à `symbols/field-names.csv`.

**Aucun champ perdu** : les 2 856 clés de départ sont présentes ; seuls changent les 8 noms
`pointee-type` du § 3 et les 2 corrections du § 4. Conflits signalés par `field_names.py` :
184 (dont aucun nouveau refus dans `class_layouts.py`).

## 6. Auto-contrôle

20 lignes tirées par `random.seed(2026); random.sample(lignes, 20)` sur `dec1.csv`, relues
contre l'export : **19/20 conformes, 1 note imprécise corrigée** (nom juste).

| Classe | Champ | Verdict |
|---|---|---|
| `TOSwitchAttack` +0xAC | `effect_cooldown` | ✔ 8C263E68 : `-= 1` si > 0 ; cas 2 seulement si 0, puis `= 0x3C` |
| `TTecRaFoieExplosion` +0x38 | `scale_x` | ✔ 8C0B87B4 : `njScale(f_0038 * k; …)` |
| `TOBoss4Bird` +0xDC | `bob_rate` | ✔ 8C1DA7A4 : `bob_step = 360 / (30 / f_00DC)` |
| `TOSoulDF` +0xA0 | `sprite_scale_x` | ✔ 8C1DBBF8 : ±0.1 entre 0 et 1 ; `sx` du `NJS_SPRITE` en +0x94 |
| `TBoss2PhotonBullet` +0xE8 | `ground_speed` | ✔ 8C1677C0 : au sol, `pos += dir * f_00E8` |
| `TSocket` +0x26 | `src_port` | ✎ 8C010748 : octets échangés (ordre réseau), la note disait « octet bas + arg2 * 0x100 » ; corrigée |
| `TOKey` +0x114 | `press_countdown` | ✔ `TOKey_update_switch` : `-= 1`, < 0 appelle le slot 0x18 |
| `TObjEneDarkGunner` +0x440 | `pulse_phase` | ✔ 8C079610 `+= 0x800` ; 8C07A860 `|sin| * -0.25` |
| `TObjEneDf2Bringer` +0x460 | `damage_effect` | ✔ 8C0F4D30 : `TObjEneDD_Damage` créé ; dtor le détruit |
| `TObjEneRe2Flower_Bomb` +0x128 | `fall_speed` | ✔ 8C05ED1C : `-= 0.1` après 0x11 images ; `bomb_pos_y += f_0128` |
| `TStaffRoll` +0x193C | `quad1_y2` | ✔ 8C226554 : `= quad1_y1 + 256` ; `njDrawQuadTexture(&f_1930)` |
| `TObjEneSlimeOne` +0x3FC | `split_velocity_y` | ✔ 8C0FAD60 : `+= -0.075` par image |
| `TObjLight` +0x100 | `out_color_b` | ✔ 8C0EDDEC mélange ; 8C01399C copie en 8C428E14 |
| `TOFenceAncientBase` +0x104 | `switch_id` | ✔ 8C0F2868 : `switch_flag_is_set_current_floor((u16)f_0104)` |
| `TODragonfly` +0x134 | `bob_phase` | ✔ 8C131E5C : `+= f_0130` puis `sin` → `bob_offset` |
| `TObjEneSlimeOne` +0x3EC | `tail_attack_x` | ✔ 8C0FA5E0 : `TObjEneSlimeTailAttack_spawn(…; &f_03EC; …)` |
| `TBoss2Mine` +0x408 | `throw_speed` | ✔ 8C1665F0 : `= 10.0` ; pas horizontal |
| `TDeadSpot` +0x2C | `corner0_dir_x` | ✔ 8C108098 : sommet 0 = centre + `f_002C * spot_size` |
| `TDeadSpot` +0xB8 | `vert3_color` | ✔ `col` du 4e `NJS_TEXTURE_VTX` (pas 0x18 depuis +0x5C) |
| `TDeadSpot` +0x9C | `vert2_v` | ✔ `v` du 3e `NJS_TEXTURE_VTX` (= 0.0) |

**Noms fragiles**, à relire en priorité :

- `TODoorBase.lock_mode` : valeurs 1..3 lues dans un seul automate ; le sens « ouverte » de 1
  vient du son d'ouverture joué ;
- `TObjEneBm5Wolf.is_pack_leader` : déduit des paramètres de combat et du `drop_rt_index` 8
  (variante « Barbarous ») et de la seconde liste ; le nom de l'ennemi n'est pas vérifié ;
- `TObjEneMe1Canadin.stance_motion` (4 / 5 avec `motion_index` 3 / 2) ;
- `TObjBoss2Tunnel.scroll_state` : sens des états 1 et 2 lu dans la seule `run_task`.

## Commandes

```bash
python3 build/p17-us1/rank.py
python3 build/p17-us1/clsx.py TObjLight,TDeadSpot 3
python3 build/p17-us1/add.py build/p17-us1/dec1.csv < lot.txt
python3 build/p17-us1/chk.py && python3 build/p17-us1/mk.py
python3 tools/field_names.py && python3 tools/class_layouts.py && python3 tools/class_layouts.py --check
```

(`build/p17-us1/` n'est pas versionné ; `analysis-fields.csv` est la source de vérité.)
