# 54 — Rôles des champs, suite (phase 12, chantier US3)

_2026-10-18. Chantier US3 de `specs/011-units-fields-feedback/` (SC-003). Copie Ghidra réservée :
`build/ghidra-p12-4` (non utilisée : tout le travail se fait sur l'export versionné et le
désassemblage)._

Suite de [26](26-field-roles.md), [33](33-field-roles-2.md), [38](38-field-roles-3.md) et
[44](44-field-roles-4.md). Même méthode : lecture du code, fusion comme source `analysis`, clé de
classe = nom de l'export ou `vt8CXXXXXX`, résolution par vtable. Deux sources nouvelles portent
l'essentiel du lot : les **notes des lecteurs** (décalages `+0xNN` cités dans
`analysis-names.csv`, dont ceux de la phase 11) et les **créations nommées** (champ qui reçoit le
résultat de `TWindowMenu_create_yes_no`, `TWindowMessage_create_fit_height`,
`TAttackTrace_Polygon_create`…).

| Fichier | Rôle | Écrit |
|---|---|---|
| `symbols/analysis-fields.csv` | 1 448 → **1 930** lignes (+482 ; une ligne corrigée) | à la main, assemblé par `build/p12-fields/mk.py` |
| `symbols/field-names.csv`, `class-fields.csv`, `types/classes.h` | régénérés, format inchangé | **générés** |
| `tools/class_layouts.py` | résolution par vtable des clés `vt8C…` de `field-names.csv` | à la main (§ 4) |
| `tools/field_names.py` | alias des « autres noms » testés le long des chaînes de classes | à la main (§ 4) |
| `docs/45-codegen-patterns.md` | P2.14 ajouté, une ligne d'index | à la main |

## Résultat

