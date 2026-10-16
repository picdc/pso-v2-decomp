# 20 — Noms des champs des classes (phase 5, chantier 1)

_2026-10-16. Tâches T002 à T004 de `specs/004-fields-data-units/tasks.md` (US1, FR-003, FR-004,
SC-001)._

Les layouts de la phase 4 (`docs/17-class-layouts.md`) donnaient à chaque champ un décalage, une
largeur et un type, mais un nom structurel `f_XXXX`. Ce chantier ajoute des noms tirés de preuves
indépendantes, sans modifier `classes.h` à la main :

| Fichier | Rôle | Écrit |
|---|---|---|
| `tools/field_names.py` | collecte des noms (8 sources), résolution des conflits, `--stats`, `--sample N --seed S` | à la main |
| `symbols/field-names.csv` | `class,offset,name,type,provenance,confidence,note` (357 lignes) | **généré** |
| `tools/class_layouts.py` | fusion : le nom remplace `f_XXXX`, type précisé si compatible, champ créé si les octets sont libres | modifié |
| `symbols/class-fields.csv`, `symbols/types/classes.h` | régénérés | **générés** |

Tous les chiffres ci-dessous sortent de `field_names.py --stats`, `class_layouts.py --stats`,
`--check` et des journaux Ghidra reproduits.

## Résultat

| Mesure | Avant | Après |
|---|---|---|
| champs nommés dans `class-fields.csv` (hors en-tête `TObject`) | 3 | **360** |
| dont nommés par `field-names.csv` | 0 | 357 (77 champs créés, 75 types précisés) |
| `class_layouts.py --check` | 0 erreur | 0 erreur (75 185 assertions gcc) |
| `data_tables.py --check` (US2, avec `data.h`) | — | OK (239 assertions) |

**SC-001 n'est pas atteint** : 357 noms au lieu de 500. L'échantillon (20/20 cohérents) est,
lui, au-dessus du seuil. Les sources qui restent possibles, et pourquoi elles ne rendent pas
plus, sont au § 6.

Remarque : avant ce chantier, `class-fields.csv` n'avait que 13 noms (10 de l'en-tête `TObject`
et 3 de `TItemObj`). La migration de la phase 4 (commit b548d6c) avait retiré de `objects.h` les
structures `TObjPlayer`, `TPlyItem`, `TItemList`… et, avec elles, leurs 16 noms écrits à la main
(`killer_entity_id`, `ply_item`, `shrink_size`…). Ces noms reviennent ici par la source `legacy`.

### Par source et par confiance (`python3 tools/field_names.py --stats`)

```text
field_names: 357 champs nommes
field_names: fonctions avec this (class_layouts): 5025
field_names: fonctions dont param_1 a une classe deduite des appels: 1543
field_names:   handler-flow      28  (certain 17, probable 11, speculative 0)
field_names:   newserv-struct    72  (certain 14, probable 58, speculative 0)
field_names:   send-flow          7  (certain 7, probable 0, speculative 0)
field_names:   legacy             8  (certain 5, probable 3, speculative 0)
field_names:   pso-gc-layout     67  (certain 35, probable 28, speculative 4)
field_names:   debug-label        7  (certain 0, probable 7, speculative 0)
field_names:   pointee-type     168  (certain 13, probable 155, speculative 0)
field_names: confiance certain=91 probable=262 speculative=4; nouveaux champs (hors class-fields) 77; conflits 11
```

Une ligne a une seule provenance : celle de la meilleure preuve. Quand d'autres sources
confirment le même nom, elles sont listées entre crochets en tête de la note (`[legacy]`,
`[send-flow]`…).

### Effet dans le C décompilé (copie `build/ghidra-p5-1`)

`ApplyTypes.java` puis `ApplyGlobals.java` appliqués sur la copie, puis export dans un dossier
temporaire. L'export « avant » est `build/decomp` (même état que la copie, fin de phase 4).

