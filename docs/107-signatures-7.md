# 107 — Signatures, septième passe (phase 24, US3)

_Rédigé le 2026-10-20. User story 3 de `specs/023-units-x2-signatures-fields-3/spec.md`._

**Point d'étape** : chantier terminé, **objectif SC-002 atteint**. `symbols/signatures.csv` passe
de **17 840 à 18 228** prototypes (89,2 % → **91,1 %** des 20 009 fonctions ; seuil : 18 209).
`symbols/analysis-signatures.csv` passe de 16 913 à 17 389 lignes. `check_types` vert.
`infer_signatures --check` et `gen_types --check` identiques : **point fixe au deuxième tour**.
**Aucune signature perdue. Aucune arité de preuve changée.** Décompilation vérifiée sur la copie
Ghidra `build/ghidra-p24-3` : les **446** fonctions nouvelles ou changées décompilent, **0 échec**.
`check_proofs_symbols` : 0 contradiction. Échantillon de 20 nouvelles signatures (graine 2026) :
20/20 justes en arité, 20/20 en retour au sens des règles (dont 2 `void` par lecture minimale V6).

Suite de [103](103-signatures-6.md) (S1, R26–R30), [99](99-signatures-5.md), [90](90-signatures-4.md),
[77](77-type-precision.md), [72](72-signatures-3.md).

## 1. Rejets au début du chantier

Code de HEAD sur les entrées du moment (`build/p24-us3/base`, identique à la sortie versionnée) :
2 169 fonctions sans signature. Principaux rejets : 345 + 112 retours indéterminés sans appelant
direct, 257 souches, 225 « r4 fixé à tous les sites », 234 registres vivants à un appel
indirect, 95 « r0 utilisé par un appelant mais non défini », 115 runtime, 53 `fschg`.

## 2. Calibrage

Comme en [103](103-signatures-6.md) §2 : `synth.py` ignore les preuves ; chaque règle est mesurée
contre les prototypes `def` non triviaux de `symbols/proof-signatures.csv` (hors `tail6_*`, bornes
inférieures). Seuil : 95 %. Pour le code SHC, deuxième référence : les en-têtes Katana.
Outillage de travail (non versionné) : `build/p24-us3/` (`vcal.py` V1, `v2cal.py` V2/V3,
`valcal.py`/`valcal2.py` V5, `v6cal*.py`/`v6hdr.py` V6, `v7cal.py`, `diff.py`, `sigdiff.py`,
`evalsig.sh`, `gh/DecompileList.java`). Intermédiaires dans `build/p24-us3/full` via `SIG_BUILD`.

## 3. Règles ajoutées (`tools/signatures/synth.py`, `vcalls.py`, `tools/gen_types.py`)

