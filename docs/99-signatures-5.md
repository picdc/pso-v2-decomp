# 99 — Signatures, cinquième passe (phase 22, US3)

_Rédigé le 2026-10-20. User story 3 de `specs/021-units-x2-signatures-fields/spec.md`._

**Point d'étape** : chantier terminé, **objectif SC-002 atteint**. `symbols/signatures.csv` passe
de **15 573 à 16 847** prototypes (77,8 % → **84,2 %** des 20 010 fonctions ; seuil : 16 008).
`symbols/analysis-signatures.csv` passe de 14 081 à 15 699 lignes. `check_types` vert.
`infer_signatures --check` et `gen_types --check` identiques (point fixe à la deuxième passe).
Aucune preuve n'a changé d'arité. **Une signature `analysis` perdue** (§5, prémisse fausse).
Échantillon de 20 nouvelles signatures (graine 2026) : **20/20** justes en arité et en retour,
4 types imprécis.

Suite de [90](90-signatures-4.md) (R15–R22), [77](77-type-precision.md) (R6–R14),
[72](72-signatures-3.md) (R1–R5). Méthode de [30](30-signatures.md).

## 1. Rejets mesurés au début du chantier

Fonctions absentes de `signatures.csv`, raison de rejet de `synth.py` (code de HEAD, entrées du
moment) :

| Rejet | Fonctions |
|---|---:|
| retour indéterminé, aucun appelant direct | 669 + 115 |
| paramètre « opaque » r4 / r5 / r6 / r7 | 544 + 485 + 288 + 106 |
| registre suivant « fixé à tous les sites » | 339 + 246 + 85 + 35 |
| souche sans appelant direct | 318 |
| registre vivant à un appel indirect | ≈ 500 |
| autres (runtime, `fschg`, pile atypique, `FUN_`…) | ≈ 700 |

Les paramètres « opaques » se décomposent ainsi (flot de `flow.py`) : rangés en mémoire
seulement (≈ 700), lus sans aucun usage enregistré (≈ 450), dernier paramètre seulement relayé
avec des sites d'appel (≈ 200).

## 2. Calibrage

Comme en [90](90-signatures-4.md) §2 : `synth.py` ignore les preuves ; chaque règle est mesurée
contre les prototypes `def` non triviaux de `symbols/proof-signatures.csv` (5 249 preuves,
base deux fois plus large qu'en phase 20). Seuil : 95 % sur l'arité et le retour. Pour le code
SHC, deuxième référence : les en-têtes Katana (`symbols/sdk-prototypes.csv`).

Outillage de travail (non versionné) : `build/p22-us3/` (`calib.py`, `diff.py`, `sigdiff.py`,
`evalsig.sh` qui rejoue `gen_types` sur une copie de `symbols/`, `headroot/` = outils de HEAD).
Intermédiaires dans `build/p22-us3/full` via `SIG_BUILD`.

## 3. Règles ajoutées (`tools/signatures/synth.py`)

| Règle | Accord sur toutes les preuves | Nouvelles lignes `signatures.csv` qui la citent | Nouvelles lignes à preuve : arité et retour égaux |
|---|---:|---:|---:|
| R23 r0 recopié d'un résultat d'appel avant chaque `rts` → valeur | **480/480** retours | 209 | 195/195 retours (194 arités ; 1 R18 plus longue) |
| R24 paramètre lu sans usage qui le type → paramètre (`void *`) | **184/184** arités | 434 | 92/95 (3 « preuve plus courte » de slot R15) |
| R25 paramètre seulement rangé (mot) → paramètre (`int`) | **150/150** arités | 625 | 31/32 (1 retour : R1, §6) |

Sur les 278 nouvelles lignes qui ont une preuve : arité et retour égaux **273** (98,2 %), retour
égal 277, arité au moins égale à la preuve 278/278.

**R23 — valeur recopiée** ([45 P2.27](45-codegen-patterns.md)). Sur chaque chemin de retour,
r0 est écrit par la fonction elle-même (drapeau « écrit et non relu » du flot) et au moins un
chemin rend la valeur d'un appel (`p = heap_alloc(n); if (p) ctor(p); return p;` →
`mov r14,r0 ; rts`). Les fabriques `create` sans appelant direct étaient « retour
indéterminé ». Type : celui de l'appelé quand tous concordent (`void *` de `heap_alloc`,
ensuite `T *` par R6), sinon `int`. La règle **corrige aussi** le verdict de phase 7 « r0
registre de travail, ignoré par ≥ 2 appelants → `void` » : 10 preuves à valeur l'avaient, et 7
fonctions SDK dont l'en-tête dit `int` (`sdShotSetPan`, `sdShotStop`, `sdSysSetSlotMax`,
`sdSndSetPanMode`, `sdPstmResetPrm`, `kdRecvFrame`…). 18 lignes `analysis` passent ainsi de
`void` à une valeur.

