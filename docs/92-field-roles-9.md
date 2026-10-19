# 92 — Rôles des champs, suite (phase 20, chantier US4)

_2026-10-19. Chantier US4 de `specs/019-consistency-signatures-units/` (SC-004). Copie Ghidra réservée :
`build/ghidra-p20-4` (non utilisée : tout le travail se fait sur l'export versionné)._

Suite de [83](83-field-roles-8.md). Même méthode : lecture du code, fusion comme source
`analysis`, clé de classe = nom de l'export, résolution par vtable pour les clés `vt8C…`.

| Fichier | Rôle | Écrit |
|---|---|---|
| `symbols/analysis-fields.csv` | 3 479 → **3 903** lignes (+424) ; lignes triées par classe / décalage | à la main, assemblé par `build/p20-us4/mk.py` |
| `symbols/field-names.csv`, `class-fields.csv`, `types/classes.h` | régénérés, format inchangé | **générés** |
| `tools/field_names.py`, `tools/class_layouts.py` | inchangés | — |
| `docs/45-codegen-patterns.md` | inchangé (aucun pattern de code nouveau) | — |

## Résultat

| Mesure | Avant (HEAD) | Après |
|---|---|---|
| lignes `analysis` nouvelles | — | **424** |
| champs nommés (`field-names.csv`) | 3 902 | **4 326** (+424) |
| noms changés / perdus | — | **0 / 0** |
| `class-fields.csv` | 7 159 champs ; 3 923 nommés | 7 159 champs ; **4 347** nommés |
| `class_layouts.py --check` | 0 erreur | **0 erreur** (75 732 assertions ; redéfinitions 0) |
| noms refusés par `class_layouts.py` | 0 | **0** |
| `check_types.py`, `check_globals.py` | OK | **OK** |

SC-004 : **+424 champs (objectif ≥ 400), dont 410 hors écrans frontaux (objectif ≥ 200)** ;
auto-contrôle **19/20 conformes, 1 note précisée** (§ 6) ; point fixe au premier tour ;
indépendance vérifiée (§ 5).

Seule classe d'écran frontal du lot : `TObjCMHexTile` (14 lignes ; tuiles hexagonales du fond
de la création de personnage, dessinées par `chara_making_draw_sprite`). Aucun quad ni sprite de
menu. Les 410 autres lignes sont des objets de jeu : ennemis, boss, effets d'attaque, décors,
joueur et PNJ, curseur de verrouillage, lobby.

## 1. Méthode

Outils non versionnés repris de `build/p18-us4/` dans `build/p20-us4/` (chemins changés) :
`rank.py`, `clsx.py`, `show.py`, `body.sh`, `add.py`, `chk.py`, `mk.py`, `rename_export.py`.
Changements : `mk.py` accepte la confiance `speculative` (3 lignes de la phase 19, docs/86) ;
`regen.sh` reconstruit `dec1.csv` depuis les lots `lot*.txt` puis lance `chk.py`. `dec0.csv`
reprend `analysis-fields.csv` de départ (l'aller-retour par `mk.py` ne change que l'ordre des
lignes de la phase 19, ajoutées en fin de fichier).

Règles inchangées : pas de nom vague seul, nom unique le long des ancêtres et descendants
(`chk.py`), largeur compatible, confiance `probable`, note citant fonctions et adresses. Trois
groupes de conflits relevés par `chk.py` (6 noms pris par un ancêtre) ont été renommés avant fusion : `TLobbyBall.velocity_*` →
`ball_vel_*` (pris par `TObjAction` +0x318..), `TObjEneNanoDragoLaser.prev_pos_*` →
`last_pos_*` (pris par `TObjBase` +0x4C..), `TContainerAncient01.scale_*` → `box_scale_*`
(pris par `TObjBase` +0x6C..).

**Aucune ligne ne repose sur les dumps RAM** (consigne [84] / [85]). Toutes les notes citent du
code ; aucun nouveau champ `dumps-patched`.

Choix des classes : mesure des champs accédés anonymes (`rank.py`), filtrage des écrans
frontaux (`TAd*`, `TWindow*`, `TMenu*`, `TDisplayTest`), priorité aux classes sans nom
`analysis` et aux classes de jeu dont les méthodes sont lisibles. Les classes hors `TObject`
de [86] avaient déjà 80 champs nommés sur 112 ; les 32 restants n'ont qu'une écriture ou un
rôle partagé et n'ont pas été repris.

