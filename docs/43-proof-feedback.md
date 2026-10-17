# 43 — Retour des preuves dans les symboles (phase 10, US4)

_2026-10-17._

Les sources recompilées à l'octet (`tests/mwshc/`) contredisaient des symboles générés. Les
contradictions étaient consignées dans [24](24-matching.md), [28](28-units.md),
[31](31-units-2.md) et [36](36-units-3.md), sans être reportées. Ce document les inventorie
toutes, avec leur statut. Règle (FR-003) : une preuve à l'octet prime sur toute autre source.
Aucune sortie n'est éditée à la main : chaque correction passe par un générateur ou un fichier
d'entrée versionné.

## Résultat

| Mesure | Valeur |
|---|---:|
| Contradictions inventoriées (docs 24, 28, 31, 36, plus [45] P2.4 et P4.13) | 68 |
| … corrigées en phase 10 dans un générateur ou un fichier d'entrée | 32 |
| … déjà corrigées par un générateur d'une phase antérieure (vérifiées) | 17 |
| … proposées (noms d'analyse, appliqués par l'agent principal) | 5 |
| … transmises à un autre chantier (champs : US5 ; slots : US3 ; vtables) | 5 |
| … écartées avec raison | 9 |
| Part corrigée dans un générateur, sur les 63 contradictions de symboles | **48 / 63 = 76 %** ; **53 / 63 = 84 %** une fois les 5 propositions de noms appliquées |
| Signatures `proof` dans `signatures.csv` | 2 100 (1 594 `certain`, 506 `probable`) |
| … dont nouvelles (fonctions sans signature avant) | ≈ 1 420 |
| Accord de l'analyse avec les preuves, types des paramètres lus | 98,0 % → **99,2 %** |
| … types étroits (`s8/u8/s16/u16`) prouvés retrouvés par l'analyse | 139/147 → **145/147** |
| Débuts de fonctions ajoutés (`function-bounds.csv`, règle `proof`) | 14 |
| Globales : types corrigés / nouvelles | 2 / 4 (5 lignes absorbées dans une structure) |
| Patterns versés dans [45] | P2.12, P8.8 (nouveaux) ; P2.4 (contradiction close) |

