# 44 — Rôles des champs, suite (phase 10, chantier US5)

_2026-10-17. Chantier US5 de `specs/009-slots-proof-feedback/` (SC-005)._

Suite de [26](26-field-roles.md), [33](33-field-roles-2.md) et [38](38-field-roles-3.md) : même
méthode (lecture du code, fusion comme source `analysis`, clé de classe = nom actuel ou
`vt8CXXXXXX`, résolution par vtable inchangée). Les familles faciles de la phase 9 étant épuisées,
le gros du lot vient de la lecture **fonction par fonction** des automates de fenêtres et des
éditeurs de débogage, et des notes des lecteurs (phase 8, phase 9 et lecteurs G/H de la phase 10).

| Fichier | Rôle | Écrit |
|---|---|---|
| `symbols/analysis-fields.csv` | 1 021 → **1 448** lignes, provenance `analysis` | à la main (lecture du code), assemblé par `build/p10-us5/mk.py` |
| `symbols/field-names.csv`, `class-fields.csv`, `types/classes.h` | régénérés, format inchangé | **générés** |
| `docs/45-codegen-patterns.md` | P2.11 ajouté, P6.1 corrigé, deux lignes d'index | à la main |

`tools/field_names.py` et `tools/class_layouts.py` n'ont pas été modifiés.

## Résultat

| Mesure | Avant (HEAD 56f81c6) | Après |
|---|---|---|
| champs nommés (`field-names.csv`) | 1 435 | **1 862** (+427) |
| dont provenance `analysis` | 1 021 | **1 448** (+427) |
| classes touchées | — | 154 |
| noms d'autres sources perdus ou changés | — | **0** (comparaison des ensembles avant/après) |
| noms retouchés par `field_names.py` (préfixe, numéro, nom suivant) | — | **0** |
| `class-fields.csv` | 6 759 lignes | 6 759 lignes ; seules les colonnes `name`, `provenance`, `note` changent (427 lignes) |
| `class_layouts.py --check` | 0 erreur | **0 erreur** (75 423 assertions gcc ; redéfinitions 0 erreur) |
| `check_types.py` | OK | **OK** |
| accès de l'export réécrits par les nouveaux noms (`rename_export.py`) | — | **3 893** accès dans 843 fonctions |

SC-005 : **+427 champs (objectif ≥ 400)** ; auto-contrôle **20/20** (§ 6).

## 1. Méthode

Outils (non versionnés) dans `build/p10-us5/`, repris de `build/p9-us4/` (`rank.py`, `pat.py`,
`show.py`, `chk.py`, `mk.py`, `notescan.py`, `accessor.py`, `rename_export.py`, `fn.sh`,
`body.sh`) et complétés :

- `cls.py CLASSE` : tous les champs d'une classe (nom ou `f_XXXX`, nombre d'accès, fonctions) ;
- `grepf.sh` / `creators.py ADRESSE…` : pour chaque champ affecté depuis une variable, la fonction
  qui a produit la variable juste avant (`uVar = TWindowSubX_create_y(this); this->f_0028 = uVar;`),
  en `this->f_` comme en `*(T *)(param_1 + 0xNN)` ; c'est l'outil des automates de fenêtres ;
- `notescan3.py` : décalages `+0xNN` cités dans les notes de `analysis-names.csv` **et** dans les
  `names.csv` des lecteurs G et H en cours (`build/p10-us2`, `build/p10-us3`, lus seulement),
  rattachés à la classe dont le nom préfixe la fonction (couvre les fonctions à `param_1` brut) ;
- `argall.py` : champs passés en argument à une fonction nommée, avec la position de l'argument ;
- `getters.txt` (script en ligne) : champs affectés depuis un appel nommé (`get_current_map_area`,
  `node_effect_list_create`, `snd_play_se`…) ;
- `triples.py` : composantes manquantes de vecteurs dont un voisin est nommé (peu utile : la
  plupart des candidats sont faux, un seul retenu, `TGroupSetEditor.block_trans_y`) ;
- textes : table de textes de boutique `*8C4EC720` lue dans `pso-ram.bin` (« Buy », « Sell »,
  « Deposit »…), chaînes de débogage de l'image (`POWER  : %f`, `FRAME_NO : %3f`…).