## 2. Classes traitées (49)

| Famille | Lignes | Contenu |
|---|---:|---|
| ennemis et leurs projectiles | 92 | Pollen Flower (`body_yaw`, `bomb_origin_*` et `charge_fx_*` calculés au nœud 14, `burst_tint`, `sink_depth`), nid de Bm3Fly et ses mouches porteuses (arc parabolique : `path_dir_*`, `path_length`, `arc_coeff`, `arc_height`), Bringer (laser : `life_frames`, `dir_*`, `hit_list`, traînée ; absorption `TpAbsorb2` : trajet linéaire complet), Canadin (segment électrique `EffLine` et ses fondus, tampon de lumière `EffLight`), Nano Dragon (laser guidé : `homing_strength`, `laser_phase`), Gyaranzo (mine roulante : vitesse, rayon de test, `arm_delay`), Slime (bombe d'eau), Berura (points des poings), Lappy (repos), Dubchik (`TObjDubParts` : pièces éparpillées) |
| boss | 96 | Dragon (souffle `TBoss1DragonEffBreath`, monticules `MokoHill_Solo` / `_Belt` : sortie, retrait, anneau de traînée), De Rol Le (`TBoss2Mine2` en anneau, `TBoss2PhotonPad` : rafales tournantes), Vol Opt (`attack_step`, `attack_cooldown`, curseur des écrans), Dark Falz (`TObjDFDemo1/2/5` : origine, angle, images ; `TObjDFRecover` : drain de PV ; `hit_tint`, `lunge_blend`, `capture_blend`, rayon de la sphère du corps) |
| effets de technique et d'arme | 92 | `TPhotonBlastBase` (caméra de la Photon Blast : œil, visée et leurs cibles, `blast_id`, `camera_variant`, `uv_scroll`), `TPhotonLaser`, `TPhotonMagicSquare`, `TLightFlash` (couleur, direction et niveaux de la lumière), `TeneFakeTecThunderEff` (éclair : vecteur, segments, bruit), `TBreakUpMdl` (débris d'objet), `TItemMagSub` (phases d'oscillation du MAG, image) |
| décors et objets de carte | 66 | `TObjChip` (bloc de 19 paramètres d'éclats : rebond, traînée, gravité, dispersion, rotations, durée, sol, échelle, drapeaux), `TObjGoalWarpAncient` (trois modèles et deux animations), `TContainerAncient01` (caisse ancienne), `TObjContainerIdo` (déplacement par interrupteurs), `TOLightMachine01` (flottement), `TObjCityDoor_Lobby` (entrée de collision), `TItemDropTask` (recherche en spirale d'une place libre pour un objet lâché) |
| joueur, PNJ, curseurs, lobby, écran | 78 | `TLockOnCursor` / `TMainCursor` (branches du curseur, point de collision visé, cible précédente), `TNpcPlayer` (contournement et point visé), `TLobbyBall` / `TLobbyGoal` (ballon du lobby : vitesse, rebond, buts, synchronisation), `TLensFlare` (taille, alpha, occultation, position écran), `TObjCMHexTile` (écran frontal, § ci-dessus) |

Par classe : TPhotonBlastBase 17, TObjChip 17, TItemDropTask 15, TObjEneRe2Flower 14,
TObjEneDf2Bringer_Eff_TpAbsorb2 14, TObjDFDemo5 14, TObjCMHexTile 14, TLobbyBall 14,
TPhotonLaser 12, TBreakUpMdl 12, puis 39 classes à 11 lignes ou moins.

Indices dominants : blocs de paramètres copiés au constructeur et relus en `run_task`
(`TObjChip`, `TBreakUpMdl`, `TObjEneSlimeWaterBomb`), points locaux posés au rendu puis
transformés par un rappel de nœud (`njCalcPoints` / `enemy_camera_calc_point` : Flower, Berura),
mouvements paramétriques (`vec3_step_toward`, arcs paraboliques, spirale `njSin` / `njCos`),
listes d'entités touchées (`int_list_*` → `hit_list`).

## 3. Noms `pointee-type` remplacés

Aucun (même prudence qu'en [83] § 3 : un remplacement peut déplacer le point fixe).

## 4. Impasses

- **Compteurs partagés entre états** (règle de [76]) : `TObjEneRe2Flower` +0x42C / +0x430,
  `TObjEneBm3FlyNest` +0x490..+0x498, `TObjEneNanoDragoLaser` +0x124 (compte à rebours puis
  âge), `TObjEneMoja` +0x390..+0x3A4, `TObjEneBm5Wolf` (déjà en [76]). Laissés.
- **Compteurs du PNJ** `TNpcPlayer` +0x62..+0x74 : minuteurs de dialogues déclenchés par des bits
  de `leader_ctrl + 0x90` et de l'entité +0x34 dont le sens n'est pas établi. Laissés.
- **`TObjEneBm3FlyNest_CarryFly` +0x58** : composante y du vecteur, puis paramètre de l'arc
  (deux rôles dans la même fonction). Laissé ; +0x40 / +0x48 écrits seulement.
- **`TObjEneBm3FlyNest` +0x3C4** (fin de ponte ou nid épuisé : phase 4 ou 8 à la mort) et
  +0x3E4.. (tableau de points capturés au rendu, dont +0x3F0 et +0x3FC) : rôle incomplet.
- **`TPhotonBlastBase` +0x188** : flottant de `arg2 + 0x20` passé à `photon_effect_list_add`,
  dont la signature est incertaine ; **`TObjEneDf2Bringer_Eff_Laser` +0x108** : valeur
  d'attaque passée à `attack_probe_hit_targets`, sens non lu.
- **`TBoss2Fin`** (+0x34..+0x88 : points de segments de corde `TObjEZRopeBase`) et
  **`TBoss2Tentacle`** : géométrie non identifiée.
- **`TItemReverseTechPart2` / `TItemReverseTechBG`** (94 champs) : diaporama secret de fin
  ouvert par le code clavier `URAENDING` (`TItemReverseTechCtrl_run_task` 8C267C6C,
  `change_sequence(0x20)`). Ce sont des blocs de paramètres de quads plein écran ; écartés
  (consigne : pas de quads d'écran). Ils sont faciles à nommer (`TItemReverseTechBG_ctor`
  8C268B58 lit +0 attente, +4 fondu, +8 texlist, +0xC texture, +0x10..+0x1C rectangle,
  +0x20 / +0x24 u2 / v2, +0x28 profondeur).
- **`TObjCityDoor_Lobby` +0x94, +0xA4..+0xB0** : en-tête de l'entrée de `TObjMapCsn` (rayon 2000,
  drapeaux 0xDE0, 8 faces) ; structure de `map_csn` non établie, seul l'origine est nommée.
- **`TObjTombstone`**, **`TEffStarLight2D`** : octets de fin de chaînes et sommets 2D ; rien de sûr.

## 5. Vérifications

```text
python3 build/p20-us4/chk.py                 # rows 424 bad 0
python3 build/p20-us4/mk.py                  # 3903 lignes
python3 tools/field_names.py && python3 tools/class_layouts.py   # x2, md5 identiques
python3 tools/class_layouts.py --check       # 75 732 assertions, 0 erreur ; redéfinitions 0
python3 tools/check_types.py                 # OK
python3 tools/check_globals.py               # OK
```

**Point fixe** : deux tours de `field_names.py` + `class_layouts.py` donnent les mêmes md5 dès le
premier tour.

**Indépendance vis-à-vis de l'export** : `rename_export.py` réécrit, dans une copie de
`build/decomp`, les accès `this->f_XXXX` avec les noms nouveaux (424 noms, 1 605 accès dans
216 fonctions) ; `field_names.py --decomp` sur cette copie donne un fichier **identique à
l'octet** à `symbols/field-names.csv`.

**Aucun nom perdu ni changé** : les 3 902 clés de départ sont toutes présentes, avec le même nom.

## 6. Auto-contrôle

20 lignes tirées par `random.seed(2026); random.sample(lignes, 20)` sur `dec1.csv`, relues
contre l'export : **19/20 conformes, 1 note précisée** (nom juste).

| Classe | Champ | Verdict |
|---|---|---|
| `TObjEneMe1Canadin_EffLine` +0x48 | `end_color` | ✔ 8C0CB834 : = 0xFFFF0033 ; 8C0CB9D0 : `col = &f_0044`, `num = 2` |
| `TLobbyGoal` +0x38 | `lifetime` | ✔ 8C242B94 : `age >= f_0038` ⇒ destruction |
| `TObjGyaranzoMine` +0xE4 | `mine_vel_x` | ✔ 8C111DF8 : `pos_x += f_00E4` ; pas testé par `csnVector` |
| `TObjGyaranzoMine` +0x118 | `ray_origin_x` | ✔ 8C111DF8 : `= pos_x` en fin d'image ; `csnVector(&f_0118; …)` |
| `TMainCursor` +0x48 | `marker_pos_y` | ✔ 8C0DAD8C : `= *(collision + 0x20)` |
| `TObjEneMe1Canadin_EffLine` +0x28 | `end_point` | ✔ 8C0CB920 : `line_end = *f_0028` |
| `TBoss2PhotonPad` +0x38 | `shot_timer` | ✔ 8C16759C : `-= 1`, < 1 ⇒ tir et recharge |
| `TOLightMachine01` +0xAC | `bob_phase` | ✔ 8C1C0924 : `+= bob_step` ; `njSin(f_00AC)` |
| `TPhotonLaser` +0x36C | `laser_vel_y` | ✎ 8C14FA44 : remis à 0 à l'arrivée **et** quand la cible disparaît ; note complétée (aussi pour +0x370) |
| `TItemDropTask` +0x3C | `center_x` | ✔ 8C16B9B4 : `drop_x = ring_radius * sin + f_003C` |
| `TeneFakeTecThunderEff` +0x3C | `point_count` | ✔ 8C08AE88 : `= segment_count` ; bornes de 8C08A9E4 |
| `TObjEneBm3FlyNest` +0x478 | `body_offset_y` | ✔ 8C059940 : `njTranslate(0; f_0478; 0)` ; 100 / -5 / 0 selon l'état |
| `TItemMagSub` +0x58 | `anchor_phase_z` | ✔ 8C1F2440 : `oscillate_value(&anchor_z; &f_0058; entry + 0x54)` |
| `TItemDropTask` +0x2C | `start_angle` | ✔ 8C16B774 : `= *(arg3 + 0x64)` (angle_y de l'entité) |
| `TObjEneRe2Flower` +0x3DC | `body_yaw` | ✔ 8C05E738 : `njRotateY(f_03DC)` ; nœud 1 tourné de `angle_y - f_03DC` |
| `TObjEneBm3FlyNest_CarryFly` +0x68 | `arc_height` | ✔ 8C057B54 : `= 30` ; `offset_y = t² * arc_coeff + f_0068` |
| `TObjEneBm3FlyNest_CarryFly` +0x54 | `path_dir_x` | ✔ 8C057B54 : `vec3_normalize_xz(&f_0054)` ; `offset_x = f_0054 * t` |
| `TContainerAncient01` +0x374 | `upper_particle_z` | ✔ 8C129900 : `= particle_origin_z` |
| `TObjEneRe2Flower` +0x434 | `melee_end_count` | ✔ 8C05DBC0 : `+= 1` en fin de boucle ; `>= 3` ⇒ fin |
| `TObjEneBm3FlyNest_CarryFly` +0x60 | `path_length` | ✔ 8C057B54 : `= vec3_normalize_xz(…)` ; `arc_coeff = -120 / f_0060²` |

**Noms fragiles**, à relire en priorité :

- `TBoss4Type2.lunge_blend` : seul l'effet (rayon 300 → 330, hauteur -50 → -95) est lu ;
- `TObjEneBm3FlyNest.total_fly_limit` : déduit du plafond de `spawn_pending` ;
- `TObjDFDemo5` / `TObjGoalWarpAncient` : `main_*`, `loop_a_*`, `anim1_*`… nomment le rôle au
  dessin (ordre, boucle), pas la pièce du modèle ;
- `TPhotonBlastBase.cam_eye_*` / `cam_look_*` : l'ordre œil / visée dans
  `camera_set_view_from_object` est déduit des hauteurs (6.7 / 8 au départ, 58 / 56 à
  l'arrivée).

## Commandes

```bash
python3 build/p20-us4/rank.py
python3 build/p20-us4/clsx.py TObjChip,TLobbyBall 3
sh build/p20-us4/regen.sh                    # lots -> dec1.csv -> chk.py
python3 build/p20-us4/mk.py
python3 tools/field_names.py && python3 tools/class_layouts.py && python3 tools/class_layouts.py --check
```

(`build/p20-us4/` n'est pas versionné ; `analysis-fields.csv` est la source de vérité.)