**R24 — paramètre lu sans usage typant** ([45 P2.28](45-codegen-patterns.md)). Un registre
r4..r7 lu avant écriture mais sans usage enregistré par le flot (recopie dans un registre
sauvegardé jamais relu, comme `mov r4,r13` des `TODoorAncient*_create(void *rec)` ; addition
`add r5,r0`, que `flow.py` ne compte pas ; `tst`) est un paramètre. Type des preuves : 160
pointeurs, 24 entiers → `void *`. La fusion (`gen_types.py`) garde l'entier d'une preuve face à
ce `void *` par défaut (comme R3/R18).

**R25 — paramètre seulement rangé** ([45 P2.29](45-codegen-patterns.md)). Rangé en mot
(éventuellement aussi relayé), sans autre usage : un paramètre. Le type n'est pas établi
(preuves : 62 `int`, 62 pointeurs, 8 `u32`) : `int` par défaut. `pointers.py` en fait un nœud
« tentatif » (comme les retours de R6) : il devient `T *` seulement si tous les appelants passent
un pointeur typé (flot (a)).

**Garde-fous de propagation.**
- Les types par défaut de R24/R25 (`UNTYPED`) ne se propagent pas aux appelants
  (`callee_param_type`) : sans cela, 40 signatures existantes étaient perdues (« pointeur chez
  les appelants, passé à int ») et 360 lignes changeaient de types.
- **Priorité des en-têtes Katana conservée** : une passe de référence sans R23–R25 (même
  dynamique que `main`) donne `REF_OK`. Une fonction SDK avec en-tête compatible, hors
  `REF_OK`, reçoit le prototype de l'en-tête **avant** les passes (`HDR_FIRST`) : ses appelants
  le voient (`buLoadFile_wrap` 8C010240 relaie `s32 drive`). Sans cela, `syRtcSetDate` passait
  de l'arité 1 (en-tête) à `(void)` et des noms de paramètres d'en-tête disparaissaient.
- Conflits de types propagés : un `void *` est compatible avec tout pointeur
  (`ADXERR_ItoA2` 8C359400 passe r6 à `strlen(char *)` et à `ADXERR_ItoA(void *)`) ; quand les
  appelants passent des adresses, un paramètre entier de l'appelé ne fait pas un entier
  (`x509_parse_name` 8C231102) ; un r0 déréférencé ou passé à un pointeur reste un pointeur même
  s'il va aussi à un entier (`ask_seg_length` 8C1FA034). Ces trois assouplissements évitent
  autant de pertes ; ils ne jouent pas dans la passe de référence.
- `UNTYPED` est recalculé pour chaque fonction à chaque passe (sinon un type établi à la passe 2
  restait masqué : `vmsphys_check_file_chain` perdue).

**`gen_types.py`** : lit `flow.pkl` dans `SIG_BUILD` (comme `infer_signatures.py`) ; l'exception
« entier de la preuve contre `void *` de relais » s'étend à R24.

## 4. Chiffres

| | Début | Fin |
|---|---:|---:|
| `signatures.csv` | 15 573 (77,8 %) | **16 847 (84,2 %)** |
| `analysis-signatures.csv` | 14 081 | 15 699 |
| nouvelles lignes (dont provenance `analysis` / `proof` complétée) | — | 1 275 (1 262 / 13) |
| nouvelles dans le cœur (< 8C1F0000) / îlots SHC et SDK | — | 463 / 812 |
| fonctions encore sans signature | 4 437 | 3 163 |

