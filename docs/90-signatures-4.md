# 90 — Signatures, quatrième passe (phase 20, US2)

_Rédigé le 2026-10-19. User story 2 de `specs/019-consistency-signatures-units/spec.md`._

**Point d'étape** : chantier terminé, **objectif SC-002 atteint**. `symbols/signatures.csv` passe
de **14 752 à 15 397** prototypes (73,7 % → **76,9 %** des 20 010 fonctions ; seuil : 15 008).
`symbols/analysis-signatures.csv` passe de 13 111 à 13 962 lignes. Aucune signature perdue. Aucune
preuve `certain` n'a changé d'arité. `check_types` vert. `infer_signatures --check` et
`gen_types --check` identiques (point fixe à la deuxième passe). Échantillon de 20 nouvelles
signatures (graine 2026) : **20/20** justes en arité et en retour, 1 type imprécis.

Suite de [72](72-signatures-3.md) (règles R1–R5) et [77](77-type-precision.md) (R6–R14).
Méthode de [30](30-signatures.md). Méthodes hors `TObject` de [86](86-non-tobject-classes.md) §6.

## 1. Pourquoi 5 258 fonctions n'avaient pas de signature

Mesure faite au début du chantier sur `candidates.csv` (synthèse rejouée sur l'état de début de
phase), pour les fonctions absentes de `signatures.csv` :

| Rejet de `synth.py` | Fonctions |
|---|---:|
| retour indéterminé, aucun appelant direct (`return f();`, r0 relu ou frais selon le chemin) | 707 + 187 |
| paramètre « opaque » (rangé en mémoire, ou dernier paramètre seulement relayé) | 593 + 485 + 296 + 131 |
| registre vivant à un appel indirect (r5..r7 ou r6..r7 non écrits avant un `jsr @rN`) | 374 + 301 + 114 + 41 |
| registre suivant « fixé à tous les sites » (paramètre non lu possible) | 327 + 246 + 88 + 35 |
| souche de 4 à 8 octets sans appelant direct | 318 |
| `FUN_` anonymes | 284 |
| slot virtuel : arités différentes selon les implémentations | 143 |
| runtime (convention non standard) | 116 |
| r0 utilisé par un appelant mais non défini à chaque retour | 77 |
| autres (pile atypique, `fschg`, `sp-unknown`, `braf`…) | ≈ 300 |

Deux constats guident les règles. D'abord, **les méthodes virtuelles** : 570 rejets environ
touchent une implémentation de slot (arités ou retours de la famille, appels indirects).
Ensuite, **les fonctions atteintes par des tables** (fabriques `create`, gestionnaires, rappels) :
sans appelant direct, la garde sur r0 et sur le dernier paramètre ne peut pas s'appuyer sur les
sites d'appel.

## 2. Méthode de calibrage

Comme en [72](72-signatures-3.md) §2 : `synth.py` ignore les prototypes des preuves et synthétise
aussi les fonctions recompilées à l'octet. Chaque règle est mesurée contre les prototypes `def`
non triviaux de `symbols/proof-signatures.csv` (arité entière et flottante, `void` / valeur /
`f32`). Une règle n'est gardée que si elle reste au-dessus de 95 % sur l'arité **et** le retour,
les écarts restants devant s'expliquer par une imprécision connue des preuves. Pour les
méthodes virtuelles, la preuve d'une surcharge ne déclare souvent que les paramètres qu'elle lit
(`TOTrap_v25(this, p)` dans un slot à trois paramètres) : c'est une borne inférieure, comptée à
part (« preuve plus courte »). Les retours `decl` ne prouvent pas un `void` (retour ignoré).