| Règle | Calibrage | Nouvelles signatures qui la citent |
|---|---:|---:|
| V1 appel virtuel de slot connu : registre relayé ou déchet | 326/326 « déchet » ; « relayé » : 0 preuve | 45 |
| V2 implémentation d'un slot à valeur : `return g();` typé | 6/6 retours | 9 |
| V3 r0 d'un appel virtuel à un slot `void` = relu (chaîne R19) | 4/4 retours | 0 (affine des notes) |
| V4 r0 rendu tel quel à des appelants qui le lisent → valeur (y compris l'appelé) | logique ; 5/5 preuves | 4 (+ verdicts corrigés) |
| V5 valeur calculée dans r0, non relue avant `rts` → valeur | 176/177 preuves ; en-têtes 77/81 | 150 |
| V6 `return g();` / r0 relu, aucun appelant ne lit r0 → `void` (lecture minimale) | 52/53 preuves mwshc ; en-têtes SHC 65/78 → limité au code mwshc | 60 |
| V7 `add #k,r4` avant chaque appel → pointeur intérieur (extension de R10) | (R10 : 9/9) | 0 (corrige 8C1F20BC) |
| V8 (fusion) preuve `def` `void` dont les appelants lisent r0/fr0 → retour de l'analyse | logique | 13 preuves à valeur |
| V9 méthode par préfixe qui ne lit pas r4 mais r5.. : r4 = `void *` | 4/4 arités | 27 |

97 nouvelles signatures ne citent aucune règle V : propagation (appelés nouvellement signés),
R25, R2, R24.

**V1 — appel virtuel de slot connu** ([45 P2.37](45-codegen-patterns.md)). `vcalls.py` reconnaît
`mov.l @(vp,rR),rV ; mov.l @(off,rV),rT ; jsr @rT` (et les formes `mov #off`/littéral `+ add`,
[45 P4.13](45-codegen-patterns.md)) par le flot typé de `pointers.TypedAnalyzer`, ou, à défaut
(boucles, origines fusionnées), par une lecture du code linéaire avant l'appel ; r4 doit tenir le
receveur. Receveur `this` d'une méthode de classe connue, vptr au bon décalage : famille
`(racine, slot)` ([90](90-signatures-4.md) R15). Receveur de classe inconnue, vptr en +0x18 :
toutes les familles racines des classes de `TObject` qui ont ce slot, qui doivent être lisibles ;
on garde l'arité la plus basse et la plus haute. Un registre r5..r7 laissé tel quel à l'appel est
un **déchet** au-delà de l'arité la plus haute (326/326 contre les preuves) ; il est **relayé**
(paramètre, type des implémentations sœurs ou `void *` non établi) dans l'arité la plus basse.
Aucune preuve ne départage le cas « relayé » : il reste marginal (les 45 nouvelles lignes V1
viennent du cas « déchet »). Effet : 234 → 141 rejets « vivant à un appel indirect ».

**V2 — slot à valeur.** Une implémentation d'une famille à valeur dont chaque chemin rend le r0
d'un appelé à prototype valeur (ou d'un appel virtuel à un slot à valeur), ou une valeur propre,
rend la valeur du slot (`TObjPlayer_update_poison` & co : 6/6 preuves).

**V3 — appel virtuel `void`.** Dans `void_paths` (R19), le r0 d'un appel virtuel dont la famille
est `void` compte comme relu (4/4 preuves). Aucune signature nouvelle à elle seule.

**V4 — r0 relayé à des appelants qui le lisent.** `RUSES` : si les appelants d'une fonction f
lisent son r0 et qu'un chemin de f rend tel quel le r0 d'un appelé g, g rend une valeur (point
fixe sur les chaînes). Ne joue qu'en dernier recours (à la place de « retour indéterminé ») et
écarte la règle de phase 7 « r0 registre de travail ignoré par ≥ 2 appelants » : `s16_add_clamped`
8C025764 rend l'excédent (`mov r3,r0 ; rts`), lu via `player_add_stat_*` par
`TItemEquipBase_apply_bonuses` (`mov r0,r6`) : `void` → `s16` (et les six `player_add_stat_*`,
preuves `decl` `void`, passent à `s16`). r0 d'un appel indirect rendu à des appelants qui le
lisent : défini.

**V5 — valeur calculée** ([45 P2.39](45-codegen-patterns.md)). Extension de R4/R17 : r0 écrit par la
fonction sur chaque chemin et non relu, calcul compris. Contre-exemple connu :
`short_mail_swap_entries` (preuve `void`), `njSetPvmTextureList` (en-tête).