Règles citées par les nouvelles lignes (une ligne peut en citer plusieurs) : R25 625, R24 434,
R23 209, R18 38, R20 21, R19b 21, R15 16, R17 8 ; 91 par propagation seule.

Rejets restants principaux : 608 + 135 retours indéterminés sans appelant direct, 705
« registre fixé à tous les sites », 318 souches, ≈ 490 registres vivants à un appel indirect,
125 opaques (dernier paramètre seulement relayé, avec sites), 115 runtime, 116 `FUN_`.

## 5. Lignes existantes touchées

- **1 signature perdue** : `sd_pstm_transfer_end_callback` 8C351AF6 (`void (void *)`, R1). Son
  seul chemin rend le r0 de `sdMemBlkExecuteCallback` (`jsr ; rts`). R1 l'acceptait parce que
  cet appelé était `void` (« r0 registre de travail ») ; R23 le rend `int`
  (`mov r13,r0 ; rts`, code d'erreur, comme les `sdShot*` de l'en-tête). `return g();` et
  `g();` donnent alors le même code : indécidable ([90](90-signatures-4.md) §7). La prémisse du
  `void` était fausse ; la ligne n'est pas rétablie artificiellement. À décider par l'agent
  principal.
- **Aucune arité de preuve changée.** 74 preuves changent de types seulement, surtout en mieux :
  classes plus dérivées (`TObjPlayer *` des `TTec*_ctor`, `TItemShootModel *` des
  `create_shot*`, `TObjControl * ctrl`, `TBoss4Type3 * parent`), `f32 *` des `TTec*_create_cast`,
  `s32` d'en-tête (`buLoadFile_wrap`). Moins bons : `vmu_load_guild_card_file*` `s32` → `int`,
  `TCameraEditor_edit_int_field` `int *` → `u32 *`, `get_current_map_area` `int` → `void *`.
- 7 preuves `decl` (`probable`) passent de `void` à une valeur par R23 (une déclaration ne
  prouve pas un retour ignoré) : `TCharaMaking_create`, `TObjBoss2Tunnel_create`,
  `int_list_ctor`, `entry8_empty_ctor`…
- 18 lignes `analysis` `void` → valeur (R23, §3) ; 63 lignes `analysis` changent de types
  (propagation des nouveaux appelés : `s32`↔`int`, `void *`↔`int`, noms d'en-tête rendus à
  `buDeleteFile`).

## 6. Auto-contrôle (20 nouvelles signatures, graine 2026)

Tirage parmi les 1 275 nouvelles lignes, relues au désassemblage.