Outillage de travail (non versionné) : `build/p20-us2/` (`calib2.py` par règle, `diff.py` contre
l'état de début, `reasons.py`). `SIG_BUILD` permet maintenant de diriger les intermédiaires de
`infer_signatures.py` vers un autre répertoire que `build/signatures/` (travail en parallèle) ;
le défaut ne change pas.

## 3. Règles ajoutées (`tools/signatures/synth.py`)

Chaque note de ligne cite sa règle (`docs/90 R15`, etc.).

| Règle | Nouvelles lignes de `signatures.csv` | Preuves : arité et retour égaux | Preuve plus courte | Contradiction |
|---|---:|---:|---:|---:|
| R15 arité de la famille du slot | 307 | 249 / 275 | 24 | 2 (retour, §6) |
| R16 retour du slot (flottant, ou valeur) | 31 | 13 / 23 | 10 | 0 |
| R17 valeur chargée avant `rts` | 66 | 4 / 4 (26/26 sur toutes les preuves) | 0 | 0 |
| R18 dernier paramètre relayé, fonction de table | 39 | 26 / 26 | 0 | 0 |
| R19a chemin relu + `return f();` | 66 | 13 / 13 | 0 | 0 |
| R19b `return f();` vers un appelé `void` par ses chemins | 59 | 20 / 22 | 2 (`tail6_*`) | 0 |
| R20 registre vivant à un appel indirect, non écrit par les appelants | 99 | 23 / 23 | 0 | 0 |
| propagation (appelés nouvellement typés) | 13 | — | — | — |

Une ligne peut citer deux règles. Sur l'ensemble des 242 nouvelles lignes qui ont une preuve :
arité et retour égaux 218, retour égal 240, arité au moins égale à la preuve 242/242.

**R15 — arité de la famille du slot** ([45 P2.22](45-codegen-patterns.md)). Toutes les
surcharges d'une fonction virtuelle ont la liste de paramètres du slot. La famille réunit les
implémentations de chaque entrée `(vtable racine, slot)` que la fonction occupe. L'arité retenue
est la plus grande lue dans la famille, si une implémentation **utilise** ce registre
(déréférence, calcul, comparaison, extension, rangement, conversion). Un relais seul ne compte
pas : la famille `run_task` (654 implémentations) passerait sinon à deux paramètres à cause du
seul relais de `TObjBoss2CeilJunk_run_task`, et les `on_draw_node` de `TItemWpn*` à huit
flottants (relais de fr4..fr11 vers 8C3922D0). Une implémentation qui lit plus que la famille
est rejetée. Un paramètre non lu prend le type que lui donnent les implémentations sœurs qui le
lisent (toutes d'accord). Deux effets :

- les **registres vivants à un appel indirect** d'une implémentation ne bloquent plus quand
  l'arité du slot est lue dans au moins deux implémentations sans appel indirect : ils sont
  des paramètres relayés (dans l'arité) ou des déchets (au-delà). Pas pour une fonction qui
  finit par un saut indirect, sauf si la famille est `void` (48 `run_task`/`render`) ;
- les **familles d'arités différentes** ne sont plus rejetées (les `draw` à deux paramètres de
  [86](86-non-tobject-classes.md) §6).

Validation indépendante tentée : les 554 appels virtuels dont la classe du receveur est connue
(`this` de l'appelant) couvrent 32 slots ; les registres posés aux sites sont trop bruités
(registres de travail) pour trancher. Non retenue comme preuve.

**R16 — retour du slot**. Une souche `rts ; fldi0 fr0` (ou `fldi1`) dans la famille rend tout le
slot `f32` : les verdicts sur r0 (`void`, registre de travail) n'y disent rien. Preuve :
`floats.cpp` (8C086030, `TObjContainerBase::v26` finit par `fldi0 fr0`). Les 5 lignes ainsi
typées concordent avec leurs preuves (`f32 TOTrap_v25`, `_v26`, `TOMine_v26`…). Ces lignes
étaient auparavant écrites `void` par la règle de phase 7 « slot sans valeur de retour » quand
elles passaient. Aussi : une implémentation qui écrit r0 avant chaque retour, dans une famille
qui rend une valeur, rend une valeur même si r0 est calculé (`TObjAction_is_fleeing`,
`return this->f34 & 0x1000`) : 18/18 retours des preuves.

**R17 — valeur chargée avant `rts`** ([45 P2.23](45-codegen-patterns.md)). Extension de R4 :
r0 chargé de la mémoire (`mov.x @…,r0`), dernier écrit avant chaque `rts` dans son bloc (ou dans
le délai), non relu. Sur toutes les preuves : 26/26 `def` rendent une valeur ; 12 `decl` valeur,
3 `decl` `void` (retour ignoré). Contre-exemple qui a fixé la garde : un calcul n'est pas un
chargement (`njSetPvmTextureList` 8C3935CE laisse mort un `add #12,r0` de boucle ; en-tête
`void`). Version sans la garde essayée : 2 en-têtes `void` contredits, abandonnée.

**R18 — dernier paramètre seulement relayé, fonction sans appel direct hors vtable**. R3 de
[72](72-signatures-3.md) excluait le dernier paramètre relayé (P2.12). Sans aucun site d'appel et
hors vtable (fabriques `TObj*_create(void *arg)`, gestionnaires), le relais est un paramètre
pour 127 des 133 preuves concernées (les autres sont des enveloppes `tail6_*`). Les constructeurs
restent exclus : ils relaient des registres au constructeur parent (`TQuadSprite*_ctor` 8C0405B0,
preuves `(this, parent)` ; essayé, 5 contradictions). Type `void *` comme R3.

**R19 — chemins `void` par les appelés** ([45 P2.24](45-codegen-patterns.md)). Sans appelant
direct, aucun chemin ne réécrit r0 (sinon R4/R17). (a) Un chemin relit r0 (R1) et les autres
rendent le r0 d'appels sans prototype ou indirects : `void`. (b) Tous les chemins rendent le r0
d'appelés `void` par leurs propres chemins (`chain_void` : r0 non écrit sur un chemin, ou même
règle récursive). Garde : aucun fr0 calculé, ni fr0 d'un appel indirect ou d'un appelé
possiblement `f32` (`float_value_possible`). Calibrage préalable : sur les preuves, la forme (a)
donne 66 `void` pour 1 valeur (`window_frame_create` 8C0DE85C, dont le chemin « valeur » réécrit
r0 et n'entre donc pas dans la règle).

**R20 — registre vivant à un appel indirect, écrit par aucun appelant**. Comme R2 de
[72](72-signatures-3.md) : à chaque site direct, le registre est détruit par un appel précédent
ou contient encore le paramètre de même rang de l'appelant. Il n'est donc pas un argument
relayé à l'appel indirect. Preuves : 40/40 sur l'arité lue (calibrage), 23/23 lignes retenues.
Exclus : les sites en saut terminal (`syCalloc` 8C379F78 n'a qu'un relais `heap_calloc_8C011EB4`
qui lui passe ses propres r4..r7 : sinon `void syCalloc(void)` contre l'en-tête
`void *syCalloc(u32, u32)`) et les fonctions qui finissent par un saut indirect (leur r0 est
celui de la cible : `gdFsReqDrvStat` 8C3777C0 serait devenue `void` contre l'en-tête `s32`).

**R22 — en-tête entier d'un paramètre relayé** (types, `header_precision`). Dans les
bibliothèques SHC, le `void *` que R3 donne à un paramètre seulement relayé est contredit par
l'en-tête Katana 12 fois sur 16 (`kdSetBlockRead` `s32`, `syTmrGenCountToMicro` `u32`) : à forme
égale, le type entier de l'en-tête l'emporte. 4 lignes.

**Fusion** (`tools/gen_types.py`). Une preuve qui déclare `int` garde son type quand le `void *`
de la ligne `analysis` ne vient que d'un relais (R3, R18) : ce pointeur n'est pas lu dans le
code (`TItemEffFlame_create_timed` 8C1C5F98, `int bone`).

## 4. Chiffres

| | Début de phase | Fin de chantier |
|---|---:|---:|
| `signatures.csv` | 14 752 (73,7 %) | **15 397 (76,9 %)** |
| dont `analysis` | 10 034 | 10 689 |
| `analysis-signatures.csv` | 13 111 | 13 962 |
| lignes `analysis` concordantes avec une source recompilée | 695 | 753 |
| nouvelles signatures avec `this` typé | — | 443 |
| nouvelles dans le cœur (< 8C1F0000) / îlots SHC et SDK | — | 421 / 224 |
| fonctions encore sans signature | 5 258 | 4 613 |

Méthodes de [86](86-non-tobject-classes.md) §6 : `TWindowPart{Texture,SmallText,Gauge,Sprite,
Number}_draw` signées `(this, void *)` ; `TWindowPart_draw` et `TWindowPartBlank_draw` passent de
`(void *this)` à `(TWindowPart *this, void *)` (2 des 6 `this` restés `void *`). Restent sans
signature : `TWindowPartTexture_update*` (r5 fixé à tous les sites), `TWindowPartGauge_update`,
`TWindowPartModel_draw`, `TWindowPartShortcut_draw` (retour indéterminé : aucun verdict dans la
famille), `TMaterialFadeAdditive_fade_out/_fade_in/_is_visible` (retour indéterminé),
`TMaterialFade_dtor` (r6 fixé), les méthodes de `exception` (runtime). Dans tout le fichier,
les `this` en `void *` passent de 84 à 75.

Rejets restants principaux (fonctions sans signature) : 677 retours indéterminés sans appelant
direct, 1 440 paramètres opaques, 696 « registre fixé à tous les sites », 478 registres vivants
à un appel indirect, 318 souches, 284 `FUN_`, 115 valeurs écrites mais non calculables.

## 5. Lignes existantes touchées

- **Aucune signature perdue.** Aucune preuve `certain` n'a changé d'arité.
- 18 lignes changent de forme :
  - 10 lignes `analysis` de méthodes prennent l'arité de leur famille (R15) :
    `TItem_feed (this, int)` (le slot de `TItemMag_feed`, qui déréférence r5),
    `TCameraModeFixed_apply_request (this, int)` (le slot de `TCameraModePlayer`, qui compare r5),
    `TItem_v24 (this, 3 pointeurs)`, états `TObjEneMe3Shinowa_state_*`, `TBoss2Mine_state_*`.
    Avant, l'implémentation qui lit plus était écartée de la famille (appel indirect) ;
  - 7 preuves **triviales** (`probable`, « corps vide ou constant : arité non prouvée ») cèdent à
    l'arité de la famille, mécanisme déjà en place ([72](72-signatures-3.md) §5) :
    `TWindowPart_draw`, `TWindowPartBlank_draw`, `TCameraModeBase_*` (3), `TObjBase_set_state`,
    `TObjAction_send_state_update` ;
  - 1 preuve `decl` : `object_parse_trigger_params` (8C0F1838) passe de `void` à `int` (R17 :
    `mov.l @(r0,r14),r0 ; lds.l ; rts`, valeur du champ +0x108 ; la déclaration ne prouve pas un
    retour ignoré).
- 32 lignes changent de types seulement : 5 preuves `certain` mieux typées (`f32 *` pour
  `TTecFoie_create` r5, `s32` pour `item_lock_count_*`, `this` nommé pour
  `TWindowQuantity_set_from_item`), des `void *` → `f32 *`, 4 relais SDK → entiers (R22).

## 6. Auto-contrôle (20 nouvelles signatures, graine 2026)

Tirage parmi les 645 nouvelles lignes de `signatures.csv`, relues au désassemblage.

| # | Adresse | Signature | Règle | Verdict |
|---|---|---|---|---|
| 1 | 8C0A1AE8 | `TCameraCtrl * TCameraCtrl_dtor(TCameraCtrl *, s16)` | R15 | juste (destructeur Metrowerks, r6/r7 déchets à l'appel indirect) |
| 2 | 8C193ED4 | `void TItemTextureAfs_process_loaded_data(TItemTextureAfs *)` | R19a | juste (`mov #0,r0 ; mov.l r0,@(24,r14) ; rts`) |
| 3 | 8C263318 | `int TOAttackableCol_try_hit(TOAttackableCol *, int)` | R15 | juste (`rts ; mov #1,r0` ; r5 de la famille) |
| 4 | 8C268428 | `void TItemReverseTechPart1_run_task(TItemReverseTechPart1 *)` | R15 | juste (table de sauts sur +0x20) |
| 5 | 8C088A0C | `TObjWarpBase * TObjWarpBase_dtor(TObjWarpBase *, s16)` | R15 | juste |
| 6 | 8C128A3C | `void TObjEneBalClawClaw_render(TObjEneBalClawClaw *)` | R15 | juste |
| 7 | 8C386CC4 | `int syExtIntGetDevId(int)` | R17 | juste (`mov.l @(8,r15),r0` : mot lu par l'appel) |
| 8 | 8C3EA6D4 | `void _lestUpdateModRates__Fv(void)` | R19b | juste (`Fv` : aucun paramètre) |
| 9 | 8C36449C | `void mwRnv2SetWndExpand(void *, int, int)` | R19b | juste |
| 10 | 8C20303A | `void ppp_ready(void *)` | R19a | juste (un chemin `tst #48,r0`, l'autre `jmp`) |
| 11 | 8C36E55E | `void sfmps_ChkPrepFlg(void *)` | R1 | juste |
| 12 | 8C362BDA | `void mwEntryErrFunc(void *, void *)` | R18, R19b | juste (`bra mwMngEntryErrFn`) |
| 13 | 8C2582AC | `int TOVS2Wall01_find_hit_sphere(TOVS2Wall01 *, int, f32)` | R15 | juste (`rts ; mov #1,r0`) |
| 14 | 8C37D724 | `int mpdrv_get_dreqcount(void)` | R17 | juste (`rts ; mov.l @(r0,r1),r0`) |
| 15 | 8C20A6BC | `void TItemEquipBase_subtract_bonuses(TItemEquipBase *, void *, void *, void *)` | R15 | juste (r5..r7 : `mov.w @(2,r5)`…) |
| 16 | 8C131BE8 | `void TODoorAncient08_set_state(TODoorAncient08 *, void *, int)` | R15 | juste (`mov.w @r5` ; r6 de la famille) |
| 17 | 8C0133EC | `int TObjAction_is_fleeing(TObjAction *)` | R16 | juste (`mov.l @(52,r4),r0 ; rts ; and r1,r0`) |
| 18 | 8C3D97F8 | `int TCP_ReadRetryNotify(int, void *, void *, void *)` | R18 | juste (`rts ; mov #0,r0` ; r5..r7 relayés) |
| 19 | 8C07DF50 | `void TItemMag_trigger_effect(TItemMag *, int)` | R15 | juste |
| 20 | 8C095AC4 | `void TObjEneMe1CanadinLeader_remove_member(TObjEneMe1CanadinLeader *, int)` | R15 | arité et retour justes ; r5 est comparé aux membres (`cmp/eq r5,r0`) : sans doute un pointeur, typé `int` |

**20/20** justes en arité et en retour ; 1 type imprécis (n° 20).

## 7. Impasses

- **Registre « fixé à tous les sites »** (696) : sur les preuves, l'arité lue est la bonne 75 fois
  sur 100 seulement (constantes et registres de travail posés avant l'appel). Pas de règle.
- **Paramètres rangés en mémoire** : essayé de suivre la destination du rangement
  (`storedto` dans `flow.py`). Les champs de `classes.h` à cette place sont surtout des `u32`
  génériques (preuves : `u32`, `int` et `void *` mêlés) ; les rangements en pile seuls sont des
  initialisations de structures locales. Le relais après rangement en pile (variante de R3),
  essayé, ne tombait que dans du code SHC, sans preuve, et l'en-tête y contredit R3 12 fois sur
  16 : abandonné, `flow.py` rétabli.
- **`return f();` vers un appelé sans verdict** : 135 valeurs contre 130 `void` dans les preuves
  (fabriques `create` contre gestionnaires). Indécidable sans le type de la table appelante.
- **Souches sans appelant direct** (318, `rts ; nop`, `rts ; mov #0,r0`) : rien ne dit les
  arguments que passe la table. Non signées.
- **Validation par les appels virtuels** : trop peu de sites typés (32 slots) et registres posés
  bruités ; R15 reste calibrée contre les preuves seulement.
- **Contradictions preuve ↔ nom** relevées en passant (domaine US1) : 8C1CA718 et 8C23A2AC sont
  prouvées `TWindowQuantity_ctor` / `TWindowDeposit_ctor` (rendent `this`) mais nommées
  `*_render` et placées dans un slot `render` ; 8C0DE85C est prouvée `window_frame_create`, nommée
  `window_rect_info_create`. La preuve l'emporte dans `signatures.csv`.

## 8. Points pour l'agent principal

- Les chiffres dépendent de `classes.h`, `vtables.csv`, `method-names.csv`, `functions.csv` et de
  `tests/mwshc` (notes de concordance) à l'instant du dernier passage (après les commits US1 et
  US4). À l'intégration : `infer_signatures.py`, puis `gen_types.py`, deux fois (point fixe à la
  deuxième passe vérifié ici).
- `build/signatures/` n'a pas été touché (intermédiaires du chantier dans `build/p20-us2/`, via
  `SIG_BUILD`). `this-only.csv` n'est pas régénéré.
- `coverage.py` non lancé. `classes.h` non régénéré.
- Fichiers modifiés : `tools/signatures/synth.py` (R15–R20, R22), `tools/signatures/emit.py` et
  `tools/infer_signatures.py` (`SIG_BUILD`, docstring), `tools/gen_types.py` (fusion §3),
  `symbols/analysis-signatures.csv`, `symbols/signatures.csv`, `docs/45` (P2.22, P2.23, P2.24,
  index), ce document.