| Mesure sur l'export (19 276 fonctions, 54 fichiers) | Avant | Après | Écart |
|---|---|---|---|
| `->nom` avec un nom de `field-names.csv` (hors `flags`, `size`, homonymes de `TObject`) | 119 | **8 483** | +8 364 |
| noms distincts de `field-names.csv` présents | 25 | 186 | +161 |
| `->f_XXXX` | 42 824 | 34 863 | −7 961 |
| `field_0x…` | 1 880 | 1 879 | −1 |
| « Type propagation algorithm not settling » | 15 | 15 | 0 |

Journal de l'application :

```text
ApplyTypes: en-tetes analyses: 1325 structures, 3 unions, 10 typedefs (gestionnaire du programme: 2803 -> 2807 types)
ApplyTypes: tailles annotees conformes dans Ghidra: 1195, divergentes: 0
ApplyTypes: 4517 champs _pad_/_union_ de classes.h rendus indefinis
ApplyTypes: this type sur 4870 methodes (1108 structures), dont 0 declarees (this, ...) faute de prototype existant; 0 echecs
ApplyGlobals: 46 appliques {certain=29, probable=17}, 0 ignores {}
ExportDecomp: 19276 decompiled, 0 failed, 54 files
```

Les noms les plus fréquents : `pos_x` (1 375), `game_flags` (902), `pos_y` (878), `pos_z` (814),
`angle_y` (509), `phase` (452), `player` (416), `entity_id` (321), `particle_ctrl` (311),
`current_hp` (182), `stats` (144), `event_id` (139). Les noms de la classe de base des entités
(`vt8C26C7FC`) s'héritent dans plus de 600 structures, d'où l'effet.

## 1. Sources

`field_names.py` lit l'export C de Ghidra (`build/decomp/*.c`, types de `classes.h` appliqués),
`class-fields.csv`, `classes.h` (chaînes et bornes des niveaux), `commands.h`, `signatures.csv`,
`baserom.bin` et les 23 dumps. Les huit sources, dans l'ordre de confiance de R1 :