Règles inchangées : pas de nom vague seul (`state`, `flags`, `value`, `data`…), nom unique le long
des ancêtres et des descendants, largeur compatible, `probable`, note citant fonctions et adresses.
Deux noms en `*_flags` sont qualifiés (`weapon_flags`, `chat_flags`, bits lus cités). Les noms
de rôle d'automate (`ai_state`) ne sont donnés qu'avec une fonction `*_set_state` qui écrit
l'indice (`TObjEnePanarms`, `TObjEneSlimeOne`). Un nom ne peut porter que sur un champ que
`class_layouts.py` connaît : deux candidats de `TShopEquipmentListWindow` (+0x44, +0x50, lus
seulement par des fonctions à `param_1` brut) ont été retirés pour cette raison.

## 2. Familles et part mécanique

| Famille | Champs | Exemples |
|---|---|---|
| fenêtres, menus et interface | 181 | sous-fenêtres des automates (`TWindowSubShortMail` `top_menu`, `action_menu`, `yes_no_menu`, `card_list`, `card_preview` ; `TWindowSubSymbolChat` `chat_view`, `edited_entry`, `parts_window`, `name_keyboard` ; `TWindowSubItem` `purpose_menu`, `sort_menu`, `drop_amount`), boutiques (`buy_sell_menu`, `meseta_window`, `quantity_input`, `help_window`, `bank_menu`), bulles (`TWindowFukidasi` `owner_entity_id`, `bubble_height`, `screen_slot`), verrouillage (`TLockOnCursor` `nearest_target_id`, `nearest_target_dist_sq`, `action_target_*`), radar (`marker_pos_*`, `map_rotation`), claviers (`cursor_column`, `repeat_counter`, `input_options`) |
| éditeurs de débogage | 73 | `TGroupSetEditor` / `TGroupEnemySetEditor` (`edit_line`, `pos_digit`, `angle_digit`, `id_digit`…), `TEditor` (`cursor_x..z`, `move_speed`), `TFogEditor` (`menu_line`, `link_test_step`, `graph_x_min`…, `up_hold_frames`…), `TCameraEditor`, `TPlyPKEditor` (15 règles de bataille), `TQuestScriptChecker` |
| objets de carte et divers | 53 | angles de rotation incrémentés puis passés à `njRotate*` (`spin_angle`), barrières laser (`beam_color`, `frame_model`, `beam_frame`), PNJ (`register_index`, `quest_label`, `talk_camera`), sons en boucle (`loop_se`) |
| ennemis et boss | 45 | Bul Claw (`claw_count`, `body_entity_id`), `TObjEnemyCustom` (`requested_phase`, `prev_phase`), dragon (`received_action_x/z`, `hp_floor`, `next_hp_threshold`, pilote `rider_*`), Canadine (`glow_color_*`), `node_effects` des boss de Dark Falz |
| objets, armes et équipement | 39 | `TItemMag` (structure `ItemMagStats` de newserv : `mag_iq` … `mag_color`), bonus d'armures (`dfp_bonus`, `evp_bonus`), armes (`weapon_kind`, `weapon_flags`, `swing_trail`, nœuds de traînée), `TItemObject` (`effect_amount`, `technique_id`) |
| techniques et effets | 26 | paramètres de technique copiés de l'entrée `FUN_8C0ADF80` (`tech_power`, `tech_speed`, `tech_scope`, `tech_tp_cost`, `tech_charge_speed`, `tech_mental`), `owner_id`, `effect_level` / `tech_level` / `effect_tier` de `TTecPlayerInfluence` |
| joueur et caméra | 10 | `TObjPlayer` (`class_type`, `race`, `body_kind`, `collision_mask`, `pad_port`, `shrink_client_id`), `vt8C2710DC` (`camera_frame`, `camera_frame_speed`, `camera_motion`) |