Les 63 « contradictions de symboles » excluent 5 lignes qui ne visent aucun symbole : 24-8, 28-1b,
28-6, 28-7 et P4.13 (voir l'inventaire).

## 1. Signatures : `symbols/proof-signatures.csv`

### Choix : fichier généré, pas écrit à la main

Les prototypes sont déjà dans les preuves. Les recopier à la main créerait une seconde source
qui vieillit. `tools/proof_signatures.py` lit donc les sources, sans compiler. Il tourne dans
`tools/rebuild.sh` juste avant `gen_types.py`. Il ne lit que `tests/mwshc/` : sa sortie ne dépend
pas des noms de l'export. Le même passage de `rebuild.sh` lance `tools/run_proofs.sh`, qui échoue
si une preuve ne correspond plus. Le fichier lu est donc toujours celui d'une preuve conforme.

Deux sortes de lignes :

| Sorte | Origine | Ce qui est prouvé | Confiance |
|---|---|---|---|
| `def` | la définition qui suit `// @addr` | arité, types des paramètres **lus**, retour | `certain` (`probable` si le corps est vide) |
| `decl` | une déclaration liée par `// @sym ADDR nom`, appelée par une fonction prouvée ; méthodes `@sym Classe::m`, constructeurs `Classe::__ct`, slots `virtual R vNN(…)` d'une classe liée à sa vtable | arguments posés par l'appelant : **borne inférieure** de l'arité | `probable` |

Le lecteur développe les macros (`WEAPON_CREATE`, `OBJ_CREATE`, `REMOTE_PLAYER_HANDLER`…),
reconnaît `static`, les listes d'initialisation des constructeurs et le drapeau caché des
destructeurs (P2.6). Les types sont ramenés au vocabulaire de `base.h` (`unsigned short` → `u16`,
`long` → `int`, `char *` reste `char *`). Les pointeurs gardent le nom de la preuve.

Pièges rencontrés, et règles qui en découlent :

- **Corps vide** : les familles générées écrivent `extern "C" void f(void) {}`. Le code d'une
  fonction vide ne dit rien de ses paramètres. Une telle ligne ne remplace jamais une signature ;
  sans paramètre ni `this`, elle ne signe rien (218 cas).
- **Arguments relayés sans code** (nouveau pattern [45 P2.12](45-codegen-patterns.md)) :
  `TItemShootParticle_create` est déclaré avec 1 paramètre et lit r4..r6 et fr4. Une déclaration
  ne signe une fonction sans signature que si l'appelé ne lit pas plus de registres ni de mots de
  pile que déclaré (flot de `infer_signatures.py`, `build/signatures/flow.pkl`) : 8 refus.
- **Callbacks** : une fonction seulement référencée par son adresse (`(void *)FUN_8c1c65c0`) est
  déclarée `()` sans valeur : ignorée (20).
- **Bouche-trou de slot** : `virtual void vNN();` sert à placer les slots suivants : ignoré.
- **Pointeur ou entier** : les octets ne distinguent pas un pointeur d'un entier de 32 bits. Un
  `long` de la preuve ne remplace pas un pointeur ou un signe lus dans le code. Un pointeur de la
  preuve ne remplace pas un type étroit lu dans le code : `unit_8C1A7764.cpp` déclare `void *p`
  et le passe à `char_class_sanitize`, qui fait `exts.b r4`.
- **SDK** : une déclaration ne signe pas une fonction du SDK (SHC) sans signature : ses prototypes
  viennent des en-têtes du SDK (17 cas).
- **Variadiques** : le format CSV ne sait pas dire que le dernier paramètre nommé passe sur la
  pile (P2.2) : `njPrint`, `sprintf` écartées.

### Fusion (`tools/gen_types.py`)

`proof_signatures()` passe après toutes les autres sources. Une `def` remplace la signature
existante, quelle que soit sa provenance. Une `decl` ne remplace qu'une signature `analysis` et
garde ses paramètres en plus. Le nom est celui de la fonction à cette adresse dans la passe
courante. L'ancienne signature reste dans la note (`avant: … [provenance]`).

| Bilan de la fusion | Lignes |
|---|---:|
| `def` : nouvelle signature | 1 167 |
| `def` : remplace une signature `analysis` (types ou noms de paramètres) | 142 |
| `def` : identique à la signature existante (analysis, newserv, solo-enhancement) | 308 |
| `decl` : nouvelle signature (flot conforme) | 253 |
| `decl` : remplace / identique à une signature `analysis` | 162 / 68 |
| écartées : pas de fonction à cette adresse (débuts ajoutés en §4, signés au passage suivant) | 50 |

`tools/ghidra/ApplyTypes.java` ne renomme pas une fonction d'après une ligne `proof` (comme pour
`analysis`) : le nom de la colonne est celui de l'export précédent.

`tools/signatures/synth.py` ignore les lignes `proof` (sauf celles qui remplacent une signature
newserv ou manuelle). L'analyse reste ainsi indépendante des preuves : son accord avec elles se
mesure (§2), et le point fixe est atteint (`infer_signatures.py --check` : identique au second
passage ; le seul écart du premier venait du nouveau type de `pad_system`).

## 2. Règle P2.4 dans `tools/signatures/synth.py`