1. **`handler-flow`** — un handler typé (`sub6xXX_handler(G_… *cmd)`, `cmd_XX_handler(…, Pkt_… *pkt)`)
   copie `cmd->x` dans `obj->champ` (objet typé : `get_player_by_id`, `player_array`, `this`…).
   Nom = dernier membre du chemin (`pos.x` → `pos_x`). `certain` si copie directe, `probable` si
   une conversion intervient. Étendu aux **paramètres typés par structure** : un paramètre reçoit
   la même structure à tous ses sites d'appel (`&cmd->base`, `param_2 + 200`…) ; deux graines
   SH-4 documentées dans le script pour 6x70 :
   - `TObjPlayer_ctor2` 8C01EF50 garde `r6` dans `r14` (`mov r6,r14` en 8C01EF54) ; son seul appelant
     8C01E814, appelé par `sub6x70_handler` avec `&cmd->base`, lui passe ce pointeur en `r6` ;
   - 8C01B1AC alloue 0x490 octets, écrit 0x70 en +0 et 0x490 en +4, puis appelle
     `FUN_8c026b18(joueur local, buf + 8)` : le corps de 6x70 émis par le jeu.
   Les copies se font dans les deux sens (lecture dans les fonctions de création, écriture dans
   l'émetteur) et donnent `angle_x/angle_z`, `room_id`, `current_hp`, `bonus_hp_from_materials`,
   `player_flags`…
2. **`newserv-struct`** — un bloc du fichier personnage (`char_file_part1` = `PlayerInventory`
   0x34C + `PlayerDispData` 0xD0) est cherché dans le `TObjPlayer` local et dans `root_protocol`
   de chaque dump ; le décalage où le plus d'octets non nuls coïncident est retenu, puis chaque
   membre est vérifié dump par dump :

   | Classe | Bloc newserv | Décalage | Octets non nuls égaux |
   |---|---|---|---|
   | `TObjPlayer` | `PlayerVisualConfigV123` | +0x7E4 | 552/552 (23 dumps) |
   | `TObjPlayer` | `PlayerStats` | +0xC00 | 297/344 (`dfp` diffère toujours : rejeté) |
   | `TProtocol` | `PlayerInventory` | +0xAF4 | 1 768/1 788 (22 dumps) |
   | `TProtocol` | `PlayerStats` / `PlayerVisualConfigV123` | +0xE40 / +0xE64 | 329/329, 528/528 |

   Un membre est accepté s'il est égal dans au moins 2/3 des objets ; `certain` s'il est égal
   partout avec au moins deux valeurs distinctes. Les membres nuls partout sont acceptés en
   `probable` (position donnée par le bloc). Côté `TProtocol`, les noms sont préfixés `char_`
   (c'est `m_character_data` de pso-gc). Le pointeur `vt8C26D23C`+0x184 vaut `this + 0xC00` dans
   les 23 dumps : `stats`. Le bloc `PlayerDispData.config` de `TProtocol` (égal dans 9/22) est rejeté.
3. **`send-flow`** — le jeu remplit une sous-commande 6x sur la pile (`local_N = obj->champ`) puis
   appelle `send_6x` (8C036B84, 8C036BEC, 8C036C30). La constante écrite au premier octet donne la
   sous-commande, donc la structure (celle du handler typé du même numéro) ; le décalage du local
   donne le membre, dont la largeur doit être celle du local et du champ. Exemple :
   `vt8C26C7FC`+0x30 `enemy_index` (6x0A, 8C012E2C), `TOMineTrap`+0x392 `trap_number` (6x80).
4. **`legacy`** — les noms écrits à la main dans `objects.h` avant la migration (commit 408474b),
   avec leurs sources d'origine (revive, research, preuves `mwshc`), plus `TLockOnCursor`+0x40
   `entries` (`TLockOnEntry[4]`, octets sans champ de code). Les noms structurels de l'époque
   (`flags_e8`, `state_30a`, `flags_310`, `flags_350`) ne sont pas repris.
5. **`accessor`** — méthode `<Classe>_get_x`/`set_x` qui ne lit/écrit qu'un champ. **0 nom** :
   les rares accesseurs nommés (`TSocket_set_port`…) ont plus d'une instruction utile ; ils servent
   de vérification à la source suivante.
6. **`pso-gc-layout`** — membres de pso-gc au même décalage, vérifiés sur DC :
   - `TProtocol` +0xB120 : table `RECV_PACKET_HANDLERS` sans `handle_D8` (absent de DC v2) ; un
     emplacement est `certain` si `cmd_XX_handler` l'appelle et que son nom contient `XX` (35),
     `probable` s'il est entre deux emplacements vérifiés ; les `unusedN` sont écartés ;
   - `TProtocol` +0xA64..+0xAA0 : `smth`, `guildcard_tag`, `sub_version` (u16), `regist_state`,
     `connected`… : décalage DC = `m_character_data` (+0xAF4, dumps) moins la taille des membres
     qui suivent ; les 14 largeurs correspondent, `cmd_03` écrit `pkt->flag` dans `regist_state`
     et `cmd_04` écrit `guild_card_number` en +0xA70 ;
   - `TProtocol` +0x3024..+0x3107 : `serial_number_v1` … `access_key2` (`char[17|48|64|16]`),
     chaînes ASCII terminées dans 22/22 dumps (`"8F7A9197"`), puis `client_config_magic0/1` ;
   - `TSocket` (`vt8C26C494`) : `dst_port`, `src_port`, `sock_fd`, `is_invalid_packet`,
     `buffer_cleared`, `size`, `buffer_offset`, `stat_val`. Sur DC `m_src_addr` n'existe pas : les
     membres suivants gardent les décalages GC (largeurs DC conformes, méthodes `set_port`,
     `set_src_port`, `is_empty` déjà appariées).
7. **`debug-label`** — `njPrint`/`debug_printf` dont le format (lu dans l'image) commence par une
   étiquette (`"< SWITCH ID : %d"`, `"PLATE NUM : %d"`, `"< AREA NUM : %d"`) et dont l'argument
   correspondant est `this->champ`.
8. **`pointee-type`** — le champ contient toujours un objet d'une classe nommée : type `X *` du
   layout (`new X`/`X_create`), valeurs des dumps, ou valeur reçue d'une expression de classe
   connue (local typé, retour typé, `(X *)` cast). Nom = classe sans `T` ni `Obj`
   (`TParticleCtrl` → `particle_ctrl`, `TObjPlayer` → `player`) ; plusieurs champs du même type
   dans une chaîne sont numérotés (`particle_ctrl_2`). Source la plus abondante (168) ; elle
   décrit le contenu, pas le rôle.

### Classe de `param_1` hors méthodes

Ghidra ne type `this` que sur les méthodes. Pour les autres fonctions, la classe de `param_1` est
déduite des sites d'appel (`this`, variables typées, `player_array[i]`, retours typés) : ancêtre
commun des classes passées ; les sites non typés sont tolérés s'il y a au moins deux sites typés,
les `&local_xx` (appel mal décompilé) sont ignorés. 1 543 fonctions gagnent ainsi une classe. Un
accès brut `*(T *)(param_1 + 0xNN)` n'est retenu que si le champ existe à ce décalage avec la
même largeur.

## 2. Règles de résolution

- **Plusieurs noms pour un champ** : confiance maximale, puis rang de la source (handler-flow >
  newserv-struct > send-flow > legacy > accessor > pso-gc-layout > debug-label > pointee-type),
  puis nombre de preuves. Une règle de généralisation : `client_id` + `entity_id` → `entity_id`
  (newserv : les identifiants 0..11 des clients sont les identifiants d'entité des joueurs).
- **Un nom par chaîne** : un nom déjà pris le long d'une chaîne de classes (structures plates)
  est préfixé par le contexte de la commande (`intra_map_warp_pos_x`), numéroté (pointee-type) ou
  écarté.
- **Noms établis** : un nom qui ne vient pas de ce script (`objects.h`, preuves) n'est jamais
  remplacé (FR-004) ; `class_layouts.py` refait la vérification.
- **Noms rejetés** : `unknown*`, `unused*`, `param*`, `flag`, `size`, `header`, `data`, une lettre.
- **Largeur** : le type proposé doit avoir la largeur du champ ; il ne remplace qu'un type
  générique (`u32`, `void *`, `TObject *`, union de fait) ou devient un tableau de même taille.

## 3. Fusion dans `class_layouts.py`

`apply_field_names()` est appelé après le passage des dumps :

- le nom remplace `f_XXXX` ; la provenance devient `code+handler-flow` (etc.), la note commence
  par `{nom <source>/<confiance>: …}` et `{type A -> B}` si le type a changé ; dans `classes.h` le
  commentaire du champ devient `/* [probable] nom: handler-flow certain */` ;
- un nom sur des octets sans champ crée le champ (77 : bloc visuel du joueur, chaînes et données
  personnage de `TProtocol`, `entries` de `TLockOnCursor`) si les octets sont libres dans le niveau ;
- unicité vérifiée sur chaque chaîne de classes ; `char` ajouté aux types primitifs.

**Point fixe.** `field_names.py` lit `class-fields.csv` : il défait d'abord la fusion précédente
(nom remis à `f_XXXX`, type d'origine relu dans `{type A -> B}`, champs créés retirés mais gardés
comme alias pour lire un export déjà renommé).

**Correction après intégration (le pipeline n'atteignait pas de point fixe).** Quatre
reconstructions successives donnaient chaque fois un `field-names.csv` différent (5 lignes), pour
deux raisons :

1. *Notes auto-référentes* : la note citait la ligne C de l'export, qui contient le nom posé au
   passage précédent (`pTVar4->f_0360 = …` puis `pTVar4->animation_number = …`).
2. *Décisions qui basculaient* selon que l'export affiche le nom ou `f_XXXX` : `TObjPlayer`+0x570
   `flags` présent un passage sur deux ; `TObjPlayer`+0x5E0 `pos_x` / `intra_map_warp_pos_x`.
   Cause principale : `Layouts.member()` résolvait `flags` vers `TObject.flags` (le membre de
   l'en-tête, atteint en réalité par `obj.`), et le nombre de preuves (rang des noms) changeait
   avec l'affichage.

Correctifs :

- **Export canonique** (`canonicalize()`) : avant toute analyse, chaque `var->nom` dont le nom
  vient de ce script est réécrit en `var->f_XXXX` (offset résolu par la classe de `var`) ; les
  membres de `TObject` ne sont plus cherchés hors de `obj.`.
- **Notes canoniques** : adresse de fonction + membre de commande (`8C1F0A68
  G_IntraMapWarp_6x55.pos.x`, `8C012E2C send_6x 8C036B84 6x0A …+0x4 enemy_index`), sans texte C ;
  une seule preuve par source (la première dans l'ordre des adresses), sans compte ; les
  « autres noms » sans compte ; la note `pointee-type` par flot de valeur ne cite plus de fonction
  (le type posé fait apparaître d'autres affectations typées dans Ghidra).
- **Confiance sur l'offset, pas sur le texte** : `handler-flow` est `certain` si la largeur du
  membre de commande égale celle du champ du layout (avant : « pas de conversion dans le C », qui
  change une fois le type appliqué).
- **Preuve des dumps avant le flot de valeur** pour `pointee-type` (indépendante de l'export).
- Appels `(*this->handle_XX)(…)` reconnus (forme affichée une fois le champ typé `void *`, et
  appel coupé sur deux lignes).
- **Unions de fait** : `*(T *)obj->_union_XXXX` (ou `f_XXXX` une fois typé par un passage
  précédent) est lu comme un accès au champ si `T` a la largeur de l'union ; un `handler-flow`
  direct donne alors son type à l'union. Nécessaire parce que `vt8C26C7FC`+0x3C est devenu une
  union de fait (accès 2 et 4 octets) avec les bornes de fonctions de la phase 5 : il est de
  nouveau `pos_x` (`f32`), et 0x5E0 redevient `intra_map_warp_pos_x`.

**Vérification** (copie `build/ghidra-p5-1fix` de `build/ghidra`) : trois exports — `dec0`
(`classes.h` sans noms), `dec1` (`classes.h` du passage 5, noms appliqués), `dec2` (`classes.h`
issu de ce correctif) — et `build/decomp` du pipeline donnent le **même** `field-names.csv`
(`python3 tools/field_names.py --decomp DIR --out FICHIER`, md5 identiques, 365 noms) ; un
second tour `field_names.py` → `class_layouts.py` ne change ni `class-fields.csv` ni
`classes.h` ; `class_layouts.py --check` et `data_tables.py --check` passent.

**Deuxième correction (cycle de période 2 avec un export fixe).** Avec `build/decomp` inchangé,
la boucle `field_names.py && class_layouts.py` alternait entre deux états. Cause :
l'ensemble des noms connus pour la réécriture canonique venait du `class-fields.csv` courant. Un nom
affiché dans l'export mais remplacé au tour précédent (`TProtocol`+0xA6C `guildcard_tag` ↔
`player_tag`) n'était donc plus reconnu, et la preuve qu'il portait disparaissait. Correctifs :

- **Point fixe interne** : `collect()` refait l'analyse en ajoutant aux noms connus ceux qu'elle
  vient de produire et ses candidats non ambigus (un seul offset par niveau et par nom), jusqu'à
  ce que la sortie ne change plus (3 itérations, ~21 s). La sortie ne dépend plus de l'état de
  départ.
- **`flags` rejeté** (avec `flag`) : `TObjPlayer`+0x570 tiré de `G_WalkToPosition_6x40.flags`
  avait deux points fixes. Une fois affiché, `pTVar->flags` ne se distingue d'aucun autre champ
  inconnu, et le nom était de toute façon générique.

Critère vérifié : en partant de `class-fields.csv`/`field-names.csv` de `HEAD~1` et de `HEAD`,
quatre tours donnent les mêmes md5 (identiques entre les deux départs). Il y a 362 noms
(certain 93, probable 269), `--check` et `data_tables.py --check` passent, et le nouvel
échantillon `--sample 20 --seed 2026` est cohérent 20/20 (8 `pointee-type`, 5 callbacks
`TProtocol`, `pos_x`, `angle_y`, `event_id`, `intra_map_warp_angle_y`, `sock_fd`,
`char_proportion_x`, `extra_model`).

**Condition** : l'export lu doit avoir été produit avec le `classes.h` dont `class-fields.csv` est
sur disque (c'est le cas dans `rebuild.sh`), car la réécriture canonique ne connaît que les noms
de ce `class-fields.csv` et du `field-names.csv` précédent. Un nom plus ancien, absent des deux,
n'est pas reconnu. Exemple : `build/decomp` du passage 5 avec le `class-fields.csv` du passage 1 →
`TObjPlayer`+0x570 perdu. Dans ce cas, on obtient un passage transitoire de plus.

## 4. Échantillon relu (`python3 tools/field_names.py --sample 20 --seed 2026`)

| # | Champ | Nom | Source | Verdict |
|---|---|---|---|---|
| 1 | `TObjCityAirCar_Car`+0xAC | `particle_ctrl` | pointee-type (new TParticleCtrl) | cohérent |
| 2 | `TProtocol`+0xA70 | `guild_card_number` | handler-flow (cmd_04 `body.guild_card_number`) ; pso-gc concorde | cohérent |
| 3 | `TProtocol`+0xB1D0 | `handle_8A_lobby_name_packet` | pso-gc, appelé par `cmd_8A_handler` | cohérent |
| 4 | `TRaderMapCore`+0x1C0 | `rader_player_4` | pointee-type (18 dumps → `TRaderPlayer`) | cohérent (numéroté) |
| 5 | `vt8C271D40`+0x130 | `particle_ctrl` | pointee-type | cohérent |
| 6 | `TOMineTrap`+0x392 | `trap_number` | send-flow 6x80 `G_TriggerTrap` | cohérent |
| 7 | `TObjPlayer`+0x7E4 | `char_name` (`char[16]`) | newserv-struct, 23/23 dumps | cohérent |
| 8 | `vt8C26C7FC`+0x32 | `room_id` | handler-flow 6x70 (lecture et écriture) | cohérent |
| 9 | `vt8C26D23C`+0x19C | `bonus_hp_from_materials` | handler-flow 6x70 | cohérent |
| 10 | `TWindowSubAreaMap`+0x20 | `window_sub_area_map_disp` | pointee-type | cohérent |
| 11 | `TProtocol`+0x30E6 | `player_name` (`char[16]`) | pso-gc, chaîne dans 22/22 dumps | cohérent |
| 12 | `TWindowSubShortCut`+0x34 | `window_chat` | pointee-type (valeur typée) | cohérent |
| 13 | `TWindowKeyBoardHard`+0x7C | `window_key_board_base` | pointee-type (23/23 dumps) | cohérent |
| 14 | `TProtocol`+0xB1B4 | `handle_A5_recv_quest_info` | pso-gc, appelé par `cmd_A5_handler` | cohérent |
| 15 | `vt8C26C494`+0x2A | `is_invalid_packet` | pso-gc TSocket, largeur u8 | cohérent (probable) |
| 16 | `TProtocol`+0xB138 | `handle_01_recv_error` | pso-gc, appelé par `cmd_01_handler` | cohérent |
| 17 | `TObjPlayer`+0x817 | `version` (u8) | newserv-struct (1 valeur) | cohérent (nom newserv peu parlant) |
| 18 | `TAdFloorLoad`+0x24 | `particle_ctrl_2` | pointee-type | cohérent (numéroté) |
| 19 | `vt8C26C7FC`+0x68 | `angle_z` | handler-flow 6x70 `angle.z` | cohérent |
| 20 | `TKeyBoardControl`+0x2C | `window_key_board_soft` | pointee-type | cohérent |

**20/20 cohérents** (≥ 18 requis). Réserves : 8 noms sur 20 sont des noms de type (pointee-type),
justes mais moins informatifs qu'un rôle ; `version` reprend un nom newserv vague.

## 5. Conflits consignés (`--stats`)

```text
TObjPlayer+0x37C: floor retenu; area (handler-flow x1)
TObjPlayer+0x3B8: lock_on retenu; lock_on_cursor (pointee-type x1)
TProtocol+0xA70: guild_card_number retenu; guildcard_number (pso-gc-layout x1)
vt8C26C7FC+0x20: entity_id retenu; client_id (send-flow x42)
vt8C26C7FC+0x34: game_flags retenu; entity_flags (legacy x1)
vt8C26C7FC+0x3C: pos_x retenu; from_pos_x (handler-flow x3)
vt8C26C7FC+0x40: pos_y retenu; from_pos_y (send-flow x1)
vt8C26C7FC+0x44: pos_z retenu; from_pos_z (handler-flow x3)
vt8C26C7FC+0x64: angle_y retenu; angle (handler-flow x4)
vt8C26D6EC+0x88: event_id retenu; evt_no (debug-label x3)
TObjDoor+0x108: plate_num deja pris par vt8C26D6EC+0x90 (chaine de TObjDoor): ecarte
nom etabli: TItem+0xE8 item_id (objects.h+code) garde, mag_item_id (send-flow) ecarte
nom etabli: TItem+0x13C owner (objects.h+code) garde, player (pointee-type) ecarte
```

`class_layouts.py --stats` : 357 noms appliqués, 0 refusé. Noms à revoir : `TObjPlayer`+0x570
`flags` (membre `flags` de 6x40, générique) ; `vt8C26D23C`+0x308 `player_type` (nom côté joueur
d'un champ de la base commune joueurs/ennemis, comme en phase 4).

## 6. Impasses et limites

- **Objectif de 500 non atteint (357).** Ce qui a été mesuré puis abandonné :
  - propagation par copie entre champs (`A->x = B->nom`) : 6 champs seulement une fois les noms
    déjà pris écartés ; sinon elle nomme `pos_x` des sauvegardes de position (faux) ;
  - noms de paramètres propagés depuis `cmd->x` vers les setters : 3 champs, dont un faux
    (`amount` pour `current_hp`) ;
  - globales nommées recopiées dans des champs : 2 cas ;
  - `char_file_part2` (0x12D8 octets) : retrouvé dans aucun objet des dumps ;
  - émetteurs 6x hors méthodes : 204 des 268 sites d'envoi ont un `param_1` de classe inconnue
    même après l'inférence par les appels ;
  - accesseurs : aucun accesseur nommé à une seule instruction ;
  - paramètres des fonctions Katana (`njSetTexture(texlist)`…) : pas d'en-têtes SDK dans le dépôt,
    les noms viendraient de mémoire (non traçable) ;
  - tableaux copiés en boucle (états d'effets, `hold_state`, `telepipe` de 6x70) : non suivis
    (copies par pointeurs incrémentés dans l'export).
- **Signature Ghidra fausse** : `TObjPlayer_ctor2/3` reçoivent la structure en `r6` mais Ghidra
  l'appelle `param_2` ; la graine est donc posée à la main, justifiée par le code SH-4.
- **Accès `param_1[1].f_XXXX`** (objet typé par une base trop petite) : traduits par la taille de
  la base, puis rattachés à la classe de la méthode.
- **Dépendance à l'export** : les sources 1, 3, 7, 8 lisent `build/decomp` ; il faut relancer
  `field_names.py` puis `class_layouts.py` après une reconstruction (point fixe en 1 tour).

## Commandes

```bash
python3 tools/field_names.py                          # symbols/field-names.csv (~12 s)
python3 tools/field_names.py --stats                  # + comptes, conflits, blocs newserv
python3 tools/field_names.py --sample 20 --seed 2026  # échantillon (n'écrit rien)
python3 tools/class_layouts.py && python3 tools/class_layouts.py --check
python3 -I tools/data_tables.py --check               # data.h compile avec le nouveau classes.h
# mesure sur la copie (jamais build/ghidra)
S=<scratchpad>; R=$PWD
/opt/ghidra/support/analyzeHeadless build/ghidra-p5-1 psov2 -process baserom.bin -noanalysis \
  -scriptPath "$R/tools/ghidra" -postScript ApplyTypes.java "$R/symbols/types" "$R/symbols/signatures.csv" \
  -postScript ApplyGlobals.java "$R/symbols/globals.csv" "$R/symbols/types"
/opt/ghidra/support/analyzeHeadless build/ghidra-p5-1 psov2 -process baserom.bin -noanalysis -readOnly \
  -scriptPath "$R/tools/ghidra" -postScript ExportDecomp.java $S/after
```

Pour le pipeline (agent principal) : ajouter `python3 tools/field_names.py` avant
`class_layouts.py` dans `tools/rebuild.sh` (non fait ici : fichier hors périmètre).