| Nature de l'indice | Champs |
|---|---|
| lu dans le code : automates, créations de sous-fenêtres, comparaisons, compteurs, copies de structures | **315** (74 %) |
| valeur ou libellé affichés (`njPrint`, chaînes de débogage, textes de boutique) | 35 (8 %) |
| argument d'une fonction de rôle connu, sans autre lecture (`battle_rules_set_*`, `item_armor_set_*`, `node_effect_list_create`, `snd_play_se` / `snd_stop_se`, `get_item_by_id`, `multi_light_*`) — part mécanique | **77** (18 %) |

## 3. Exemples de lecture

- **`vt8C271724` +0xD4..+0xEC** : `TTecFoie_init` (8C0B1448) copie 16 mots de l'entrée de
  paramètres `FUN_8C0ADF80(technique, niveau)` en +0xD4 ; `vt8C271724_v06` (8C0BA3BC) les affiche
  avec les chaînes `POWER`, `USE_TP`, `CH_SPD`, `SPEED`, `SCOPE`, `MENTAL` (8C311300). Le mot +0x10
  de l'entrée est aussi le coût en PT affiché par `TWindowSubTechnique_update` (8C1A9044). La
  fonction est recompilée à l'octet ([45](45-codegen-patterns.md) P2.11) : `tech_mental` est un
  entier (poussé par `mov.l`) bien que le format dise `%f`.
- **`TWindowSubShortMail` +0x2C..+0x54** : `TWindowSubShortMail_run_task` (8C216F4C) crée
  `top_menu`, `action_menu`, le message de confirmation et le oui/non (`mail_create_yes_no`), la
  liste des cartes (`TWindowSubComCard_open_card_list`) et l'aperçu de carte (8C1D4B20) que
  8C1D497C rafraîchit quand la valeur sous le curseur (`preview_card_value`) change.