**V6 — lecture minimale `void`** ([45 P2.38](45-codegen-patterns.md)). Sur chaque chemin r0 est
relu après sa dernière écriture ou laissé par un appel (`return g();` ≡ `g();` à l'octet), aucun
appelant ne lit r0, pas de flottant possible : `void`. Ce n'est **pas un verdict** : la forme est
indécidable à l'octet, `void` est la lecture qui compile à l'identique et que les preuves écrivent
(52/53 ; la 53e rend un `T *` d'allocation). Garde-fous : code du jeu compilé par mwshc seulement
(8C010000..8C290178 hors îlots SHC/runtime de `source-layout.csv` et hors SDK : les en-têtes Katana
y donnent 65 `void` contre 13 valeurs, 83 %) ; pas de constructeur, destructeur ou ajusteur ; pas
d'appelé qui rend un pointeur typé ; implémentation de slot seulement si la famille n'a aucun
verdict. Les fonctions ainsi signées (`WEAKVOID`) ne servent pas de verdict `void` à d'autres
règles (R19 `chain_void`, R23, R1, garde `defined`).

**V7 — pointeur intérieur.** R10 ([77](77-type-precision.md)) exigeait que l'appelant passe son
propre paramètre + k. Ici la dernière écriture de r4 avant chaque appel est `add #k,r4` (k ≠ 0),
l'objet venant d'un chargement ([45 P2.40](45-codegen-patterns.md)). Cas : `TWindowComCard_set_card_text`
8C1F20BC (signalé par l'US2) reçoit `&w->parts` (`mov.l @r15,r4 ; jsr ; add #44,r4`) : `this`
`TWindowComCard *` → `void *`. La contradiction `this` ouverte de `check_proofs_symbols` disparaît.

**V8 — fusion (`gen_types.py`).** Une preuve `def` qui écrit `void` alors que l'analyse établit
que les appelants lisent r0/fr0 : la définition laisse la valeur du dernier appel (P2.38), elle ne
prouve pas `void`. Le retour de l'analyse est gardé, la confiance passe à `probable`. 13 preuves :
`vec3_normalize_safe` 8C04209C (signalée par l'US2 ; fr0 = longueur de `njUnitVector` ou 0.0 du
`fldi0` des mises à zéro, lue par 26 appelants ; trois unités la déclarent `float`), 9 enveloppes
`tail6_*` de `families_p12.cpp` (`is_offline_game_wrap`, `scene_get_file_size`…),
`TCameraEditor_create_behaviour`, `TWindowSubComCard_create_message_window` et `…2` (déjà notées en
[103](103-signatures-6.md) §6).

**V9 — méthode par préfixe sans `this` lu.** Si r5.. est lu, r4 est un paramètre (arité prouvée
par les lectures) ; la classe du préfixe ne l'est pas ([45 P2.9](45-codegen-patterns.md)) : `void *`
non établi. Les 4 preuves concernées ont cette arité.

**Ajustement R22.** Un paramètre « passé tel quel à un paramètre `void *` » d'un appelé (lui-même
un relais R3) cède au type entier de l'en-tête Katana, comme le relais R3 : évite que les
nouvelles signatures de `mpdrv_set_bread*` dégradent `kdSetBlockRead/Write` (`s32` → `void *`).

## 4. Chiffres

| | Début | Fin |
|---|---:|---:|
| `signatures.csv` | 17 840 (89,2 %) | **18 228 (91,1 %)** |
| `analysis-signatures.csv` | 16 913 | 17 389 |
| nouvelles signatures (`analysis` / `proof`) | — | 388 (382 / 6) |
| dont cœur (< 8C1F0000) / au-delà (îlots SHC, SDK, réseau) | — | 148 / 240 |
| perdues | — | 0 |
| décompilations vérifiées (nouvelles ou changées) | — | 446, 0 échec |

Règles citées par les nouvelles signatures : V5 150, V6 60, V1 45, V9 27, V2 9, V4 4 ; 97 sans
règle V. Point fixe : 2 tours (`infer_signatures` + `gen_types`).

Rejets restants principaux : ≈ 310 retours indéterminés (dont ≈ 200 dans les îlots SHC/SDK, où V6
ne s'applique pas), 257 souches, 225 « r4 fixé à tous les sites », 141 vivants à un appel
indirect (133 appels par pointeur de fonction, non virtuels), 115 runtime, 53 `fschg`.

## 5. Lignes existantes touchées

- **Aucune signature perdue, aucune arité de preuve changée.**
- Retours de preuves : 13 `def` `void` → valeur (V8, ci-dessus) ; 8 `decl` `void` → valeur
  (`player_add_stat_*` en `s16` par V4, `object_sets_spawn_group`,
  `TItemShootParticle_set_particle`).
- Types de preuves `certain` (19) : surtout mieux (`TObjPlayer_update_*` : `this` ;
  `mag_stats_add_*` : `u16 *` ; `TItemShootParticle *` des fabriques ; `s32` des en-têtes).
  Moins précis : `TObjEneMe3ShinowaReal_create` n'a plus de ligne d'analyse (V6 l'écarte : appelé à
  pointeur typé) ; `set_evt_op_stop` 8C187EEC `void * ev` → `s16 ev` : l'appelé
  `map_enemy_sets_spawn_wave` étend r4 (`exts.w`, [45 P2.4](45-codegen-patterns.md)), le `s16` est
  plus juste que la preuve (`decl` de l'appelé en `s16` dans `str_judgemes0.cpp`).
- `analysis` : 16 changements de types (`kd*Ex` : `void *` → `int` par l'appelé typé, `TItem_feed`
  r5 `int` → `void *`, `vt8C28CDAC_dtor` → `TObject *`), 1 retour (`s16_add_clamped`).

## 6. Décompilation (garde-fou)

Copie `build/ghidra-p24-3` : `ApplyTypes.java` (types, `signatures.csv`, `this-only.csv` régénéré
dans `build/p24-us3/full`), puis `ApplyFpscrConvention.java` et `ApplyIndirectFpscr.java` comme
`tools/rebuild.sh`, puis `build/p24-us3/gh/DecompileList.java` sur les 446 adresses dont la
signature est nouvelle ou changée : **446 décompilées, 0 échec**. `ApplyTypes` : 18 523 appliquées,
0 échec. Aucune signature nouvelle ne porte de flottant sur une fonction `fipr`/`ftrv` (garde de
phase 23 inchangée).

## 7. Auto-contrôle (20 nouvelles signatures, graine 2026)

| # | Adresse | Signature | Règle | Verdict |
|---|---|---|---|---|
| 1 | 8C09E168 | `void * object_set_entry_create(int, void *)` | propagation | juste (r5 lu, r4 rang 1 ; rend le r0 d'un appel de table ou 0) |
| 2 | 8C1F5C4E | `int caseD_f(void *)` | V5 | arité juste ; `mov r2,r0` (0) non relu : valeur |
| 3 | 8C362D4C | `int mwRnv2CalcWork(void *)` | V5 | juste (`add r4,r0` après le `bsr`) |
| 4 | 8C363BDE | `int mwMvfGetFreeFrm(void *)` | V5 | juste (0 ou un mot du tampon) |
| 5 | 8C38771C | `int njStartVertexTexPunchIntens(void *)` | V5 | juste (`rts ; mov r5,r0`) ; pointeur typé `int` |
| 6 | 8C097768 | `void TObjCMMainMenu_state_select(this)` | V6 | lecture minimale (dernier `jsr` puis `rts`) |
| 7 | 8C16B610 | `int TItem_to_inventory_entry(TItem *, void *)` | V1 | juste (slot 31, r5+8 relayé ; r6, r7 déchets ; 0/1) |
| 8 | 8C37E788 | `int mpdrv_set_bread_ns(void *, int×4)` | R25 | arité et retour justes |
| 9 | 8C381B7A | `int vmsfs_sysdiskfree(int)` | V5 | juste |
| 10 | 8C3706A8 | `int sfpl2_Pause(void *, int)` | V4 | juste (0 ou r0 du `bsr`, lu par `SFD_Pause`) |
| 11 | 8C253328 | `int challenge_min_cleared_stage_count(void)` | V5 | juste (`mov r14,r0 ; rts`) |
| 12 | 8C37DA80 | `int mpdrv_setcmd(…6)` | V5, R13 | arité et retour justes |
| 13 | 8C36B0D4 | `int MPVDEC_DecPicture(…4)` | R25 | arité et retour justes |
| 14 | 8C3DB558 | `int API_IP_Open(void *)` | V5 | juste (`mov r4,r0` / `or r4,r0`) |
| 15 | 8C360E96 | `int mwRnaGetNumRoom(void *)` | V5 | juste (−1 ou différence) |
| 16 | 8C3FF5F8 | `u8 _decrypt__FUc(u8)` | R14, R7 | juste |
| 17 | 8C37E67C | `int mpdrv_set_dreset(void *)` | R2 | retour juste (−2 ou r0 du `bsr`) |
| 18 | 8C34D94C | `int mw_sfd_create_rnvmv(int×4)` | R25 | arité et retour justes |
| 19 | 8C1A2170 | `void TObjNpcCloakroomBase_play_talk_se(this)` | V6 | lecture minimale (r0 de `se_play`) |
| 20 | 8C0110FC | `void TUdpSocket_send(this, int, int)` | V6, R25 | arité juste (r5 long, r6 mot rangés) ; lecture minimale |

**20/20** justes en arité ; retours conformes (dont 2 V6 par construction indécidables) ; types
imprécis : n° 5 (pointeur `int`), n° 2 et 8 (types par défaut).

## 8. Impasses

- **`TCameraCtrl_apply_behavior_goal` 8C0A0ED0** (signalé par l'US4) : reçoit le mode actif
  `(&DAT_8c30ed28)[DAT_8c47fac8]`, un `TCameraModeBase *` ([45 P4.29](45-codegen-patterns.md)). Le
  flot ne voit qu'un mot chargé (`L`) à l'unique site ; V7 ne s'applique pas (pas d'`add #k`).
  Aucune règle générale sûre : non corrigé (`TCameraCtrl * this` reste).
- **Cas « relayé » de V1** : aucune preuve ; gardé (logique de P2.12), 0 ligne ne repose que sur lui.
- **Appels par pointeur de fonction** (133 fonctions) : tables de rappels non reliées.
- **V6 hors code mwshc** : en-têtes à 83 % ; refusé. ≈ 200 retours indéterminés dans les îlots.
- **Souches** (257), **« r4 fixé à tous les sites »** (225 : écritures mortes à tous les sites,
  21 preuves égales contre 13 plus longues) : inchangés.
- Prototypes de l'US1 (`entity_apply_gravity_and_land`, `cnk_scroll_uv_by_texture_id`,
  `receive_attack`, ctor `TWindowFukidasi`, `TKeyBoardControl`, `str_after_tab` méthode) : preuves
  `def` dans `proofs.csv`, reprises par `proof_signatures.py` au rebuild ; rien de manuel.

## 9. Points pour l'agent principal

- Fichiers modifiés : `tools/signatures/synth.py` (V1–V7, V9, `_family`/`key_family`,
  `vcall_*`, `RUSES`, `WEAKVOID`, `is_mwshc_game`, R22 étendu, `P24`), `tools/signatures/vcalls.py`
  (nouveau), `tools/gen_types.py` (V8), `symbols/analysis-signatures.csv`,
  `symbols/signatures.csv`, ce document. `docs/45` : P2.37–P2.40 et 4 lignes d'index (déjà
  intégrés par le commit US1). `symbols/types/commands.h` régénéré identique.
- À l'intégration : `infer_signatures.py` puis `gen_types.py`, deux fois (point fixe au deuxième
  tour vérifié sur HEAD 67e0835 + ce chantier). `infer_signatures` prend ≈ 210 s.
- Marge : 18 228 pour un seuil de 18 209 (19 lignes). De nouvelles preuves ne retirent pas de
  lignes, mais V8/V6 dépendent des notes `analysis` : vérifier le total après le rebuild.
- `build/signatures/` non touché ; `coverage.py` non lancé.