| # | Adresse | Signature | Règle | Verdict |
|---|---|---|---|---|
| 1 | 8C129310 | `TContainerAncient01 * TContainerAncient01_ctor(this, TObject *, void *)` | R24 | juste (r6 → r14, passé en r5 à un appel virtuel) |
| 2 | 8C23F7E8 | `int ntInfGetURL(int)` | R25 | arité et retour justes ; r4 est le tampon copié (`mov.l @r15,r4 ; jsr` de 52 octets) : pointeur, typé `int` |
| 3 | 8C37CCC8 | `int kdSetARControlEx(int, void *, int)` | R25 | juste (r6 rangé et relayé ; rend une constante) |
| 4 | 8C3800A4 | `int vmsfs_getword_big(void *, void *)` | R24 | arité et retour justes (`add r5,r4 ; mov.w @r4 ; swap.b ; extu.w`) ; r5 est un décalage, typé `void *` |
| 5 | 8C0FA5E0 | `void TObjEneSlimeOne_enter_tail_attack(TObjEneSlimeOne *)` | R19a | juste |
| 6 | 8C1E535C | `TOContainerAncientEnemy * TOContainerAncientEnemyCommon_create(void *)` | R18, R23 | juste (`new T`) |
| 7 | 8C3D5AC6 | `int pd_receiver2(void *, void *, s32)` | R24, R23 | arité et retour justes (r14 = r0 d'un appel ou 0) ; r5 n'est que testé (`tst r5,r5`) : drapeau, typé `void *` |
| 8 | 8C412088 | `void MPVABDEC_EraseBlock6(void *)` | R24 | juste (`add r4,r1` puis 0x600 octets mis à zéro) |
| 9 | 8C3BBA3C | `void njCnkBezierMotionF(void *, void *, void *)` | R24 | juste |
| 10 | 8C365DEC | `void SJRBF_EntryErrFunc(void *, int, int)` | R25 | juste (`mov.l r5,@(40,r4) ; rts ; mov.l r6,@(44,r4)`) |
| 11 | 8C3C448A | `int kmSetGlobalClipping(int, int)` | R25 | juste (r4, r5 rangés ; `rts ; mov #0,r0`) |
| 12 | 8C3AD664 | `int njCnkSimplePolygonD8EnvDbClip(void *, int, int, void *)` | R25, R23 | juste |
| 13 | 8C3766E6 | `int gdFsDaGetInfoG(int)` | R25 | juste en arité et retour (r4 rangé en pile) |
| 14 | 8C3CD860 | `void * njCnkDirectPlist(s16 *, void *, void *, void *, int)` | propagation | juste |
| 15 | 8C36C9B0 | `void SFBUF_SetUoch(void *, int, int, void *)` | R24 | juste (r4 base additionnée, r7 recopié) |
| 16 | 8C1F769A | `int ask_word_refs_set_flag(void *, s32, int)` | R24 | juste (r4 additionné à l'indice, r5 borne `cmp/ge`) |
| 17 | 8C01472C | `void light_apply_global_direction(TLightNinja *)` | R24 | juste (`add #32,r4` puis saut terminal) |
| 18 | 8C3DB9D4 | `void udp_rcv_call(int, int, int, s16, int, u16)` | R25 | juste |
| 19 | 8C0C3DF0 | `void motion_key_find_interval(void *, int, void *, void *, void *, void *, f32)` | R24 | juste |
| 20 | 8C10F630 | `int npc_target_list_partition(int, u16 *, int, int)` | R24 | arité et retour justes ; r5 lu en `fmov @(8+12*i)` : pointeur juste, pointé `u16` faux |

**20/20** justes en arité et en retour ; **4 types imprécis** (n° 2, 4, 7, 20 : types par
défaut de R24/R25 ou pointé propagé).

## 7. Impasses

- **`return g();` vers un appelé à valeur, sans appelant direct** : indécidable
  (sd_pstm_transfer_end_callback, §5 ; 608 fonctions restent « retour indéterminé »).
- **Familles de rappels** : regrouper les fonctions passées au même paramètre du même appelé
  (comme un slot de vtable) ne touche que 48 fonctions rejetées ; les tables de données typées
  n'ont pas été exploitées. Non fait.
- **Souches sans appelant direct** (318) : inchangé ; l'arité se lirait chez l'appelant de la
  table, non suivi.
- **Registre « fixé à tous les sites »** : inchangé (75 % d'accord, [90](90-signatures-4.md) §7).
- **Types de R24/R25** : par défaut (`void *` / `int`) ; les additions (`add rM,rN`) ne sont pas
  des usages dans `flow.py`, ce qui mêle pointeurs et décalages dans R24.

## 8. Points pour l'agent principal

- Fichiers modifiés : `tools/signatures/synth.py` (R23–R25, passe de référence, `HDR_FIRST`,
  `UNTYPED`, assouplissements), `tools/signatures/pointers.py` (paramètres R25 tentatifs),
  `tools/gen_types.py` (`SIG_BUILD`, exception R24), `tools/infer_signatures.py` (docstring),
  `symbols/analysis-signatures.csv`, `symbols/signatures.csv`, `docs/45` (P2.27–P2.29, index),
  ce document. `symbols/types/commands.h` régénéré identique.
- Chiffres pris sur les entrées du moment (`classes.h`, `class-fields.csv` modifiés par US4 ;
  nouvelles unités US1/US2). À l'intégration : `infer_signatures.py` puis `gen_types.py`, deux
  fois. `infer_signatures` prend ≈ 170 s (passe de référence en plus).
- `build/signatures/` non touché (intermédiaires dans `build/p22-us3/`). `coverage.py` non lancé.
- `check_proofs_symbols` : 1 contradiction ouverte, hors de ce chantier (nom `FUN_8c267594`
  contre la preuve `TAdSerialRegister_leave_done`, domaine US2).
- Décider du sort de la perte de §5.
