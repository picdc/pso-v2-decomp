# 119 — Signatures, huitième passe (phase 29, US2)

_Rédigé le 2026-10-21. User story 2 de `specs/028-units-signatures-8/` (tâche T003)._

**Point d'étape** : chantier terminé, **objectif SC-002 atteint**. `symbols/signatures.csv` passe
de **18 300 à 18 602** prototypes (91,5 % → **93,0 %** des 20 009 fonctions ; seuil : 18 600).
`symbols/analysis-signatures.csv` passe de 17 396 à 17 760 lignes. **Aucune signature perdue.
Aucune arité de preuve changée.** `check_types` : 0 erreur. Point fixe au deuxième tour
(`infer_signatures` + `gen_types` rejoués sur leurs propres sorties : identiques). Copie Ghidra
`build/ghidra-p29-2` : `ApplyTypes` (18 602 signatures appliquées, 0 échec) puis
`ExportDecomp` : **20 009 décompilées, 0 échec**. `check_proofs_symbols` : 0 contradiction,
0 exception périmée. Échantillon de 20 nouvelles signatures (graine 2026) : 20/20.

Suite de [107](107-signatures-7.md) (V1–V9), [103](103-signatures-6.md), [99](99-signatures-5.md).

## 1. Rejets au début du chantier

Code de HEAD sur les entrées du moment : sortie identique à la version versionnée. 1 709
fonctions sans signature. Principaux rejets : 267 retours indéterminés sans appelant direct,
251 souches sans appelant, 221 « r4 fixé à tous les sites », 113 runtime, 108 `FUN_` anonymes
(jamais synthétisées jusqu'ici), 65 « r5 fixé », 64 « r5..r7 vivants à un appel indirect ».

## 2. Calibrage

Comme en [107](107-signatures-7.md) §2 : `synth.py` ignore les preuves. Chaque règle est mesurée
contre les prototypes `def` non triviaux de `symbols/proof-signatures.csv`. Seuil : 95 %. Pour le
code SHC : en-têtes Katana (`symbols/sdk-prototypes.csv`) et noms décorés. Outillage de travail
(non versionné) : `build/p29-us2/` (`mcal.py`, `newcal.py`, `fixcal.py`, `r2cal.py`, `mixcal.py`,
`v6hdr.py`, `stubhdr.py`, `final.sh`, `ghidra.sh`, `gh/DecompileList.java`).

Sur l'ensemble des nouvelles lignes d'analyse qui ont une preuve : **66/66** concordent en arité
et en retour.

## 3. Règles ajoutées

| Règle | Fichier | Calibrage | Nouvelles signatures qui la citent |
|---|---|---:|---:|
| W1 arité déclarée par le nom décoré | `synth.py` | 559/562 fonctions décorées déjà signées | 79 |
| W2 souche du code du jeu sans appelant : aucun paramètre | `synth.py` | 49/49 preuves (arité et retour) | 83 |
| W3 fonctions `FUN_` synthétisées comme les autres | `synth.py` | 8/8 preuves | 91 |
| W4 r0 = paramètre (ou calcul sur lui) avant `rts` : valeur | `synth.py` | 4/4 preuves (+ logique de V5) | 34 |
| W5 r0 d'un appel indirect fusionné avec une constante, lu par les appelants | `synth.py` | 5/5 preuves | 8 |
| W6 SDK : site d'appel prouvé (`decl`) et en-tête Katana de même arité | `gen_types.py` | deux sources indépendantes | 3 |

Cinq nouvelles signatures ne citent aucune règle W (propagation, fusion de preuves `decl`).

**W1 — nom décoré** ([45 P4.20](45-codegen-patterns.md)). La décoration C++ d'un nom SHC
(`_li_set_mute__Fc`, `_SendIntToDevice__23CommonMemoryInformationFv`) donne l'arité exacte,
`this` compris. Elle remplace la garde d'arité (« rN fixé à tous les sites », souches) quand
elle couvre les registres lus et tient dans r4..r7 / fr4..fr11. Un registre vivant à un appel
indirect au-delà de cette arité n'est pas un paramètre relayé. Garde : un destructeur `__dt__`
dont un appelant écrit r5 est écarté (drapeau caché possible) ; les trois destructeurs signés
(8C3E1C70, 8C3EDDE6, 8C3EE0F0) n'ont pas de r5 écrit. Les 3 désaccords du calibrage lisent
moins de registres que déclaré : la règle leur ajoute les paramètres déclarés
(`_dp_will_eqm_be_ok__FUlUc` : `(void)` → `(u32, u8)`). Limite : une méthode statique ne se
distingue pas d'un membre par le nom (aucun cas parmi les 562).

**W2 — souche du jeu** ([45 P2.9](45-codegen-patterns.md)). Une fonction de 8 octets au plus,
sans registre lu ni appelant direct, dans le code du jeu compilé par mwshc (même périmètre que
V6), hors implémentation de slot : aucun paramètre. 49 preuves sur 49 (dont `weapon_store_is_active`
à valeur, `mov.l @r0,r0 ; rts`). Le retour suit les règles existantes. Refusé hors du jeu : en-têtes
Katana 23/26 souches sans paramètre (88 %), noms décorés 32/41 (78 %).

**W3 — fonctions anonymes.** Le rejet « anonyme » datait de la phase 7 sans justification
écrite. Les règles ne lisent pas les noms ; le nom `FUN_xxxxxxxx` dérive de l'adresse. 8 preuves
sur 8. Note : la taille d'une `FUN_` dans `functions.csv` est souvent tronquée (corps partagé,
8C38BE7C se poursuit après 8C38C180) ; le flot suit le graphe de contrôle et trouve les `rts`.