| Mesure | Avant (HEAD 9e95cd4) | Après |
|---|---|---|
| champs nommés (`field-names.csv`) | 1 900 | **2 331** (+431) |
| dont nouveaux champs de provenance `analysis` | — | **+430** |
| noms de type (`pointee-type`) remplacés par un nom de rôle | — | 55 |
| noms `analysis` corrigés | — | 1 (`TRaderMapCore.current_room_index`, § 3) |
| classes touchées | — | 250 |
| noms perdus | — | **0** (52 clés `vt8C…` re-clées sous le nom donné par l'US4, même nom) |
| noms retouchés par `field_names.py` (préfixe, numéro, nom suivant) | — | **0** |
| `class-fields.csv` | 6 902 champs | 6 902 champs ; 2 343 nommés (+430) ; colonnes `name`, `type`, `provenance`, `note` seulement |
| `class_layouts.py --check` | 0 erreur | **0 erreur** (75 178 assertions gcc ; redéfinitions 0 erreur) |
| noms refusés par `class_layouts.py` | 62 (clés `vt8C…` de classes nommées par l'US4) | **0** |

Le +1 hors `analysis` est `TTecGiFoie`+0x108 (`tec_gi_foie_eff`, `pointee-type`) : il vient de
la classe `TTecGiFoieEff` nommée en parallèle par l'US4, pas de ce chantier.

SC-003 : **+430 champs (objectif ≥ 400)** ; auto-contrôle **20/20** (§ 6) ;
`current_room_index` tranché (§ 3).

## 1. Méthode

Outils non versionnés dans `build/p12-fields/`, repris de `build/p10-us5/` (`rank.py`, `cls.py`,
`chk.py`, `mk.py`, `pat.py`, `body.sh`, `notescan3.py`, `argall.py`, `accessor.py`) et complétés :

- `combo.py` : pour chaque décalage cité dans une note de lecteur, la note et les quatre motifs
  d'accès les plus fréquents du champ ; c'est l'outil de la moitié du lot ;
- `getters.py` : champ affecté depuis un appel nommé, direct ou par une variable juste avant ;
- `clsx.py` : champs anonymes d'une classe avec leurs motifs d'accès ;
- `drawscan.py` : champ passé à `njSetTexture`, `set_texture_if_present`, `njCnk*Draw*`,
  `draw_object_motion_simple` ;
- `idscan.py` : champ passé à `get_entity_by_id` et voisines ;
- `counters.py` : champ incrémenté de 1 par `run_task` et remis à 0 par le constructeur ;
- `rename_export.py` : contrôle d'indépendance (§ 5), étendu aux noms changés.

Règles inchangées (docs 26 à 44) : pas de nom vague seul, nom unique le long des ancêtres et des
descendants (`chk.py`), largeur compatible, `probable`, note citant fonctions et adresses. Une note
de lecteur n'est jamais reprise sans relire les accès : elle peut parler d'un autre objet (§ 4).

## 2. Familles et part mécanique

| Source | Lignes | Exemples |
|---|---:|---|
| notes des lecteurs, relues dans le code | 230 | Dark Falz (`ambient_se_timer`, `not_floor_leader`, `zako_kill_count`, `next_minion_id`), De Rol Le (`flash_color_r..b`, `flash_intensity`, `flash_phase`), Monest (`max_flies`, `spawn_pending`, `spawn_interval`), clavier (`cursor_pos`, `text_length`, `candidate_index`, `pending_accent`, `key_layout`), radar, Vol Opt (`shake_timer`, `hold_duration`, volet `inset_depth` / `drop_depth`), Pan Arms (`side`, `other_half`, `hop_velocity_*`), mag (`motion_entry`, `rot_offset_*`, `anchor_*`) |
| créations nommées (`*_create`, `new`) | 95 (43 remplacent un nom de type) | `yes_no_menu`, `message_window`, `item_list`, `counter_camera` (vt8C27103C : caméra de comptoir des boutiques), `attack_trace`, `map_csn`, `quest_thread` |
| accesseurs (fonction courte nommée) | 31 (9) | `TObjAction.attribute_flags` (`entity_set_attribute_native/abeast/machine/dark`), `TSocket` (`dst_port`, `sock_id`, `packet_size`, `buffer_offset`, comme pso-gc), `TKeyBoardControl` (`base_keyboard`, `hard_keyboard`, `soft_keyboard`) |
| arguments d'appels nommés | 45 | `hit_list` (`int_list_clear` + `attack_probe_strike_at_point_listed`), `warp_texlist`, `demo_object` / `demo_motion`, `dark_falz` (`darkfalz_next_minion_ids`), `lock_switch_id` / `switch_id` |
| lecture de classes nommées en phase 11 | 33 | `TObjDubParts` (`part_index`, `part_point`), `TObjGyaranzoMine`, `TObjEneNanoDragoLaser` (`target_id`, `owner_id`), `TRadPtcl`, `TObjEneDubLaser` |
| compteurs d'images | 27 | `frame_count` (`run_task` += 1, constructeur = 0), `blink_counter` (`njSin(n << 10)`) |
| textures et modèles dessinés | 7 | `mine_object`, `mine_texlist`, `shot_texlist` |
| identifiants d'entité | 7 | `TItemEffHeaven` (`target_id`, `target`, `sphere_index`) |
| radar et candidats des documents | 7 | `TRaderMapCore.marker_color_a..b`, `TObjPlayer.death_task`, `hold_timer` |

| Nature de l'indice | Lignes |
|---|---:|
| lu dans le code : automates, comparaisons, compteurs, copies, notes relues | ~300 (62 %) |
| part mécanique : champ affecté par une création nommée ou passé à une fonction de rôle connu, compteurs | ~180 (38 %) |

## 3. `TRaderMapCore.current_room_index` : tranché

Le nom venait d'une phase antérieure (« indice de salle »). La lecture de
`TRaderMapCore_update` (8C102AAC) le contredit :

```c
this->current_room_index = 0xffffffff;          /* f_0138 = -1 */
pTVar1 = get_player_by_id(local_slot);
...
if (TObjPlayer_is_hidden(pTVar1) == 0) {
    this->marker_pos_x = pTVar1->pos_x; ...      /* marqueur 0 = joueur local */
    this->marker_client_id = local_slot;
    this->current_room_index = 0;                /* f_0138 = 0 */
```

+0x98 est la première entrée d'un tableau de marqueurs de 0x28 octets ; `TRaderMapCore_update_
orientation` (8C102170) centre le radar 8C4E6458 sur `(&+0x98)[f_0138 * 10]` ; 8C10195C passe
`&+0x98 + f_0138 * 10` à 8C102F24. Aucune autre écriture. **+0x138 est l'indice du marqueur du
joueur local (−1 sans joueur visible)** : ligne corrigée en `local_marker_index`.

Le même passage donne la couleur du marqueur 0 : +0xB0..+0xBC reçoivent l'entrée
`8C291200[slot * 4]`. La table, lue dans l'image, vaut (1;1;0;0), (1;0;1;0), (1;1;1;0),
(1;0;0;1) : rouge, vert, jaune, bleu en ARGB flottant, les couleurs des joueurs 1 à 4. D'où
`marker_color_a/r/g/b`. Le nom de fonction `rader_map_point_near_current_room` (8C103430) suit
l'ancien nom : à revoir par l'agent principal (fichier hors de ce chantier).

## 4. Impasses et corrections d'outils

### Impasses

- **Tableaux de quads** des écrans `TAd*` (`TAdDialing` +0x4C..+0x118, `TAdQuestVM`, `TAdVMPlayer`
  +0x1E0..) : blocs `NjsQuadTexture` remplis par le constructeur, sans rôle propre ; laissés.
- **Notes de lecteurs qui parlent d'un autre objet** : `TBoss4Zako`+0x3A8 (le compteur est celui
  du Dark Falz porteur), `TMainCursor`+0x34 (bit de l'entité visée), `TObjAction`+0x134..+0x17C
  (méthodes virtuelles, pas des champs). Refusées.
- **Notes contredites par les accès** : `TAdRicoRing` +0x20..+0x40 et `TAdTitle` +0x94/+0x98
  (calculs dédoublés par Ghidra, P6.1) ; `TObjEneRe4Sorcerer`+0x404 (« variante » mais
  incrémenté) ; `TOKurage`+0x104 / +0x11C (origine et position inversées dans la note : seul
  +0x11C, testé par `TOKurage_check_leash`, est nommé).
- **Triplet `TObjAction` +0x2F0..+0x2F8** : type / multiplicateur / durée d'un cinquième statut,
  lié au bit 0x4000 de `game_flags` et posé par le slot 65 (type 0x14) ; effet inconnu.
- **Structures imbriquées** : `TCameraCtrl` +0x30..+0x54 (le « comportement » r4 de
  `TCameraCtrl_apply_behavior_goal` n'est peut-être pas `this`), `TNpcPlayer` +0x8C..+0x94
  (contrôles meneur / PNJ).
- **Paires à rôle symétrique** : `TWindowSubStatus` +0x20..+0x3C (deux panneaux qui glissent vers
  leur cible), `TObjEnePanarms` +0x400 / +0x404 (les deux moitiés, côté 0 et 1), seconds
  `node_effects` de `TBoss4Type1/2` (nom déjà pris), deuxièmes traces d'attaque : laissés.
- **Propriétaire ou cible ?** `TPhotonLaser`+0x38C, `TTecReverser`+0x10C, `TObjEneBm5Wolf`+0x3FC.
- **Noms de type « certain »** : `TWindowChat`+0x24, `TWindowCtrl`+0x48 / +0x70 gardent leur nom
  `pointee-type` (la confiance passe avant la provenance dans `field_names.py`) ; les trois lignes
  ont été retirées.

### `class_layouts.py` : clés `vt8C…` résolues par vtable

`field-names.csv` est clé par le nom de classe **de l'export**. Une vtable nommée depuis l'export
(ici, en parallèle, par l'US4) garde sa clé `vt8C…`, que `apply_field_names` ne reconnaissait pas :
62 noms étaient refusés, dont 14 de ce chantier. La clé est maintenant traduite par
`vtable_class_names()` (déjà utilisée pour les types prouvés) quand elle n'est pas une classe
connue. Effet : 0 refus ; sans effet quand l'export est à jour.

### `field_names.py` : alias des « autres noms » le long des chaînes

`canonicalize` refait d'un nom de l'export un `f_XXXX`. Pour un nom concurrent (« autres noms :
window_menu (pointee-type) »), il sautait l'alias si le nom était retenu **n'importe où**.
`window_menu` étant retenu par d'autres classes, un export d'un tour en retard qui montrait encore
`this->window_menu` perdait le flot de valeur : 7 champs changeaient de note et de type entre deux
tours. Le test se fait maintenant le long des ancêtres et descendants du champ (le cas qui l'avait
motivé, phase 7, `angle` de vt8C26C7FC et `TObjPlayer.angle`, est sur la même chaîne).

## 5. Vérifications

```text
python3 build/p12-fields/chk.py                 # rows 482 bad 0
python3 build/p12-fields/mk.py                  # 1930 lignes
cp build/p12-fields/field-names.before.csv symbols/field-names.csv   # depart = HEAD
python3 tools/field_names.py && python3 tools/class_layouts.py       # x3
  field-names aad20bbc  class-fields ca891007  classes.h 5ec775b8   (identiques aux 3 tours)
python3 tools/class_layouts.py --check          # 75 178 assertions, 0 erreur ; redefinitions 0
```

**Indépendance vis-à-vis de l'export** : `rename_export.py` copie `build/decomp` et y remplace,
dans chaque méthode à `this` typé, `this->f_XXXX` **et** `this->ancien_nom` par le nom nouveau ou
changé (529 noms, 3 676 accès dans 1 108 fonctions) ; `field_names.py --decomp
build/p12-fields/decomp-named` donne un fichier **identique à l'octet** à
`symbols/field-names.csv` (md5 aad20bbc…).

**Aucun champ perdu** : les 1 900 lignes de départ sont toutes présentes (52 re-clées de `vt8C…`
vers le nom de classe de l'US4, même nom) ; 56 changent de nom (55 noms de type remplacés, la
correction du § 3) ; `class-fields.csv` garde ses 6 902 champs et ses 1 913 noms.

`tools/check_types.py` est en échec (286 erreurs « type inconnu vt8C… ») : ce sont les signatures
des classes renommées en parallèle par l'US4, pas ce chantier ([1] en-têtes : 0 erreur).

## 6. Auto-contrôle

20 lignes nouvelles tirées par `random.seed(2026); random.sample(lignes, 20)` sur les 481 lignes
`dec1..dec22`, relues contre l'export et, pour `velocity_x`, le désassemblage : **20/20**.

| Classe | Champ | Verdict |
|---|---|---|
| `TItemMagSub` +0xA4 | `follow_pos_x` | ✔ 8C1F2440 : `vec3_lerp_in_place(cible, &f_00A4, …)` ; 8C1F2900 `njTranslateEx(&f_00A4)` |
| `TObjVoloptShutter` +0x28 | `anim_step` | ✔ 8C15B514 : 0 descend +0x2C jusqu'à −3, puis 1 descend +0x30 jusqu'à −18 |
| `TObjPlayer` +0x784 | `attack_hit_targets` | ✔ 8C1EB3A8 : 11 paires copiées depuis `&f_0784` dans la commande 6x46 |
| `TSocket` +0x2E | `buffer_offset` | ✔ 8C010778 `+= 1` ; 8C010768 `this + f_002E + 0x74` |
| `TWindowGetComCard` +0x24 | `yes_no_menu` | ✔ 8C2099F8 : `TWindowMenu_create_yes_no` |
| `TRadPtcl` +0x38 | `particle` | ✔ 8C107908 : `TParticleCtrl_set_position(f_0038, …)` |
| `TItemMagSub` +0x30 | `texlist` | ✔ 8C1F27E8 : `set_texture_if_present(f_0030)` |
| `TObjCMName` +0x20 | `edited_name` | ✔ 8C09A4F0 : `strncpy(…, f_0020, 0xC)` et texte du clavier |
| `TObjEneDD_ST` +0x3B8 | `target_point_z` | ✔ 8C05C500 : mot +8 du vec3 copié |
| `TDuelEffectNumber` +0x30 | `frame_count` | ✔ 8C259F94 : `+= 1`, destruction à 30 |
| `TObjItemOKWindow` +0x68 | `message_window` | ✔ 8C1748C8 : `TWindowMessage_create_fit_height` |
| `TShopJudgmentItemWindow` +0x158 | `item_list` | ✔ 8C19BA64 : `TWindowMenuIconLine_create_list` |
| `TItemDrop` +0x20 | `shuffled_table` | ✔ 8C218E2C : `shuffled_init_table_create(8C341DBC)` |
| `TWindowSubMagPhoton` +0x69 | `cursor_column` | ✔ 8C23B844 ±1 / ±3 ; 8C23BA30 case `8C2ED743[f_0069]` |
| `TBoss4Zanzo` +0x38 | `zanzo_motion` | ✔ 8C1B3724 : 3ᵉ argument de `draw_object_motion_simple` |
| `TObjEneBeast` +0x3C4 | `attack_trace` | ✔ 8C0E54AC : première des deux `TAttackTrace_Polygon_create` |
| `TJudgmentSequence` +0x30 | `counter_camera` | ✔ 8C188370 : `vt8C27103C_create(3)` (`camera_set_mode(6)` en 8C0A4D2C) |
| `TItemEffHeaven` +0x28 | `sphere_index` | ✔ 8C1C6304 : sphère `+0xDC + 0x1C + f_0028 * 0x2C` de la cible |
| `TObjEneNanoDragoBeam` +0xF0 | `velocity_x` | ✔ 8C0C6E18 `njSubVector` / `njScalor` ; 8C0C7088 `njAddVector(this+0xE4, this+0xF0)` (P2.14) |
| `TObjDFDemo3` +0xA0 | `demo_motion` | ✔ 8C229A18 : `motions[0x58].motion` |

Le tirage a fait ajouter `TObjEneDD_ST.target_point_y` (+0x3B4), composante manquante du même
vec3.

**Noms fragiles**, à relire en priorité :

- `frame_count` (27 lignes) : compteur de vie le plus souvent, mais quelques classes peuvent le
  remettre à zéro ailleurs (notes « n lect. » du layout) ;
- `counter_camera` : rôle déduit de `vt8C27103C_create` (`camera_set_mode(6)`, copie position et
  cible), la classe elle-même reste anonyme ;
- `TObjEnemy.phase_timer` (+0x358, 148 accès) : usage majoritaire de minuteur, mais Dubchik et
  Vol Opt s'en servent aussi d'indice de particule ;
- `TObjAction.attribute_flags` : réécrit par les commandes 6x10..6x12 du dragon (docs/44) ;
- `vt8C2710A8` / `vt8C271144` `zoom_distance` (caméras de débogage, manettes 2 et 3) ;
- `TRaderMapCore.marker_color_*` : ordre ARGB déduit de la table, le lecteur des marqueurs n'est
  pas relu.

## Commandes

```bash
python3 build/p12-fields/rank.py                       # access.pkl, rank.txt
python3 build/p12-fields/notescan3.py symbols/analysis-names.csv > build/p12-fields/notescan.txt
python3 build/p12-fields/combo.py build/p12-fields/notescan.txt 0 60
python3 build/p12-fields/getters.py ; python3 build/p12-fields/argall.py
python3 build/p12-fields/chk.py && python3 build/p12-fields/mk.py
python3 tools/field_names.py && python3 tools/class_layouts.py && python3 tools/class_layouts.py --check
rm -rf build/p12-fields/decomp-named && cp -r build/decomp build/p12-fields/decomp-named
python3 build/p12-fields/rename_export.py
python3 tools/field_names.py --decomp build/p12-fields/decomp-named --out build/p12-fields/fn-named.csv
```

(`build/p12-fields/` n'est pas versionné ; `analysis-fields.csv` est la source de vérité.)
