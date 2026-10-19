# 77 — Précision des types dans les signatures (phase 17, US2)

_Rédigé le 2026-10-19. User story 2 de `specs/016-fields-types-units-states/spec.md`._

**Point d'étape** : chantier terminé, **objectif SC-002 non atteint**. Dans
`symbols/signatures.csv`, **872** paramètres ou retours passent d'un type par défaut (`int`,
`void *`) à un type précis ; **1 046** dans `symbols/analysis-signatures.csv` (une partie est
ensuite recouverte par les prototypes des preuves, qui avaient déjà le bon type). Visé : 1 500.
Aucune signature perdue (14 200 → **14 209**). `check_types` vert. `infer_signatures --check` et
`gen_types --check` identiques (point fixe à la deuxième passe). Échantillon de 20 (graine
2026) : **19/20 justes, 1 juste en largeur** (signe non prouvé).

Suite de [72](72-signatures-3.md) (règles R1–R5). Méthode de [30](30-signatures.md),
pointeurs de [34](34-typed-pointers.md) et [48](48-typed-pointers-2.md).

## 1. Chiffres

Comparaison avec `signatures.csv` de début de phase (même adresse, même arité). « Précisé » :
le type était `int` ou `void *` et devient un type plus étroit, signé, ou un pointeur.

| Catégorie | Paramètres | Retours | Total |
|---|---:|---:|---:|
| types étroits (`u8`, `s8`, `u16`, `s16`, `char`) | 207 | 190 | 397 |
| signe établi (`s32`, `u32`, en-têtes et noms décorés surtout) | 120 | 82 | 202 |
| pointeur vers une structure ou une classe connue (`T *`, `u8 *`…) | 81 | 99 | 180 |
| pointeur reconnu (`int` → `void *`, paramètres de pile déréférencés) | 92 | 1 | 93 |
| **total** | **500** | **372** | **872** |

Dans `analysis-signatures.csv` : 418 étroits, 210 signes, 322 pointeurs typés (dont 241
retours, surtout R6), 96 `int` → `void *` ; total 1 046.

Lignes par règle (note `docs/77 Rn`) dans `signatures.csv` / `analysis-signatures.csv` :