**W4 — paramètre rendu** ([45 P2.42](45-codegen-patterns.md)). r0 écrit sur chaque chemin par
une copie d'un paramètre (ou un calcul sur lui, ou mêlé à des constantes) et non relu avant
`rts` : une valeur. Type : celui du paramètre si chaque chemin le rend tel quel, sinon `int`.
Avant, « retour : paramètre ou adresse indéterminée » rejetait ces fonctions.

**W5 — appel indirect fusionné** ([45 P2.43](45-codegen-patterns.md)). Extension de V4 : le r0
d'un appel par pointeur, mêlé sur un chemin à une constante ou un chargement
(`return p ? p->vf() : 0;`), est défini quand des appelants lisent r0.

**W6 — fusion SDK** (`gen_types.py`). Une preuve `decl` sur une fonction du SDK sans signature
était ignorée. Elle est gardée quand l'en-tête Katana déclare la même arité entière et flottante :
`syBtExit`, `njColorBlendingMode`, `njInvertMatrix` (flot bloqué par `fschg` ou `braf`).

## 4. Chiffres

| | Début | Fin |
|---|---:|---:|
| `signatures.csv` | 18 300 (91,5 %) | **18 602 (93,0 %)** |
| `analysis-signatures.csv` | 17 396 | 17 760 |
| nouvelles signatures (`analysis` / `proof`) | — | 302 (297 / 5) |
| dont cœur (< 8C1F0000) / jeu au-delà / SDK et îlots | — | 94 / 44 / 164 |
| dont `FUN_` | — | 93 |
| perdues | — | 0 |
| décompilations (copie, `ExportDecomp`) | — | 20 009, 0 échec |

Rejets restants principaux : 269 retours indéterminés sans appelant (≈ 200 dans les îlots
SHC/SDK), 194 « r4 fixé à tous les sites », 125 souches (102 du SDK), 113 runtime.

## 5. Lignes existantes touchées

- **Aucune signature perdue, aucune arité de preuve changée.** 29 signatures changent.
- Arité (analyse, W1) : `_dp_will_eqm_be_ok__FUlUc`, `_Close__FP13_DTEDEV_CLOSE`,
  `_GetSCCFreeCount__10PacingOutQFv` (paramètres déclarés mais non lus).
