# 96 — Rôles des champs, suite (phase 21, chantier US4)

_2026-10-19. Chantier US4 de `specs/020-units-states-vtables-fields/` (SC-004). Copie Ghidra réservée :
`build/ghidra-p21-4` (non utilisée : tout le travail se fait sur l'export versionné)._

Suite de [92](92-field-roles-9.md). Même méthode : lecture du code, fusion comme source
`analysis`, clé de classe = nom de l'export, résolution par vtable pour les clés `vt8C…`.

| Fichier | Rôle | Écrit |
|---|---|---|
| `symbols/analysis-fields.csv` | 3 903 → **4 324** lignes (+421) ; triées par classe / décalage | à la main, assemblé par `build/p21-us4/mk.py` |
| `symbols/field-names.csv`, `class-fields.csv`, `types/classes.h` | régénérés, format inchangé | **générés** |
| `tools/field_names.py`, `tools/class_layouts.py` | inchangés | — |
| `docs/45-codegen-patterns.md` | inchangé (aucun pattern de code nouveau) | — |

## Résultat

| Mesure | Avant (HEAD 54aa6e4) | Après |
|---|---|---|
| lignes `analysis` nouvelles | — | **421** |
| champs nommés (`field-names.csv`) | 4 327 | **4 748** (+421) |
| noms changés / perdus | — | **0 / 0** (5 clés `vt8C…` reclassées, § 5) |
| `class-fields.csv` | 7 160 champs ; 4 348 nommés | 7 160 champs ; **4 769** nommés |
| `class_layouts.py --check` | 0 erreur | **0 erreur** (75 732 assertions ; redéfinitions 0) |
| `check_globals.py` | OK | **OK** |
| `check_types.py` | — | 40 erreurs, **toutes** `type inconnu 'vt8C…'` (§ 5) |

SC-004 : **+421 champs (objectif ≥ 400)** ; auto-contrôle **19/20 conformes, 1 note précisée**
(§ 6) ; point fixe au premier tour ; indépendance vérifiée (§ 5).

Six de ces lignes rendent des noms `handler-flow` **perdus en phase 16** (commit 2c37d56) et
restés anonymes depuis : `TObjAction.current_hp` (+0x330, 189 accès), `TObjBase.angle_x` /
`angle_z` (+0x60 / +0x68, 136 et 91 accès), `TObjPlayer.player_flags` (+0x350, 92 accès),
`player_tag` (+0xC74) et `language` (+0x35C, ancien `language32`). Ils sont repris comme
`analysis` avec des indices de code (§ 4).

## 1. Méthode

Outils non versionnés repris de `build/p20-us4/` dans `build/p21-us4/` (chemins changés) :
`rank.py`, `clsx.py`, `pat.py`, `show.py`, `body.sh`, `quad.py`, `add.py`, `chk.py`, `mk.py`,
`rename_export.py`, `regen.sh`. `dec0.csv` reprend `analysis-fields.csv` de départ (aller-retour
par `mk.py` identique à l'octet) ; `lot1.txt`..`lot6.txt` portent le chantier.

Règles inchangées : pas de nom vague seul, nom unique le long des ancêtres et descendants
(`chk.py`), largeur compatible, confiance `probable`, note citant fonctions et adresses. Aucun
conflit relevé par `chk.py`.

**Aucune ligne ne repose sur les dumps RAM** ([84] / [85]) : aucun nouveau champ
`dumps-patched`.

Choix des classes : `rank.py` (2 881 champs accédés anonymes au départ), priorité aux
`TItemReverseTech*` ([92] § 4), puis aux classes de jeu sans ligne `analysis` dont les méthodes
sont courtes et lisibles (effets, projectiles, pièges, décors, chargeurs). Classes de [86] :
`TPvrWaveTexture` (6) et `TWindowPartModel` (3).

## 2. Classes traitées (63)

| Famille | Lignes | Contenu |
|---|---:|---|
| diaporama secret et fin | 134 | `TItemReverseTechPart2` (sept blocs de 11 paramètres de `TItemReverseTechBG` : attente, fondu, texlist, texture, x, y, largeur, hauteur, u2, v2, profondeur ; `slide_index`), `TItemReverseTechBG` (phases de fondu, quad), `TEndingBack` (trois quads, `back_alpha`, `panel_alpha`, `time_unit` 30 / 25), `TEndingCtrl` |
| joueur, entités de base | 15 | `TObjAction` (`current_hp`, `stun_status_*`, `sent_status_bits`), `TObjBase` (`angle_x`, `angle_z`), `TObjPlayer` (`player_flags`, `language`, `player_tag`, `guild_card_number`, `active_palette_slot`), `TFontSmallHelp.owner_guild_card`, `TObjEneDD` (sonde d'obstacle, `after_flinch_phase`) |
| ennemis, boss et projectiles | 54 | loups (`TObjEneBm5Wolf.leader_death_timer`, `leader_killer_id` : alignés sur l US2, docs/94 § 5), Grass Assassin (points capturés `jump_fx_*` / `web_fx_*` / `death_fx_*`, `attack_index`), Saver, Bringer (`TObjEneDf2Bringer_Eff_Rush` : poussée), Dark Gunner (rayon), Gyaranzo (missile ondulant), Bal Claw, Pack, Dragon (`body_world_y`, `body_offset_y`), Vol Opt (missile), De Rol Le (débris du plafond, gerbes du radeau), Dark Falz (`TObjDFJisin` : onde de choc ; `TObjDFDemo0/4` ; `TObjDFTenchuFuru`) |
| effets de technique et d'arme | 60 | Zonde (`TTecZondeBolt`), Anti (`TTecAntiEff`), Ryuker (`TTecLukerEff`), Psychowand (remboursement de PT, points de lancement), `TItemEffShield`, `TItemEffectWeapon` (traînée), `TItemWeapon` (pulsation), `TPhotonLine`, `TEdgeEff`, `TEneEffHamon`, `TEffStarLightChild`, `TParticleTrail` |
| décors, pièges, interrupteurs | 84 | `TODummyKeyCave01` (13 : paramètres de pose, texlists, son, matériau), `TOMine` / `TOTrapAncient01` / `TOTrapAncient02` (rayon, effet et dégâts de l'explosion, levées), `TOCtrlDubchik`, `TOSymbolchatColli`, `TObjCollision` (entrée de sphère en ligne), `TObjContainerBase` / `TOSparkMachine01` (`view_far`, `view_radius`), `TLazerFenceSw`, `TObjLuker` (telepipe), `TObjWarpLobby`, `TObjCity_Season_FireWork`, `TObjCGrass`, `TFootprint` |
| chargement, caméra, écrans | 74 | `TObjEvtPlayerLoader`, `TObjLoadGmPlNjReq`, `TItemTextureRequest`, `TNowLoading`, `TQuestThreadBoard`, `TObjResultWin` (fenêtre de résultat du mode défi), `TCameraCtrl.view_angle_*`, `TCameraEditor` (libellés de débogage `LEV`, `ADJ D`, `ADJ A`, `RAD`), `TEF_PvrWave` / `TPvrWaveTexture` (texture d'eau animée : en-tête PVR, entrée de texlist sauvegardée), `TWindowPartModel` |

Par classe : TItemReverseTechPart2 78, TEndingBack 32, TItemReverseTechBG 16, TODummyKeyCave01 13,
TObjGrass 12, puis 58 classes à 9 lignes ou moins.

Indices dominants : blocs de paramètres copiés par un constructeur et relus ailleurs
(`TItemReverseTechBG_ctor` lit `arg3 +0..+0x28`, `TObjCollision` passe `&f_00E4` à
`entity_alloc_collision_spheres`, dont l'entrée de 0x2C octets a son décalage local en +0..+8,
son rayon en +0xC et ses drapeaux en +0x18), quads `NJS_QUAD_TEXTURE` (x1 y1 x2 y2 u1 v1 u2 v2)
passés à `njDrawQuadTexture`, triplets de position / vitesse / rotation passés aux émetteurs
`TParticleCtrl_*`, libellés `njPrint` des éditeurs de débogage.

Les `TItemReverseTech*` et `TEndingBack` sont des quads plein écran, mais pas des menus : ce
sont les diaporamas de fin (le secret `URAENDING` et la fin normale). Aucun quad de menu déjà
traité n'a été repris ; `TDisplayTest` (144 champs de quads de l'écran de choix d'affichage)
reste écarté.

## 3. Noms `pointee-type` remplacés

Aucun (même prudence qu'en [83] § 3 et [92] § 3).

## 4. Noms `handler-flow` perdus, puis rendus

`git log -S current_hp -- symbols/field-names.csv` : la ligne
`TObjAction,0x0330,current_hp,,handler-flow,…` disparaît au commit 2c37d56 (phase 16, passe 2).
Sur l'historique de `field-names.csv` (60 versions), 355 clés ont disparu ; seules 6 restent
anonymes dans `class-fields.csv`, toutes `handler-flow` : celles du § Résultat. Le corps
`TObjPlayer_init_from_spawn_data` 8C020598 a aujourd'hui un `param_2` non typé
(`undefined2 *`) : la graine qui typait ce paramètre par la structure 6x70 ne s'applique plus.
Les six noms sont rendus comme `analysis` avec le décalage dans le corps 6x70 et des usages
indépendants (`entity_add_hp`, `njRotateZXY(0; f_0060; angle_y; f_0068)`,
`TLobby_create_local_player`…). `guild_card_number` (+0xC78) est nouveau : il suit
`player_tag` dans les mêmes sites et vaut `root_protocol->guild_card_number` pour le joueur
local.

## 5. Impasses et vérifications

### Impasses

- **`TCameraCtrl` +0x24..+0x64** : `TCameraCtrl_apply_behavior_goal` 8C0A0ED0 reçoit le
  comportement actif (`(&DAT_8c30ed28)[DAT_8c47fac8]`, appelé par `TCameraCtrl_update_behaviour`
  8C0A1C0C), pas `camera_ctrl` : ses accès `this->f_0040..f_0060` (œil et visée cibles, taux
  de suivi) appartiennent au comportement. Cas P4.29 ; non nommés. Les angles de vue
  +0xA8..+0xB0, lus par `camera_ctrl->`, sont nommés.
- **`TWindowPartGauge` +0x30..+0x5C** ([86] § 6) : toujours hors disposition (accès par
  `color_fade_step_rgb`, qui n'est pas une méthode). Il faudrait toucher `class_layouts.py` ;
  non fait.
- **`TDisplayTest`** (144) : quads de l'écran de choix d'affichage ; écarté (écran frontal).
- **Compteurs partagés et rôles flous** : `TObjPlayer` +0x55C / +0x560 (attributs du sol
  copiés de l'entrée de collision), `TObjGrass` +0x3B4, `TOCtrlDubchik` +0x3A4 (l'appel
  `njScale` du rendu a perdu ses arguments), `TObjCollision` +0xF4 / +0xF8 (sens du mot +0x10
  de l'entrée de sphère non établi), `TObjContainerBase` +0x37C (indicateur envoyé dans la
  requête de lâcher d'objet), `TItemWpnPsychowand` +0x248 (tableau `target_slot`), `TParticleTrail`
  +0x110 (écrit hors des méthodes visibles), `TPhotonLine` +0x360 (signature de
  `photon_effect_list_add` incertaine, comme en [92]), `TObjResultWin` +0x134, `TTecPlayerInfluence`.
- **Boss** (`TBoss1Dragon`, `TBoss2DeRolLe`, `TBoss2Fin`) : champs partagés entre états déjà
  écartés en [83] / [92] ; seuls `body_world_y` / `body_offset_y` du Dragon sont repris.
- **Classes `vt8C…`** : aucune ligne nouvelle sur une clé `vt8C…`. L'US3 a renommé pendant le
  chantier (commit 54aa6e4) `vt8C27BDB0` → `TBoss2FallingPart` et `vt8C2883EC` →
  `TEffStarLight2D_PadTest` : leurs 5 lignes `analysis` anciennes sont reclassées à la
  régénération, noms identiques.

### Vérifications

```text
sh build/p21-us4/regen.sh                    # rows 421 bad 0
python3 build/p21-us4/mk.py                  # 4324 lignes
python3 tools/field_names.py && python3 tools/class_layouts.py   # x2, md5 identiques
python3 tools/class_layouts.py --check       # 75 732 assertions, 0 erreur ; redéfinitions 0
python3 tools/check_globals.py               # OK
python3 tools/check_types.py                 # 40 erreurs « type inconnu 'vt8C…' » (voir ci-dessous)
python3 tools/check_proofs_symbols.py -v     # 1 contradiction ouverte, hors chantier (voir ci-dessous)
```

**Point fixe** : deux tours de `field_names.py` + `class_layouts.py` donnent les mêmes md5.

**Indépendance vis-à-vis de l'export** : `rename_export.py` réécrit, dans une copie de
`build/decomp`, les accès `this->f_XXXX` avec les noms nouveaux (426 clés dont les 5 reclassées,
1 944 accès dans 455 fonctions) ; `field_names.py --decomp` sur cette copie donne un fichier
**identique à l'octet** à `symbols/field-names.csv`.

**Aucun nom perdu ni changé** : les 4 327 clés de départ sont toutes présentes avec le même nom,
sauf les 5 clés `vt8C…` reclassées sous leur nouveau nom de classe.

**`check_types.py`** : ses 40 erreurs viennent de `signatures.csv`, qui nomme encore les types
`vt8C2715AC`, `vt8C27B658`, `vt8C27BE04`, `vt8C27BDE8`, `vt8C27BDCC`, `vt8C27BDB0`,
`vt8C27D520`, `vt8C288184`, `vt8C288168`, `vt8C2883EC`, renommés par l'US3 dans
`classes.h`. Elles disparaissent quand les signatures sont régénérées ; aucune ne touche un
champ. **`check_proofs_symbols.py`** : la contradiction ouverte (8C251688, `@unit
TEffStarLight2D_PadTest` sans ligne dans `translation-units.csv`) vient du même renommage.

## 6. Auto-contrôle

20 lignes tirées par `random.seed(2026); random.sample(lignes, 20)` sur le `dec1.csv` final
(419 lignes, avant les deux lignes des loups ajoutées sur indication de l US2 et relues à part : 8C064930 et 8C0611A8), relues contre l export : **19/20 conformes, 1 note précisée** (nom juste).

| Classe | Champ | Verdict |
|---|---|---|
| `TItemReverseTechPart2` +0x110 | `slide_b_y` | ✔ 8C268514 : `= 148` (bloc 0xFC + 0x14) ; 8C2689AC passe `&f_00FC` à `TItemReverseTechBG_ctor` |
| `TODummyKeyCave01` +0x98 | `texlist_on` | ✔ 8C263728 : `texlist = f_0098` si `switch_on == 1` |
| `TObjResultWin` +0x148 | `prev_rank` | ✔ 8C264804 : `"%s -> %s"` avec `PTR_DAT_8c34d1b4[f_0148]` puis `[f_015C]` |
| `TTecZondeBolt` +0x2C | `target_x` | ✔ 8C0D14F4 : `vec3_step_toward(&f_0020; &f_002C; …; 10)` |
| `TTecLukerEff` +0x40 | `ground_z` | ✔ 8C0B48E8 : `= origin_z` ou z du point de `csnVecterUnder` |
| `TItemReverseTechPart2` +0xF0 | `slide_a_u2` | ✔ 8C268514 : `= 1.0` (bloc 0xD0 + 0x20 ; BG +0x54) |
| `TEndingBack` +0x84 | `panel_u1` | ✔ 8C221880 : `= 0` ; mot 4 du quad `&f_0074` (8C221C74) |
| `TObjEneDf2Bringer_Eff_Rush` +0x24 | `push_dir_x` | ✔ 8C104134 : `= njSin(angle_y)` puis `rotate_point_2d` ; 8C104264 : vitesse x de la cible |
| `TPvrWaveTexture` +0x4 | `tex_width` | ✔ 8C03059C : `= u16 en +0x1C` (en-tête PVRT après GBIX) |
| `TObjCollision` +0xE4 | `coll_offset_x` | ✔ 8C0102E4 ; `entity_update_collision_spheres` tourne +0..+8 de l'entrée puis ajoute `pos` |
| `TObjEvtPlayerLoader` +0x24 | `spawn_pos_y` | ✔ 8C1AAAC0 : `= p[1]` ; `player_send_teleport(…; &f_0020; …)` |
| `TOSparkMachine01` +0xAC | `view_far` | ✎ 8C1C7208 : `is_in_view(500; 40)` ; nom juste, mais le second flottant est un rayon d'objet (slot 11 : profondeur et rayon) : son nom passe de `view_near` à `view_radius` (aussi pour `TObjContainerBase` +0x354) |
| `TOSymbolchatColli` +0x38E | `switch_id_2` | ✔ 8C261A28 / 8C261B58 |
| `TObjEneDarkGunnerBeam` +0xEC | `beam_vel_z` | ✔ 8C18FBF8 : `arg4[2] - arg3[2]` puis `vec3_set_length(DAT_8c47a590)` |
| `TItemEffectWeapon` +0x20 | `vertex_buffer` | ✔ 8C077654 : bloc de `DAT_8c47a544` ; 8C0777E4 y écrit les sommets |
| `TObjEneBalClawBody` +0x414 | `claw_fx_angle_x` | ✔ 8C125E40 : `TParticleCtrl_set_rotation(…; &f_0414)` |
| `TObjEneDD` +0x3A0 | `no_floor_frames` | ✔ 8C05AFCC : `+= 1` si `vtable[0x15]` ne trouve pas de sol |
| `TObjResultWin` +0x24 | `confirm_pressed` | ✔ 8C264764 : `= 1` sur `pads[0].press & 4` |
| `TPhotonLine` +0x354 | `line_vel_y` | ✔ 8C167E74 : `= arg2 +0x10 * arg2 +0x18` |
| `TItemWeapon` +0x200 | `pulse_level` | ✔ 8C076318 : `+= pulse_step`, rebond entre 0 et 1 |

Un premier tirage, fait sur l'état à 420 lignes, a corrigé la note de `beam_vel_z`
(« normalise » → `vec3_set_length`) et retiré `TObjCollision.coll_height` (+0xF4 : sens du mot
+0x10 de l'entrée non établi).

**Noms fragiles**, à relire en priorité :

- `TObjPlayer.active_palette_slot` : indice lu dans la palette d'actions
  (`player_get_active_palette_entry`) ; le contenu de la palette n'est pas relu ici ;
- `TItemReverseTechPart2.slide_bg_*` / `pulse_*` / `side_bar_*` : rôle déduit de la géométrie
  et du calendrier de création, pas de l'image ;
- `TCameraEditor.adj_d` / `adj_a` : abréviations des libellés `ADJ D:` / `ADJ A:`, sens non
  développé ;
- `TObjEneDD.after_flinch_phase` : aucune écriture non nulle visible dans les méthodes de la
  famille.

## Commandes

```bash
python3 build/p21-us4/rank.py
python3 build/p21-us4/clsx.py TObjGrass,TOMine 3
sh build/p21-us4/regen.sh                    # lots -> dec1.csv -> chk.py
python3 build/p21-us4/mk.py
python3 tools/field_names.py && python3 tools/class_layouts.py && python3 tools/class_layouts.py --check
```

(`build/p21-us4/` n'est pas versionné ; `analysis-fields.csv` est la source de vérité.)