- **`TItemMag` +0x1E4..+0x1F2** : la structure `ItemMagStats` de newserv (iq, synchro, def, pow,
  dex, mind, drapeaux d'emplacements, photon blasts, couleur) ; `qop_F863_get_mag_levels` range
  +0x1E8..+0x1EE / 100 dans quatre registres, `mag_stats_add_*` écrivent aux mêmes décalages.
- **Boutiques** : les menus à deux entrées lisent la table `*8C4EC720` ; dans `pso-ram.bin` ses
  mots +0x10 / +0x18 / +0x20 / +0x24 sont « Buy », « Sell », « Deposit », « Take » ; d'où
  `buy_sell_menu` (trois séquences) et `bank_menu` (`TCheckRoomSequence`, qui sert aussi pour
  « Meseta » / « Item »).
- **`TLockOnCursor` +0x45C..+0x464** : `TLockOnCursor_render` (8C0D93F8) recopie la cible et la
  distance au carré trouvées pendant le tri (+0x45E, +0x464) dans +0x45C / +0x460, que la caméra
  compare à 4900 (70²) et `TObjPlayer_update_8C022D94` à 2500 ; le reset met +0x464 à 640000.

## 4. Impasses

- **Indices d'automate** : `TShopWindowBase`+0x24 (249 accès), `TQuestVmDownLoadServer`+0x94,
  `vt8C2735A0`+0xE4 (index des gestionnaires virtuels 0x13 + n des portes), `TWindowSub*`+0x20 :
  laissés (rôle « étape », nom vague).
- **Drapeaux non résolus** : `TObjEnemyCustom`+0x3A4 (bits 1, 0x20000, 0x1000000, 0x20000000 aux
  sens différents), `TObjMotion`+0xE8, `vt8C2735E8`+0x108 (bit 1 : porte ouverte ?), `TObjPlayer`
  +0x3B0 et +0x3CC, `vt8C26D23C`+0x2BC (bits 1 / 4 posés selon la race, mais réécrit par les
  commandes 6x10..6x12 du dragon).
- **Tableaux de paramètres initialisés au constructeur** (`vt8C27FAC0` 143 champs,
  `vt8C27350C`, `TItemReverseTechPart2`, `vt8C2734F0`) : un seul accès chacun, pas de rôle.
- **Composantes de vecteurs** : `triples.py` propose 50 noms ; presque tous faux (angles d'un
  autre usage, pas du type attendu, impasse `TObjPlayer`+0x39C). Un seul retenu.
- **`TParticleCtrl` +0x20..+0x28, +0x44..+0x4C** et **`TBoss2DeRolLe`** : calculs flottants
  dédoublés par Ghidra (P6.1) ; non résolus.
- **`TWindowDD`+0x28** : c'est `list_windows[1]` (tableau en +0x24 indexé par la profondeur) ;
  laissé anonyme. **`TObjWarpBoss`+0x184** : passé à `strcpy` et lu comme compteur : laissé.
- **Fenêtres réutilisées** : `TWindowSubComCard`+0x2C reçoit cinq fenêtres différentes ; laissé.

## 5. Patterns versés dans [45](45-codegen-patterns.md)

- **P2.11** (nouveau) : un flottant en argument variable part en 4 octets (`fmov frN,@-r15`), sans
  promotion ; preuve par essai (recompilation à l'octet de 8C0BA3BC, contre-épreuve `float` /
  `long` sur `tech_mental`) ; lecture du motif Ghidra `pfVar[-1] = (f32)s_LIBELLE`.
- **P6.1** (correction) : les artefacts `cVarN = '\0'` + `CONCAT44` existent dans 3 123 fonctions
  de l'export, dont des fonctions du cœur sans `fschg` ; dans 2 967 cas la première lecture suit
  un appel. Lire la branche `cVarN == '\0'`.
- Deux lignes ajoutées à l'index rapide.

## 6. Vérifications et auto-contrôle

```text
python3 build/p10-us5/chk.py                               # rows 427 bad 0
python3 build/p10-us5/mk.py                                # 1448 lignes
python3 tools/field_names.py && python3 tools/class_layouts.py   # x3
  field-names 4599eff8..  class-fields fd8e8504..  classes.h cc3651e5..  (identiques aux 3 tours)
  apres la retouche parallele de class_layouts.py par l'US4 (deux types u16 -> s16) :
  field-names 4599eff8..  class-fields d561aeae..  classes.h 06364bff..  (stables ; --check 0 erreur)
python3 tools/class_layouts.py --check   -> 75 423 assertions, 0 erreur ; redéfinitions 0 erreur
python3 tools/check_types.py             -> OK (0 erreurs)
```

**Indépendance vis-à-vis de l'export** : `build/p10-us5/rename_export.py` copie `build/decomp` et
y remplace, dans chaque méthode à `this` typé, `this->f_XXXX` par le nouveau nom (427 noms, 3 893
accès dans 843 fonctions) ; `field_names.py --decomp build/p10-us5/decomp-named --out
build/p10-us5/fn-named.csv` donne un fichier **identique à l'octet** à `symbols/field-names.csv`
(md5 4599eff8…).

**Aucun champ perdu** : les 1 435 lignes de départ sont toutes présentes avec le même nom ; les
427 lignes ajoutées sont toutes de provenance `analysis` et gardent le nom demandé.

**Auto-contrôle** (20 nouveaux noms tirés au hasard, graine 2026, relus contre le C et, pour
`glow_color_a`, le désassemblage) : **20/20**.

| Classe | Champ | Verdict |
|---|---|---|
| `TGroupEditor` +0x50 | `block_origin_y` | ✔ 8C08E308 : mot +8 du bloc courant |
| `TObjEneMe1Canadin` +0x4C0 | `glow_color_a` | ✔ 8C09141C : `ftrc` puis `shll16 ; shll8` (octet 24..31) |
| `TShopItemTecSequence` +0x30 | `buy_sell_menu` | ✔ 8C112F6C : entrées +0x10 / +0x18 (« Buy » / « Sell ») |
| `TTecLuker` +0x10C | `telepipe_area` | ✔ ctor : `get_current_map_area()` ; `telepipe_is_near(…, zone, …)` |
| `TWindowSubItem` +0x28 | `purpose_menu` | ✔ créé par 8C1A3C08 (« Purpose ») |
| `TFogEditor` +0x828 | `up_hold_frames` | ✔ 8C118434 : haut si compteur ≥ 5 |
| `TItemProUnit` +0x208 | `unit_modifier` | ✔ `item_unit_get_modifier` / `_set_modifier` |
| `TWindowOptionCtrl` +0x22 | `initial_sound_mode` | ✔ 8C22788C : `syCfgGetSoundMode` ; comparé en 8C2278E4 |
| `TWindowSubComCard` +0x38 | `card_preview` | ✔ 8C1D2C04 : 8C1D4B20 puis 8C1D497C |
| `TWindowFukidasi` +0x8C | `bubble_height` | ✔ 8C0E03C4 : y de l'entité + +0x8C |
| `TPlyPKEditor` +0x46 | `replace_char` | ✔ 8C23FF30 : `battle_rules_set_replace_char` |
| `vt8C271338` +0x28 | `technique_index` | ✔ 8C0AEC04 : `technique_names[+0x28]` |
| `TWindowKeyBoardSoft` +0x6E | `cursor_column` | ✔ 8C1E0280 : (0xE ; 3) ou (8 ; 6) |
| `TWindowFukidasi` +0x82 | `content_mode` | ✔ 8C0DFC88 : passe à 1 (symbol chat) |
| `TWindowSubSymbolChat` +0x5C | `cursor_window` | ✔ 8C1D26F0 : lit +0x72 / +0x74 de la fenêtre |
| `vt8C271234` +0x4C | `life_progress` | ✔ 8C0AB660 : destruction quand ≥ 1.0 |
| `vt8C270CA8` +0x20 | `edited_character` | ✔ 8C0990FC : 8C471400 en +0x20 |
| `TShopEquipmentSellWindow` +0x39C | `quantity_window` | ✔ 8C106E34 : `TWindowQuantity_ctor` |
| `vt8C26D0DC` +0x24 | `pad_port` | ✔ 8C040264 : `pad_peripherals[+0x24]` |
| `vt8C2710DC` +0xA0 | `camera_frame` | ✔ 8C0A53F4 : `njCameraMotion(+0xA0, …)` |

**Noms fragiles**, à relire en priorité :

- `sub_menu` (`TWindowSubComCard`+0x28, `TWindowSubSymbolChat`+0x40, `TWindowMakeTeam`+0x34) :
  le champ reçoit plusieurs menus selon l'étape ;
- `glow_color_*` (Canadine) : composition ARGB prouvée, rôle visuel (lueur) supposé ;
- `weapon_flags`, `chat_flags` : quelques bits seulement compris ;
- `TObjNpcBase` `register_index` / `quest_label`, `TOAttackableCol.quest_label`,
  `TOBind.register_index` : rôles déduits des arguments de `quest_get_register` /
  `TQuestThread_ctor` ;
- `has_rider`, `rider_timer`, `rider_pad` (`TBoss1Dragon`) et `received_action_x/z` ;
- `TItemEquipBase.timer_event_root`, `equip_model`, `equip_motion` ;
- `TEditor.move_speed`, `TCameraEditor.behaiv_type`, `TFogEditor.slider_index` ;
- `TRaderMapCore.marker_*` : la lecture montre que +0x98 est la première entrée d'un tableau de
  marqueurs (pas de 0x28) ; le nom existant `current_room_index` (+0x138, d'une phase antérieure)
  est alors probablement l'indice du marqueur du joueur local, à revoir.

## Commandes

```bash
python3 build/p10-us5/rank.py                      # classement (rank.txt, access.pkl)
python3 build/p10-us5/cls.py CLASSE                # champs d'une classe
python3 build/p10-us5/creators.py ADRESSE...       # sous-fenetres creees par une fonction
python3 build/p10-us5/notescan3.py                 # decalages cites dans les notes des lecteurs
python3 build/p10-us5/chk.py                       # controle des lots dec1..dec13
python3 build/p10-us5/mk.py                        # dec*.csv -> symbols/analysis-fields.csv
python3 tools/field_names.py && python3 tools/class_layouts.py && python3 tools/class_layouts.py --check
rm -rf build/p10-us5/decomp-named && cp -r build/decomp build/p10-us5/decomp-named
python3 build/p10-us5/rename_export.py && python3 tools/field_names.py --decomp build/p10-us5/decomp-named --out build/p10-us5/fn-named.csv
```

(`build/p10-us5/` n'est pas versionné ; `analysis-fields.csv` est la source de vérité.)