- Points ouverts (§6) : `info_line_set_text`, `info_line_set_label`, `window_draw_blinking_cursor`
  et ses quatre appelants (second paramètre `TWindowBase *` → `void *` : c'est l'état de rendu).
- Types d'analyse : surtout plus justes (`kmi*alloc` : `s32` de l'en-tête au lieu de `void *` ;
  `_dp_init_rate_renegotiation__FUcT1` : `u8` du nom décoré ; `TWindowBase_find_overlapping` :
  `f32 *`, `this`). Moins précis : `buDeleteFile` perd les noms de paramètres de l'en-tête (le flot
  le signe désormais seul ; mêmes types) ; `cm_main_menu_current_entry_key` `s32` → `int` ;
  `shop_text_expand_tags` `char *` → `s8 *` (même octet signé).

## 6. Points ouverts traités

**8C1DC074 et 8C1DBFF4 (docs/112).** Le premier argument est une ligne d'information
(`set_line_text_by_value` 8C1DCA38 passe `lines[i]`, +0x30[i]), pas la fenêtre. Le nom
`TWindowMenuInfomation_line_set_text` faisait de r4 un `this` de fenêtre par le préfixe ; il
devient **`info_line_set_text`** (`symbols/analysis-names.csv`, nom de la preuve
`units/TWindowMenuInfomation.cpp`). Signatures : `void info_line_set_text(void * l | char * text)`
et `void info_line_set_label(void * l | …)` (le `TWindowMenuInfomation *` de 8C1DBFF4 venait de
8C1DC074). Aucune structure `InfoLine` dans `symbols/types` : `void *`. **L'exception `this` est
retirée** de `symbols/proof-exceptions.csv` ; `check_proofs_symbols` (noms superposés par
`--names`, puis sans) : 0 contradiction, 0 exception périmée.

**8C220664 (docs/116).** Les quatre appelants passent la valeur du slot +0x1C (`get_draw_rect`),
comme le second argument de `TWindowBase_draw_frame` (`TWindowSubSymbolChatFaceType_render` :
`st = vtable[7](); draw_frame(this, st); draw_cursor(this, st)` ; 8C220600 relaie son r5 en r4).
Ce n'est pas une fenêtre : le nom de classe était faux. Nouveau nom **`window_draw_blinking_cursor`**
(voisin de `window_draw_cursor_quads(long st, …)` 8C0DC508). Signature :
`void window_draw_blinking_cursor(void * s | f32 * pos | f32 size | f32 speed)`. La preuve garde son
étiquette `_TWindowBase_draw_cursor` (tests/mwshc non modifiés) : contrôle `nom` non bloquant.

**8C21AB00, 8C21ABC8, 8C21AC4C.** Ce sont des **méthodes** : `TWindowSubShortCut_run_task` écrit
`mov r14,r4` (this) dans le délai du `jsr` (8C21A8EE, 8C21A8FC) et l'unité prouvée
`units/TWindowSubShortCut.cpp` les déclare membres (`Menu *create_confirm_menu(); // 8C21AB00`).
Elles ne lisent ni `this` ni un membre. La signature doit rester **`(void)`** : c'est la forme libre
de [45 P2.9](45-codegen-patterns.md) que le pipeline applique à toute méthode dont `this` n'est pas
lu (`gen_types` : « this non lu retiré », 32 cas), et `families_p14_r3ide.cpp` la prouve à
l'identique. Les noms `TWindowSubShortCut_create_*` restent justes (classe de l'appelant et de la
déclaration). Aucun changement ; cas ajouté à [45 P2.30](45-codegen-patterns.md). Mesure plus
large (non appliquée) : 68 adresses ont une `def` plus courte qu'une `decl` d'un appelant prouvé.

## 7. Auto-contrôle (20 nouvelles signatures, graine 2026)