[30](30-signatures.md) §1 disait : « un `exts.w` dans l'appelé désigne un paramètre `int` ». La
preuve `units/TSwitch.cpp` (8C03D33C) montre l'inverse : l'appelé étend lui-même un paramètre
étroit qu'il utilise ; l'appelant n'étend que pour élargir vers un `int`
([45 P2.4](45-codegen-patterns.md#p24-extension-des-short-et-des-char)). Deux règles changent :

1. **Appelé** : une seule sorte d'extension (`exts.w`, `extu.w`, `exts.b`, `extu.b`) appliquée au
   registre du paramètre, non déréférencé → `s16`/`u16`/`s8`/`u8`.
2. **Appelants** : s'ils étendent tous, le paramètre est un `int` (valeur étroite promue). Le type
   étroit n'est gardé que si l'appelé se borne à ranger la valeur à la même largeur.

Mesure sur les fonctions prouvées non triviales signées par l'analyse (423), outil de mesure
dans le bloc-notes de la session (non versionné), même entrée avant et après :

| | Avant | Après |
|---|---:|---:|
| Arité identique à la preuve | 423/423 | 423/423 |
| Types des paramètres lus concordants | 637/650 (98,0 %) | **645/650 (99,2 %)** |
| Paramètres étroits prouvés, retrouvés | 139/147 | **145/147** |
| Types étroits donnés par l'analyse, justes | 139/141 | 145/147 |
| Retour vide / non vide concordant | 419/423 | 419/423 |

Restent : `switch_flag_is_set_current_floor` (r4 passé tel quel à un `int` de l'analyse) et
`shop_text_parser_putc` (`s8` non étendu par l'appelé). Les deux « faux étroits » de l'après
(`player_get_level_delta`, `class_get_exp_for_level`) sont des imprécisions **de la preuve** :
elle déclare `void *p` et passe `p` à `char_class_sanitize` (8C02C30C : `exts.b r4,r1`). Sur
`signatures.csv` fusionné : 2 239/2 241 types concordants, 183/183 étroits.

[30](30-signatures.md) §1 et son tableau portent une note de correction.

## 3. Globales (`symbols/globals.csv`, `symbols/types/globals.h`, `tools/check_globals.py`)

Pattern [45 P8.8](45-codegen-patterns.md) : mwshc donne à chaque globale son littéral ; une seule
base suivie de déplacements trahit une structure.

| Adresse | Avant | Après | Indices |
|---|---|---|---|
| 8C42D600 | `game_mode` u32, puis 4 globales `next_game_mode`, `return_sequence`, `next_sequence`, `game_mode_exit_request` | `game_mode` : `GameModeState` (0x14) ; les 4 lignes deviennent des champs | 19 chargements de 8C42D600, 0 littéral 8C42D604..610, accès `@(4..16,Rn)` ; preuve `unit_8C17BE60.cpp` |
| 8C42D6A0 | `pad_peripherals` : `PdsPeripheral *[4]` | `pad_system` : `PadSystem` (0x14C) = 4 pointeurs, 4 drapeaux +0x10, 4 `PadButtons` de 0x3C en +0x20, clavier +0x110 | `pad_states_clear` 8C01D9DC, 8C01DA7C ; `include/game.h` lit +0x28 et +0x110 |
| 8C4794F0 | — | `weapon_render_mode` u32 | écrit 0 par 8C075A8C, comparé à 1, 2, 3 par 45 slots 57 d'armes |
| 8C291C20 | — | `spread_needle_shot_angles` s32[5] | {0, ±0x888, ±0x11C7}, lu par `TItemWpnSpreadNeedle_v49` |
| 8C4ED1C0 / 8C4ED1C4 | — | `npc_b00_rel`, `npc_b00_texlist` | chargés en 8C1A43A0 (`npc_b00_data.rel`, `n_b00_body.pvm`), libérés en 8C1A43E4 |

`check_globals.py` vérifie maintenant les plages des champs d'une globale structurée (clé
`'game_mode.mode'`…) ; les plages des 5 anciennes globales y sont reportées.

## 4. Bornes (`tools/function_bounds.py`, `symbols/function-bounds.csv`)

Nouvelle règle `proof` : une adresse étiquetée `// @addr` dans une preuve est un début de fonction
(provenance `proof`, `certain`). `--check` refuse une ligne dont l'adresse n'est plus étiquetée.
14 lignes : les 11 fonctions non bornées de [31] et [36] (8C0EF764, 8C0EFBBC, 8C0F0014, 8C122EB0,
8C122EBC, 8C1A6AD8, 8C2214C4, 8C221500, 8C223924, 8C223A8C, 8C258754), plus 8C1797BC, 8C25E998
et 8C25E9A4 (preuves de la phase 10). Ghidra les crée au prochain `rebuild.sh`.

## 5. Champs et classes

`tools/class_layouts.py` (fichier de l'US5, modification minimale signalée) : deux entrées de
`PROOF_TYPES`, `TObjEneDD` +0x390 `s32` et `TItemEquipBase` +0x142 `s16` (lu par `mov.w ; exts.w`
vers un `int`). `class-fields.csv` et `classes.h` sont à régénérer par `class_layouts.py`.

## Inventaire

Statuts : **C** corrigée en phase 10 ; **D** déjà corrigée par un générateur (vérifiée ce jour) ;
**P** proposée (`build/p10-us5/analysis-name-fixes.csv`) ; **T** transmise ; **E** écartée.

| # | Source | Contradiction | St. | Générateur / fichier | Vérification |
|---|---|---|---|---|---|
| 24-1 | [24] 1 | `vt8C26C7FC.game_flags` f32 → u32 | D | `class_layouts.py` `PROOF_TYPES` | `class-fields.csv` : u32 |
| 24-2 | [24] 2 | `player_type` +0x308 s16 | D | idem | s16 |
| 24-3 | [24] 3 | `TItemEquipBase.f_0140`, `CSorcer.f_0238`, `Psychowand.f_0234` s16 | D | idem | s16 ×3 |
| 24-4a | [24] 4 | `TObjEneMe1CanadinLeader.f_04EC` s32 | D | idem | s32 |
| 24-4b | [24] 4 | `TObjEneDD.f_0390` s32 | C | `class_layouts.py` `PROOF_TYPES` | entrée ajoutée ; régénération à faire |
| 24-5a | [24] 5 | `TItemProShieldModel_draw_model` 2ᵉ paramètre `int` | D | `infer_signatures.py` | `int arg2` |
| 24-5b | [24] 5 | +0x142 s16 | C | `PROOF_TYPES` (`TItemEquipBase` +0x142) | idem |
| 24-6 | [24] 6 | noms de classe en double | D | `class_hierarchy.py` | 0 doublon dans `class-hierarchy.csv` |
| 24-7 | [24] 7 | 8 fonctions de petites structures préfixées d'une classe | D | `analysis-names.csv` | `vec3_clear`, `byte4_clear`, `countdown_tick`, `tech_levels_clear`, `clear_entries_8x5`, `s16x2_u32_clear/_ctor`, `clear_bytes_1C_1D` |
| 24-8 | [24] 8 | niveau d'optimisation (docs 07/11/14) | E | — | énoncé de documentation ; synthèse [45] P3.7 |
| 24-9 | [24] 9 | 8C05B4C8 mal préfixée (`TObjEneBm3FlyNest_v95`) | D | `pso_gc_match.py` / `slot-names.csv` | `TObjEneDD_update_collisions` (slot 95 de 8C26DCDC) |
| 28-1a | [28] 1 | `TItemObject` +0x138, +0x13C absents | T | US5 (champs) | absents de `class-fields.csv` |
| 28-1b | [28] 1 | `~TItemObject` inline dans les filles | E | — | fait de source ; aucun symbole ne le contredit |
| 28-2a | [28] 2 | slot 48 de `vt8C26E5CC` (Vec3 *, long, long, long), rend une valeur | C | `proof_signatures.py` (slots `vNN`) | `int vt8C26E5CC_v48(this \| void * pos \| int a \| int b \| int c)` |
| 28-2b | [28] 2 | slot 33 rend une valeur | C | idem | `int vt8C26E5CC_v33(this)` |
| 28-2c | [28] 2 | slot 23 appelé sans argument | E | — | `virtual void v23();` indiscernable d'un bouche-trou de slot (P2.12) |
| 28-2d | [28] 2 | champs +0x38, +0x1BC, +0x1C0, +0x1D4, +0xE6 des armes | T | US5 | absents de `class-fields.csv` |
| 28-3a | [28] 3 | `FUN_8c04aafc` short 2ᵉ | C | `proof_signatures.py` | `entity_add_hp(void * p \| s16 n)` |
| 28-3b | [28] 3 | `FUN_8c04ac08` short 2ᵉ | C | idem | `entity_add_tp(TObjPlayer * p \| s16 n)` |
| 28-3c | [28] 3 | `FUN_8c0344f0` short 2ᵉ | C | idem | `cnk_scroll_uv_by_texture_id(void * \| s16 \| int \| int)` |
| 28-3d | [28] 3 | `FUN_8c075444` entiers | C | idem (méthode `@sym Classe::m`) | `player_learn_technique(TItemObject * this \| int \| int)` |
| 28-4a | [28] 4 | globale 8C4794F0 sans nom | C | `globals.csv` | `weapon_render_mode` |
| 28-4b | [28] 4 | 8C291C20 sans nom | C | `globals.csv` | `spread_needle_shot_angles` s32[5] |
| 28-4c | [28] 4 | 8C4ED1C0 / 8C4ED1C4 sans nom | C | `globals.csv` | `npc_b00_rel`, `npc_b00_texlist` |
| 28-4d | [28] 4 | 8C4ECFD4 sans nom | D | `globals.csv` | `quest_col_root` |
| 28-5 | [28] 5 | `TObjControl` sizeof 0x24 | D | `class_layouts.py` | `// size 0x24` |
| 28-6 | [28] 6 | `FUN_8c17302c` | E | — | « ce n'est pas une contradiction » ([28]) ; signée par preuve (`float_step_toward`) |
| 28-7 | [28] 7 | `current_area` | E | — | idem ([28]) |
| 31-1 | [31] 1 | `pad_peripherals` lu comme une structure | C | `globals.h`, `globals.csv` | `pad_system` : `PadSystem` ; `check_globals` 0 |
| 31-2a | [31] 2 | `vt8C275348` racine, vptr +0x14, delete = free9 | D | `class_hierarchy.py` | `root`, `certain` ; nom de 8C011ED8 en 36-f1 |
| 31-2b | [31] 2 | `vt8C272C8C` racine, vptr +4 | D | idem | `root` |
| 31-3 | [31] 3 | `TTecSlicer_create` : un paramètre, rend l'objet | C | `proof_signatures.py` | `TObject * TTecSlicer_create(void * p)` |
| 31-4 | [31] 4 | `weapon_get_node_world_point` rend une valeur | C | idem | `int …(vt8C26E5CC * this \| void * \| int \| void *)` |
| 31-5 | [31] 5 | `TItemTimer` : tâche créée sous la cible | C | idem | `TItemTimer_ctor(this \| TObject * t \| void * f \| int n)` |
| 31-6a | [31] 6 | `TLockOnCursor` en +0x3B8 du joueur | D | `class_layouts.py` | `TObjPlayer.lock_on` |
| 31-6b | [31] 6 | slot 80 (+0x148) | T | US3 (slots) | `vt8C26D23C_v80` sans rôle |
| 31-7a | [31] 7 | `TBinModel_load_bml` : 6 arguments | C | `proof_signatures.py` | 6 paramètres ; flot : r4..r7 + 2 mots de pile |
| 31-7b | [31] 7 | `TBinModel_load_file_list` : 7 | C | idem | 7 paramètres |
| 31-8 | [31] 8 | `THunterGuildSeqOnlineTask_dtor` (8C052284) = dtor de `vt8C26D6EC` | P | `analysis-name-fixes.csv` | cause : `classes.csv` → `vtables.csv` → `pso_gc_match.py` |
| 31-9a | [31] 9 | `FUN_8c074e8c` / `FUN_8c074ef8` short → short | C | `proof_signatures.py` | `s16 …(s16 slot)` ×2 |
| 31-9b | [31] 9 | `TObjMotion_set_motion_table` short 4ᵉ | E | — | aucune preuve versionnée ne déclare 8C01C908 |
| 31-9c | [31] 9 | `FUN_8c0c57dc` (position, couleur, rayon) | C | idem (corps vide → sites d'appel) | `(void * pos \| void * color \| f32 r)` |
| 31-B3 | [31] bornes 3 | 8C258754, 8C0EF764, 8C0EFBBC, 8C0F0014, 8C122EB0, 8C122EBC non bornées | C | `function_bounds.py` règle `proof` | 6 lignes `proof` ; `--check` 0 |
| 31-B3b | [31] bornes 3 | 8C26AE6C | E | — | non prouvée (« non traitée ») |
| 36-s1 | [36] | `FUN_8c0c553c` (Vec3 *, Vec3 *, Vec3 *, float) | C | `proof_signatures.py` | 3 pointeurs + f32 |
| 36-s2 | [36] | `TObjPlayer_create` 1ᵉʳ paramètre `long` | C | idem | `int id` |
| 36-s3 | [36] | `player_send_teleport` short | C | idem | `s16 id` |
| 36-s4 | [36] | `TParticleCtrl_ctor2` 7 arguments | C | idem (`@sym Classe::__ct`) | this + 7 ; flot : r4..r7 + 4 mots |
| 36-s5 | [36] | `FUN_8c08233c` (short, long) | C | idem | `door_key_activate_6x04(s16 id \| int token)` |
| 36-s6 | [36] | `find_door_key_by_id` u16 | E | — | fonction non prouvée (unité partielle, pas d'`@addr`) ; l'analyse l'écarte |
| 36-s7 | [36] | `FUN_8c0a23a4` prend `camera_ctrl` | C | idem | 1 pointeur |
| 36-s8 | [36] | `njPrint` (loc, fmt, …) | E | — | variadique : dernier paramètre nommé sur la pile (P2.2), inexprimable dans le CSV |
| 36-s9 | [36] | `switch_flag_set`/`clear` | C | idem (`def` de `TSwitch.cpp`) | `(u16 id \| s16 floor)` : la définition prouvée prime sur le « (short, short) » vu de 6x93 |
| 36-s10 | [36] | `vt8C26D6EC_v14` u16 | C | idem | `u16 v` |
| 36-f1 | [36] | 8C011E9C..8C011ED8 : six enveloppes, `malloc9`/`free9` en double | P | `analysis-name-fixes.csv` | noms de thunk de Ghidra |
| 36-f2 | [36] | 8C1A6AD8, 8C223924, 8C223A8C, 8C2214C4, 8C221500 non bornées | C | `function_bounds.py` règle `proof` | 5 lignes |
| 36-g1 | [36] | `game_mode` est une structure | C | `globals.h`, `globals.csv`, `check_globals.py` | `GameModeState` ; 0 erreur |
| 36-g2 | [36] | `area_step_sounds` : entrées de 8 octets | D | `data_tables.py` | `area_footstep_sounds` `AreaSoundConfig[18]` (8 octets) |
| 36-c1 | [36] | `vt8C26C9D0` : dtor non virtuel, vptr +0x20 | D | `class_hierarchy.py` | `root` ; les racines hors `TObject` n'ont pas de structure dans `classes.h` |
| 36-c2 | [36] | `vt8C26D21C` base des champs du menu de debug | T | `find_vtables.py` | vtable abstraite (slots 1 à 5 purs) absente de `vtables.csv` : ses 3 filles restent des racines |
| 36-c3 | [36] | `vt8C272C8C`, `vt8C275348` racines | D | `class_hierarchy.py` | `root` |
| 36-c4 | [36] | `vt8C270D90` objet local de 0x40 | D | `class_layouts.py` | fille directe de `TObject`, `size 0x40` ; champs +0x20..+0x28 : US5 |
| 36-n1 | [36] | `TObjEnemy_draw`, `TObjEnemy_draw_8C21CA68` ne dessinent pas | P | `analysis-name-fixes.csv` | `tint_draw_begin`, `tint_draw_begin_fixed` |
| 36-n2 | [36] | `TObjEneGyaranzo_update_8C178520` agit sur une petite structure | P | idem | `gyaranzo_ramp_update` |
| 36-n3 | [36] | `FUN_8c267da8` teste les lecteurs | P | idem | `bu_stat_any_drive` |
| 36-n4 | [36] | slot +0x1C des entités de carte reçoit (état, 1) | T | US3 (slots) | appelé par une classe de preuve sans vtable (`StateEntity::set_state`) |
| P2.4 | [45] | règle de [30] §1 fausse | C | `tools/signatures/synth.py` | §2 ; note dans [30] |
| P4.13 | [45] | [14] : déplacement des appels virtuels | C | (documentation) | note de correction dans [14] |

Remarques de frontières d'unités ([28] « Frontières d'unités douteuses » 1–3, [31] « Frontières »
1, 2 et 4) : elles visent `translation-units.csv`, heuristique, hors du périmètre de ce chantier.
Les unités prouvées (`// @unit`) font foi pour `match_units.py` (US1). Non comptées ci-dessus.

### Constats nouveaux (non comptés, transmis)

- `AreaSoundConfig` (`data.h`, `data_tables.py`) : la preuve `areas_8C1A79EC.cpp` lit les champs en
  `short` ; 8C1A7A60 fait `mov.w ; exts.w`. Les champs sont donc `s16`, pas `u16` (newserv).
- 8C1A43A0 et 8C1A43E4 (chargement et libération de `npc_b00`) ne sont pas des débuts de fonction
  ; 8C1A436C porte le nom `TObjNpcNHW00_dtor`.
- `vt8C26D21C` : vtable `{0, 0, ~, 0, 0, 0, 0, 0}` ; il faudrait que `find_vtables.py` accepte une
  vtable à slots purs (P4.12).
- `TRaderMapCore.current_room_index` (+0x138, `analysis-fields.csv`, US5) : signalé par l'agent
  principal comme probablement faux (indice du marqueur du joueur local dans un tableau
  d'entrées de 0x28 octets depuis +0x98). Champ hors de ce chantier : non tranché ici, transmis à
  l'US5.
- 8C22113C `shop_message_set_text` lit son texte dans `(**8C4EC724)[id]`, la table des messages
  de jugement de l'expert : proposition `judgment_message_set_text` (demande de l'agent
  principal), ajoutée aux propositions.

## Impasses

- **Arité par les sites d'appel** : une déclaration ne donne qu'une borne inférieure (P2.12). Sans
  le flot de l'appelé, elle ne signe rien.
- **Variadiques** : `njPrint` et `sprintf` restent faux dans Ghidra (dernier paramètre nommé sur la
  pile). Il faudrait un stockage de paramètres propre à CodeWarrior dans `ApplyTypes.java`.
- **Slots nommés autrement que `vNN`** (`set_state`) : sans vtable, pas d'implémentation à signer.
- **Types des pointeurs** : les structures des preuves (`Vec3f`, `ItemOwner`…) n'existent pas dans
  `symbols/types/` : `void *`, sauf si la signature existante était plus précise.

## Fichiers

| Fichier | Changement |
|---|---|
| `tools/proof_signatures.py` | nouveau ; `symbols/proof-signatures.csv` (généré) |
| `tools/gen_types.py` | fusion `proof_signatures()` |
| `tools/rebuild.sh` | étape `proof_signatures.py` avant `gen_types.py` |
| `tools/signatures/synth.py` | règle P2.4 ; lignes `proof` ignorées |
| `tools/ghidra/ApplyTypes.java` | pas de renommage d'après une ligne `proof` (hors liste, nécessaire) |
| `tools/function_bounds.py`, `symbols/function-bounds.csv` | règle `proof`, 14 lignes |
| `symbols/globals.csv`, `symbols/types/globals.h`, `tools/check_globals.py` | §3 |
| `tools/class_layouts.py` | 2 entrées de `PROOF_TYPES` (fichier de l'US5) |
| `symbols/signatures.csv`, `symbols/analysis-signatures.csv` | régénérés |
| `build/p10-us5/analysis-name-fixes.csv` | 12 propositions |
| `docs/14`, `docs/30` | notes de correction |
| `docs/45` | P2.4 close ; P2.12 et P8.8 ajoutés ; ligne d'index pour P8.8 |

## Commandes

```bash
python3 tools/proof_signatures.py [-v] [--check]   # symbols/proof-signatures.csv
python3 tools/infer_signatures.py                   # ≈ 140 s, avant gen_types
python3 tools/gen_types.py && python3 tools/gen_types.py --check && python3 tools/check_types.py
python3 tools/function_bounds.py && python3 tools/function_bounds.py --check
python3 tools/check_globals.py
```

## Auto-contrôle

20 lignes `proof` de `signatures.csv` tirées au hasard (graine 2026), relues contre la source de
la preuve et le flot de l'appelé (registres lus, extensions à l'entrée) : **20/20 conformes**.
Une remarque : `TEffect_ctor` (8C0A03BC) porte `pos` que l'appelé ne lit pas (r5 écrasé à la
deuxième instruction). L'appelant le passe ; c'est un paramètre inutilisé, pas une erreur.