| Règle | `signatures.csv` | `analysis-signatures.csv` |
|---|---:|---:|
| R6 retour `T *` (valeur d'un `new T`, fonction typée) | 46 | 216 |
| R7 retour étroit (étendu par les appelants) | 184 | 199 |
| R8 classe lue dans les champs accédés | 49 | 56 |
| R9 types de l'en-tête Katana | 148 | 171 |
| R10 pointeur intérieur, pas `this` | 13 | 14 |
| R11 paramètre étroit (chargé sans extension par les appelants) | 62 | 68 |
| R12 retour d'un octet ou d'un mot chargé | 17 | 18 |
| R13 paramètres de pile suivis | 101 | 105 |
| R14 types des noms décorés C++ | 97 | 97 |

`analysis-signatures.csv` gagne aussi 31 signatures, `signatures.csv` 9 (types qui débloquent la
synthèse ; 2 retours `void` → `int`, voir §5).

## 2. Méthode de calibrage

Comme en [72](72-signatures-3.md) §2 : `synth.py` ignore les prototypes des preuves et
synthétise aussi les fonctions recompilées à l'octet. Chaque règle est mesurée sur les types des
preuves (`symbols/proof-signatures.csv`, `def` non triviales ; les `decl` à part, car une
déclaration ne prouve ni le signe d'un type étroit ni un retour ignoré, [45 P2.4](45-codegen-patterns.md)).
Deuxième référence, pour le code SHC : les **noms décorés** C++ des bibliothèques du modem
(`_read_dp_ram__FUsUc`), qui déclarent le type de chaque paramètre. Les règles déjà en place
(extension par l'appelé, P2.4) y concordent 45 fois sur 45 en largeur et en signe.

## 3. Règles ajoutées

**R6 — retour d'un pointeur typé** (`pointers.py`). Un retour `int` devient un nœud du graphe
des pointeurs. Il est typé seulement si **chaque** valeur rendue est un pointeur typé par le flot
(règle (a) de [34] ; 0 neutre), jamais par la seule règle (b). Ajout : le résultat d'un appel
dont l'appelé ne dit rien (`heap_alloc`) prend le type du paramètre auquel la fonction le passe
tel quel (`local_call_type`) : en r4 d'un constructeur, c'est le `this` de ce constructeur
(`this_of`, `prefix_this`), avant le type que réclame son constructeur parent. Cas type : les
`create` (`new T`, [45 P4.4](45-codegen-patterns.md)). Accord avec les preuves `def` : **154
égaux, 2 ancêtres sur 160** ; 4 écarts sont des structures propres aux preuves (`ct8C0973BC`).
Les `decl` en désaccord sont des retours ignorés (`void` déclaré).

**R7 — retour étroit étendu par l'appelant** (`synth.py`, [45 P2.19](45-codegen-patterns.md)).
Tous les appelants qui lisent r0 l'étendent par une seule sorte d'extension, et aucun n'utilise
le mot brut (déréférence, rangement de 4 octets, comparaison d'ordre, paramètre de 32 bits).
Accord : `decl` 11/12 ; `def` 0/3 (`switch_flag_is_set_*` prouvées `long`, mais leurs 63 appelants
font `extu.b` : déclaration `bool` chez eux ; le corps ne tranche pas). Noms décorés : conformes.

**R8 — classe lue dans les champs** (`pointers.py`, `shape_type`). Pour un `void *` sans
indice de flot : au moins deux décalages ; toutes les structures dont les champs **déclarés**
reçoivent exactement les accès (même décalage, largeur, flottant) doivent être des classes ;
on retient leur ancêtre commun qui déclare encore tous ces champs (`TObject` seulement si le vptr
+0x18 est lu). Une structure ordinaire seule, ou un mélange, est refusée : sur les preuves, les
trois cas « structure unique » étaient faux. Accord sur les preuves de la phase 16 : **120/121**
égaux ou ancêtres. Le type n'est pas réinjecté dans le flot : essayé, il faisait perdre 6
pointeurs typés (`TItemMag *` de 8C07EAF8…) par conflit.

**R9 — en-têtes Katana** (`synth.header_precision`). Pour une fonction du SDK signée par le flot,
quand l'en-tête a la même forme (mots entiers, flottants, pile) : `int` → `s8`/`u8`/`s16`/`u16`/
`char`/`s32`/`u32` de l'en-tête, `int` → `void *`, `void *` → `void *` avec le type pointé de
l'en-tête (graine de `pointers.py`, accès vérifiés). Les types établis par le flot restent
(ce n'est pas l'inversion de priorité écartée en [72](72-signatures-3.md) §8). Accord : 16 `decl`
égales, 12 `s32`/`long` (même type), 7 `u32` contre `long` de la preuve.

**R10 — pointeur intérieur** (`synth.py`). Un nom `Classe_xxx` ne type pas r4 quand tous les
appelants passent « leur paramètre + k », k ≠ 0, ou relaient un tel r4 depuis une fonction du même
cas ; sauf lecture d'un vptr en +0x18 (objet membre). Signalé par l'US1 :
`TObjBoss2Tunnel_profile_init`, `_get_speed`, `_get_distance`, `_step` (8C042EB4, 8C043034,
8C043088, 8C043108) reçoivent `tunnel + 0x6C`, une structure de profil : `void *` désormais.
Aussi `TTecSlicer_add_hit_target`/`_next_target` (+0xC8), `TObjBoss1MokoHill_Belt_update`
(+0x28), 7 fonctions de `TParticleCtrl`/`TItemMagSub` jusque-là sans signature. Écarté :
`TObjColli_update` (+0x35C, lit +0x18 : objet membre). Une structure dédiée au profil n'est pas
créée ici : son contenu relève des champs (US1).

**R11 — argument chargé sans extension** (`flow.py`, `synth.py`, [45 P2.20](45-codegen-patterns.md)).
`flow.py` marque `('N', largeur)` un octet ou un mot chargé et non étendu. Si, à tous les sites,
le registre contient une telle valeur (ou une petite constante), et que l'appelé ne fait que la
ranger ou la relayer : paramètre étroit. Le signe n'est pas lu : non signé par défaut. Accord :
`def` 3/3 ; `decl` justes en largeur (3 `u16`/`s16`, 1 `u8`/`s8`) ; noms décorés conformes.
Effet de bord voulu : 6 paramètres « seulement relayés » (R3 de [72]) recevaient `void *` alors
que les appelants passent des octets (`_dp_set_handshake_tone_detector__FUsUc`) : ils redeviennent
entiers (puis étroits par R14).

**R12 — retour d'un octet ou d'un mot chargé** (`synth.py`). r0 vaut, à chaque retour, une valeur
chargée par `mov.b`/`mov.w` sans extension (ou une petite constante) : `s8`/`s16`. Preuves : 10/12
(`decl` et `def`), les deux autres `void` (retour ignoré).

**R13 — paramètres de pile** (`flow.py`, `synth.py`, `pointers.py`). Le mot de pile d'entrée
lu par `mov.l @(off,r15)` (jamais écrit avant) est suivi comme `('P', 8 + off/4, 0)` : ses
déréférences, extensions, comparaisons et passages le typent comme r4..r7. Lu par
`mov.b`/`mov.w` dans son mot : `u8`/`u16` (signe non prouvé ; d'abord `s8`/`s16`, mais les noms
décorés disaient non signé 16 fois sur 17). Les nœuds de pile entrent dans `pointers.py` (règles
(b) et R8 seulement : les `push` des appelants ne sont pas suivis). Preuves : 4 égaux, 3 `void *`
où la preuve a une structure locale (`Vec3f *`, `SpreadRot *`).

**R14 — noms décorés** (`synth.mangled_precision`). La décoration `__F…` donne le type de chaque
paramètre ; à forme égale (y compris `this` d'un membre), un `int`/`s32`/`u32` prend le type
étroit ou non signé déclaré, un `int`/`void *` le pointeur vers un scalaire. Un type étroit
venu de R11/R13 (signe non lu) prend le signe déclaré. 97 lignes, 1 seul écart de signe restant
(`u8` → `char`).

Fusion (`gen_types.py`) : pour une preuve `decl`, le signe d'un type étroit lu **aux sites
d'appel** (R11) ne remplace plus celui de la déclaration (3 cas : `entity_set_hp_clamped`,
`party_effect_window_show_kind`, `player_find_item_id_by_code`).

## 4. Auto-contrôle (20 éléments précisés, graine 2026)

Tirage dans les 872 éléments de `signatures.csv`, relus au désassemblage (sites d'appel,
lectures de pile) ou contre l'en-tête de `symbols/sdk-prototypes.csv`.

| # | Adresse | Élément | Règle | Verdict |
|---|---|---|---|---|
| 1 | 8C10F878 | `npc_raycast_wall` arg5 `int` → `void *` | R13 | juste (`mov.l @(8,r15),r5` après 2 `push`, puis écritures en +0/+4/+8) |
| 2 | 8C22FD9C | `ssl_bn_mul` arg5 → `void *` | R13 | juste (déréférencé en +0) |
| 3 | 8C37C384 | `kdSetBlockWrite` retour → `s32` | R9 | juste (en-tête `Sint32`) |
| 4 | 8C37C6C0 | `kdDevGetGunInfo` retour → `s32` | R9 | juste |
| 5 | 8C3CA6F8 | `kmiGetVertexBasePointer` arg5 → `u32` | R13 | juste (comparaison non signée du mot de pile) |
| 6 | 8C0EE6C8 | `TFontSmallTask_ctor4` arg7 → `u16` | R13 | juste en largeur (`mov.w` dans le mot de pile), signe non prouvé |
| 7 | 8C1F832C | `ask_dic_all_words` arg5 → `void *` | R13 | juste |
| 8 | 8C38F34A | `njLoadTextureFinishDMA` retour → `s32` | R9 | juste |
| 9 | 8C3978C4 | `njSetPaletteBankNum` arg2 → `s32` (ligne de preuve) | R9 | juste (`long` de la preuve, `Sint32` de l'en-tête) |
| 10 | 8C37FCF2 | `buGetLastError` retour → `s32` | R9 | juste |
| 11 | 8C3590B4 | `ADX_DecodeSteFloat` arg6 → `void *` | R13 | juste (passé à un paramètre pointeur) |
| 12 | 8C3F18D2 | `_dp_read_near_echo_level__Fv` retour → `u16` | R7 | juste (`extu.w` chez l'unique appelant) |
| 13 | 8C386584 | `syFbrPreInit` retour → `s32` | R9 | juste |
| 14 | 8C37FB86 | `buDeleteFile` arg1 → `s32` | R9 | juste |
| 15 | 8C3F9BA2 | `_v25terReadCommand__FPPUc` retour → `u8` | R7 | juste |
| 16 | 8C3E7A1A | `_vxd_dte_tx_buff_empty` retour → `s8` | R7 | juste |
| 17 | 8C3F031C | `_dp_set_modulation_type__FUlUcT2T2T2` arg5 → `u8` | R14 | juste (`T2` = `Uc`) |
| 18 | 8C3EF984 | `_dp_set_dtmf__FUcT1` arg2 → `u8` | R14 | juste |
| 19 | 8C37B8E2 | `syTmrGenCountToMicro` retour → `u32` | R9 | juste (en-tête `Uint32`) |
| 20 | 8C3EB12C | `_detect_busy_ringback` retour → `u8` | R7 | juste (`extu.b` chez l'appelant) |

**19/20 justes, 1 juste en largeur.** Le tirage tombe surtout dans le SDK (R9, R14) : c'est là
que la règle a le plus de lignes. Relus en plus hors tirage : `iirflt_set_delay` (`mov.w @r5,r5 ;
mov.w @r6,r6 ; bsr`, R11), `IP_Send` (`mov.b @(46,r13),r7`, R11), `special_get_star_value`
(`extu.b r0,r0 ; cmp/eq r0,r10`, R7), `TMedicalCenterSequence_create` (rend le r0 de
`heap_alloc` passé à `TMedicalCenterSequence_ctor` : `TMedicalCenterSequence *`, R6).

## 5. Lignes existantes touchées

- **Aucune signature perdue**, aucune arité changée.
- 7 premiers paramètres passent d'une classe à `void *` : R10 (pointeurs intérieurs, corrections).
- 2 retours `void` → `int` : `player_add_hp_materials`, `player_add_tp_materials` (8C04AB70,
  8C04AC38) rendent 0 ou 1 (`rts ; mov #1,r0`) ; la preuve `decl` disait `void` (retour ignoré).
- 2 `s32` → `int` (`ADXT_StartAfs` r5, r6) : passés à un `s32` et à un `void *` d'appelés
  différents ; l'en-tête dit `int`.
- 1 `void *` → `int` (`inventory_copy_items` r4) : les appelants passent des octets (R3 de [72]
  corrigé).
- 15 pointeurs de classe changent de classe (classe plus dérivée ou `this` de constructeur).

## 6. Impasses

- **Objectif de 1 500** : les sources sûres sont épuisées à ce niveau. Les `void *` restants
  (≈ 4 970) sont surtout des paramètres de fonctions sans appel direct (rappels, tables : ≈ 980),
  des chaînes de paramètres non typés (≈ 980), des adresses de variables locales (≈ 550) et des
  mots chargés de champs non typés (≈ 600). Les `int` restants sont majoritairement de vrais
  entiers (preuves : 106 `int` sur 137 paramètres lus).
- **`bool`** : un `bool` de CodeWarrior rend r0 comme un `long` ; seuls les appelants qui font
  `extu.b r0` le trahissent (R7 donne alors `u8`). Les ≈ 900 fonctions qui rendent 0 ou 1 sans
  extension chez l'appelant restent `int`. Pas de type `bool` ajouté.
- **Signe des types étroits** : lu seulement par l'extension de l'appelé (P2.4) ou un nom décoré.
  R11/R13 choisissent non signé ; R7 prend l'extension de l'appelant, qui peut être un transtypage.
- **Rangement étroit seul** (`mov.w rN,@…`) : preuves partagées (`u16` 4, `int` 2 ; octets : `int`
  8, `s8` 2) : pas de règle.
- **Champs** : la forme des accès est ambiguë dans 970 cas sur 1 100 (structures du SDK et de
  `commands.h` aux mêmes décalages). Un seul décalage, essayé : +14 justes, gain trop faible.
- **Paramètres `int` comme pointeurs** : en nœuds provisoires, 7 seulement typés : non retenu.
- **`return f();`** vers un appelé `int` (195 fonctions) : rien à préciser.
- **Pile** : les `push` des appelants ne sont pas suivis (pas de règle (a) pour les paramètres de
  pile).

## 7. Points pour l'agent principal

- **`symbols/proof-signatures.csv` est en retard** sur `tests/mwshc` : `tools/proof_signatures.py
  --check` → DIFFERENT (5 630 lignes au lieu de 5 501). En particulier 8C090460, prouvé `long
  enemy_set_editor_is_selected(TObject *o)` par `units/TGroupEnemySetEditor.cpp` (US3), n'y a
  encore que l'ancienne `decl` `void tail6_8C090460(void)`. Ce fichier n'est pas dans mon
  chantier : relancer `proof_signatures.py`, puis `infer_signatures.py` et `gen_types.py`. La
  ligne `def` passera au-dessus de tout (`gen_types.proof_signatures`) ; rien ne l'en empêche
  dans les règles ajoutées ici.
- Mes chiffres dépendent de `classes.h` de l'US1 (commité) : relancer les deux outils à
  l'intégration (point fixe en deux passes).
- `flow.pkl` change de forme (`stacknarrow`, origines `N`) : tout outil qui le lit doit être
  relancé après `infer_signatures.py` (c'est déjà l'ordre de `tools/rebuild.sh`).
- Fichiers modifiés : `tools/signatures/{flow,synth,pointers}.py`, `tools/gen_types.py`,
  `symbols/{analysis-signatures,signatures}.csv`, `docs/45` (P2.19, P2.20, puces de P2.14 et
  P4.4, index), ce document. `classes.h` non régénéré. `coverage.py` non lancé.