| # | Adresse | Signature | Règle | Verdict |
|---|---|---|---|---|
| 1 | 8C18D344 | `void FUN_8c18d344(void *)` | W3 | juste (r4 seul lu ; r0 relu par `fmov @r0`) |
| 2 | 8C38BE7C | `int FUN_8c38be7c(NjsSprite *, int, void *)` | W3 | juste (r4..r6 lus ; `mov #1,r0` puis `rts` en 8C38C1AE) |
| 3 | 8C3F0DC4 | `void FUN_8c3f0dc4(s8)` | W3 | juste (`exts.b r4` ; r5..r7 écrits avant lecture) |
| 4 | 8C3F1B84 | `void _dp_set_rts_cts_delay__FUc(u8)` | W1 | juste (`rts ; nop`, `FUc`) |
| 5 | 8C16749C | `void shield_editor_f2(void)` | W2 | lecture minimale (`rts ; nop`) |
| 6 | 8C25009C | `int FUN_8c25009c(void)` | W3 | juste (r4 écrit avant lecture ; `mov.l @r0,r0 ; rts`) |
| 7 | 8C3F6796 | `void _connect_dce_tx_rx__Fv(void)` | W1 | juste |
| 8 | 8C3E1C70 | `void __dt__23CommonMemoryInformationFv(CommonMemoryInformation *)` | W1 | juste (r5 non écrit au site) |
| 9 | 8C3F6A16 | `void _target_set_earth_relay__FUc(u8)` | W1 | juste |
| 10 | 8C3F6786 | `void _set_v25bis_sync_interface__Fv(void)` | W1 | juste |
| 11 | 8C3EE2EC | `s8 _GetPacingEvent__Fv(void)` | W1 | juste (`rts ; mov.b @r2,r0`) |
| 12 | 8C3FD840 | `void _reset(void)` | W1 | juste (r0 ignoré par 4 appelants) |
| 13 | 8C3E502C | `void _dce_sync_rx_direct_mode__Fv(void)` | W1 | juste |
| 14 | 8C263640 | `void dummy_key_cave01_load_assets_stub(void)` | W2 | lecture minimale |
| 15 | 8C01D3AC | `void entity_ids_release_stub(void)` | W2 | lecture minimale |
| 16 | 8C14EF48 | `void photon_magic_square_load_assets_stub(void)` | W2 | lecture minimale |
| 17 | 8C16A950 | `int TPlyItem_count_matching_items(TPlyItem *, void *)` | W5 | juste (0, chargement ou appel virtuel ; lu par 3/3 appelants) |
| 18 | 8C367FD8 | `void FUN_8c367fd8(void *)` | W3 | juste (`mov #-1,r5` puis trois `mov.l r5,@r4`) |
| 19 | 8C167450 | `void shield_editor_f3(void)` | W2 | lecture minimale |
| 20 | 8C3E6D44 | `int _DspDbInitDataBase(void)` | W1, W5 | juste (r0 de l'appel indirect ou `mov #0,r0` ; lu par 4/4) |

**20/20** justes en arité et en retour au sens des règles ; 5 souches W2 sont des lectures
minimales (indécidables à l'octet, comme V6). Types imprécis : n° 2 (`void *` r6), n° 17 (r5).

## 8. Impasses

- **« r4 fixé à tous les sites » (194)** : un site écrit le registre juste avant l'appel. Contre les
  preuves : 10 de même arité, 10 plus longues (fixcal) ; écrire `this` à tous les sites (r2cal) :
  43 contre 26. Indécidable à l'octet de l'appelée ; non traité.
- **Souches du SDK (102)** et **retours indéterminés SHC** : en-têtes 88 % et 86 % (`return g()`
  d'un appelé sans prototype), 69 % si l'appelé rend une valeur. Sous le seuil.
- **Chemins mêlés** (r0 frais sur certains chemins, relu sur d'autres) : 72 valeurs, 19 `void`
  (79 %). Non traité.
- **`def` plus courte que la `decl` d'un appelant prouvé** (68 adresses, dont les trois de §6) :
  la politique P2.9 garde la forme libre ; à revoir par l'agent principal si l'on veut que le site
  d'appel prouvé l'emporte (changerait des arités de preuves).
- Paramètres « opaques » (seulement relayés en dernier rang) : preuves partagées. Non traité.
