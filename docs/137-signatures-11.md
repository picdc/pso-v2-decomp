# 137 — Signatures, onzième passe (phase 38, US2)

_Rédigé le 2026-10-22. User story 2 de `specs/037-units-signatures-11/` (tâche T003)._

**Point d'étape** : chantier arrêté avant l'objectif, par économie d'usage. **SC-002 non atteint** :
`symbols/signatures.csv` passe de **19 129 à 19 212** prototypes (+83 ; seuil : 19 310 ;
96,0 % des 20 009 fonctions). `symbols/analysis-signatures.csv` passe de 18 387 à 18 486 lignes.
**Aucune signature perdue.** Les autres critères sont tenus : règles calibrées (§2) ; `check_types`
0 erreur ; `symbols/types/` inchangé ; point fixe au deuxième tour (`infer_signatures` +
`gen_types` rejoués sur leurs sorties : identiques ; `--check` des deux outils : identiques) ;
`check_proofs_symbols` : 0 contradiction ouverte, 0 exception périmée ; Ghidra (§6) ;
échantillon 20/20 (§7).

Suite de [129](129-signatures-10.md) (Y1, Y2) et [125](125-signatures-9.md) (X1–X11).

## 1. Mesure de départ

861 fonctions nommées sans signature (plus 30 `FUN_`). Rejets principaux :

| Motif | Jeu | SDK | Autre |
|---|---:|---:|---:|
| retour indéterminé (`return g();` sans appelant qui lise r0) | 35 | 157 | 24 |
| runtime (convention non standard) | — | 65 | 23 |
| rN vivant à un appel indirect | 8 | 60 | 12 |
| rN fixé à tous les sites | 50 | 32 | 13 |
| rN opaque (seulement relayé) | 41 | 46 | 8 |
| `fschg` / `fipr` + flottants | — | 54 | — |
| pile atypique (structure par valeur) | 27 | 10 | 14 |
| souche sans appelant direct | — | 40 | 9 |
| drapeaux `sp-unknown` / `braf` | 12 | 24 | 18 |

Outillage de travail (non versionné) : `build/p38-us2/` (`final.sh`, `fast.sh`, `ghidra.sh`,
`reasons2.py`, `rejlist.py`, `sigdiff.py`, `newcal.py`, `calrun.py`, `z1.py`..`z8.py`).

## 2. Règles ajoutées

| Règle | Où | Calibrage | Nouvelles signatures |
|---|---|---:|---:|
| Z1 `sub rK,r15` suivi par le flot (grand cadre) | `flow.py` | preuves des fonctions débloquées 14/14 | 21 |
| Z2 `switch` SHC par `braf` suivi par le flot | `flow.py` | noms décorés des débloquées 6/6 ; preuve 1/1 | 30 |
| Z3 prototypes des sources du runtime CodeWarrior | `synth.py` (`MWRT`) | bibliothèque identique à l'octet ; lectures ≤ prototype 18/18 | 18 |
| Z4 retour de la famille de slot des tables de fonctions C | `synth.py` (`TFAM`) | un contre les autres : 346/346 | 12 |
| Z5 arité de la famille (R15 pour ces tables) | `synth.py` | — (2 cas, relus) | 2 |

**Z1 — grand cadre** ([45 P2.50](45-codegen-patterns.md)). mwshc réserve un cadre de plus de
128 octets par `mov.l lit,r2 ; sub r2,r15`. Le flot ne traitait pas `sub` : r15 devenait inconnu
(drapeau `sp-unknown`), la fonction était écartée. r15 garde maintenant un décalage connu. Les
lignes d'analyse nouvelles ou changées des fonctions prouvées concordent : 14/14 (arité et
présence du retour ; `decl` comme borne inférieure). Exemples : `send_quest_flags_6x6F` 8C01AE00,
`TProtocol_send_chara_data_v2` 8C02EDF8, `TTecZondeEff_render` 8C0D10E8.

**Z2 — `switch` par `braf`** ([45 P7.41](45-codegen-patterns.md)). SHC compile un `switch` dense en
`mova table,r0 ; mov.w @(r0,rI),r0 ; braf r0` : la table suit le `braf`, chaque entrée est un
déplacement signé depuis braf + 4. Le flot suit désormais les cas (comme les tables `jmp @r0` de
[103] §3). La table s'arrête à l'adresse du premier cas. Contrôles : six noms décorés
(`_dp_transmit_PTT__FUcT1T1` 3 octets, `_v14Initialize__FUcT1T1T1` 4 octets, quatre `__Fv` sans
paramètre) ont l'arité synthétisée ; `njColorBlendingMode` (preuve `decl`) aussi. Six `vmsfs_*`
gagnent leur retour par leur appelant `vmsfs_c_dispatch`, désormais lu.

**Z3 — runtime Metrowerks.** `tests/mwshc/runtime_lib.c` prouve que le runtime lié
(8C18D360-8C18EF84) est `MSLRuntimeDC.LIB` à l'octet près. Ses fonctions C ont donc les prototypes
des sources du kit CodeWarrior for Dreamcast (`CPlusLib.h`, `NMWException.h`, `abort_exit.c`,
hors dépôt) : `__copy`, `__end__catch`, `__unexpected`, `__destroy_global_chain`,
`__call_static_initializers`, `__destroy_new_array`, `__destroy_arr`, `__construct_new_array`
(cinquième mot sur la pile), `__throw_catch_compare`, `__register_global_object`, `__throw`,
`__ptmf_test`, `exit`, `abort`. Les quatre destructeurs (`__dt__9exceptionFv`…) prennent le mot
caché de mwshc (`exts.w r5 ; cmp/pl`, comme la preuve de `TObject_dtor`) et rendent `this`.
Garde : registres et mots de pile lus ≤ prototype (18/18). Exclus : les assistants en assembleur
(`__ptmf_scall`, `__strcpy`, `_l_divs`…, `start`).

**Z4 — tables de fonctions C.** Un tableau de pointeurs dont les mots consécutifs désignent des
tables de fonctions rend ces tables sœurs (une même structure de pointeurs de fonctions) : les
fonctions d'un même slot partagent un prototype. Cas type : les tables de modules Sofdec
`{Init, Finish, ExecServer, Create, Destroy, Standby, Start, Stop, Pause, GetWrite, AddWrite,
GetRead, AddRead, Seek}` (SFADXT, SFAOAP, SFMEM, SFMPS, SFMPV, SFVOM), désignées par le tableau de
8C40055C. Vtables exclues (R15/R16 de [90]). Quand une fonction n'a pas de verdict de retour
(`return g();` sans appelant direct), elle prend celui de ses sœurs s'ils concordent (hors V6 et
hors Z4). Calibrage un contre les autres, fonctions distinctes : 346/346 (SDK 67 valeurs + 12 void,
jeu 267 void). Gain : `SFADXT_GetRead` (int, comme `SFMPV_GetRead`), les `*_AddRead`,
`SFADXT_Destroy`, `njCnkMotionData3`, `__init_dteapi_cc_f`.

**Z5 — arité de la famille.** Pour une fonction d'une table de Z4 vivante à un appel indirect :
l'arité est la plus grande lue par au moins deux sœurs sans appel indirect ; au-delà, registre
résiduel. Deux cas : `TObjEneMe1Canadin_release_assets` et `TObjEneDubchik_release_assets`
(`void (void)`, r6/r7 résiduels comme chez leurs sœurs).

## 3. Pistes essayées et rejetées

- **Retours SDK `return g();` avec g à valeur** : en-têtes Katana 41 valeurs / 37 void. Sans appui.
- **Verbe du nom** (`Get`, `Is`, `Cmp`…) sur les en-têtes : `Get*` → valeur 21/27, autres → void
  132/162. Sous 95 %. Non retenu (et fondé sur des noms).
- **Dernier registre seulement relayé à un appelé dont la preuve lit ce paramètre** (motif
  « opaque ») : 122/151 hors constructeurs (81 %). Non retenu.
- **Fonction qui ne lit aucun registre et appelle indirectement** (motif « vivant ») : sources
  18/20 (90 %). Non retenu.
- **Souches vides du SDK sans appelant** : noms décorés 23/32, en-têtes 8/9. Non retenu.
- **Structures par valeur** (« pile atypique », 51) : le type et la place du paramètre dans la
  liste ne se lisent pas ; le placement par Ghidra (registre ou pile) n'est pas vérifié. Non traité.

## 4. Chiffres

| | Début | Fin |
|---|---:|---:|
| `signatures.csv` | 19 129 (95,6 %) | **19 212 (96,0 %)** |
| `analysis-signatures.csv` | 18 387 | 18 486 |
| nouvelles signatures | — | 83 (Z1 21, Z2 30, Z3 18, Z4 12, Z5 2) |
| perdues | — | 0 |

Rejets restants principaux : 129 retours indéterminés (SDK), 65 runtime (SDK, `sh4nlfzn`),
60 « vivant » (SDK), 50 + 32 « fixé », 47 + 41 opaques, 45 `fschg`, 40 souches SDK.

## 5. Lignes existantes touchées

- `PP_fsm_send` 8C20103C : retour `void` → `s16` (son appelant `PP_fsm_proc`, désormais lu par Z2,
  utilise r0). `PP_fsm_sendreq` `int` → `s16`, `pp_fsm_send_term_ack` r6 `int` → `u8`.
- Trois lignes `proof probable` (`decl`) changent de type seulement : `this` au lieu de `p` pour
  `TProtocol_send_pso_data` / `_data2` (8C02F0C4, 8C02F138 ; méthodes de `TProtocol`, P4.29 à
  surveiller), `player_rebuild_inventory` `TObject *` → `TObjPlayer *`, `njColorBlendingMode`
  `mode` `int` → `u32`.
- Deux pointeurs typés (`NjsSphere *`, `NjsBox *`) et un type de paramètre de
  `FindExceptionHandler__…`.

## 6. Ghidra

Copie `build/ghidra-p38-2` : `ApplyTypes` (types, `signatures.csv`, `this-only.csv` de la sortie
finale), `ApplyFpscrConvention`, `ApplyIndirectFpscr`, puis `ExportDecomp` vers
`build/p38-us2/f1/decomp` (hors `build/decomp`). Résultat : `ApplyTypes` 19 325 appliqués (signatures et `this`), 0 échec ; **`ExportDecomp` : 20 009 décompilées, 0 échec**.

## 7. Auto-contrôle (20 nouvelles signatures, graine 2026)

| # | Adresse | Signature | Règle | Verdict |
|---|---|---|---|---|
| 1 | 8C18E4D4 | `void __call_static_initializers(void)` | Z3 | juste (source `StaticInitializers.cp`) |
| 2 | 8C36C2CA | `int SFADXT_Destroy(void *)` | Z4, Z5 | juste (sœurs `SFMPS_Destroy` / `SFMPV_Destroy` à valeur) |
| 3 | 8C3C9040 | `int kmChangeContextDSTBlendMode(u32)` | Z2 | juste (`cmp/hs` sur r4, table `braf`) |
| 4 | 8C3DE534 | `void atcom_basic_command(void)` | Z2 | juste |
| 5 | 8C18E42C | `bad_alloc * __dt__9bad_allocFv(bad_alloc * this, s16 flags)` | Z3 | juste (mot caché lu) |
| 6 | 8C2011CC | `void pp_fsm_opened(void *)` | Z2 (appelant lu) | juste (`mov r4,r14`, `@(44,r14)`) |
| 7 | 8C3F43A2 | `int roc_k56_rx_rate_code_state_90(u8)` | Z2 | juste (`extu.b r4,r0`, table `braf`) |
| 8 | 8C3ED5C2 | `u8 _get_dte_spd_mess__Fv(void)` | Z2 | juste (décoré `Fv`) |
| 9 | 8C383168 | `int vmsfs_fsetattr(int, void *, int, int)` | Z2 (appelant lu) | juste au sens des règles |
| 10 | 8C3EEB40 | `int roc_cc_get_tone_detector_table(int, int)` | Z2 | juste (r4 rangé en mot, r5 en octet ; types larges) |
| 11 | 8C3ED1C8 | `void _send_connect_message__Fv(void)` | Z2 | juste (décoré `Fv`) |
| 12 | 8C3C80A0 | `int kmProcessVertexRenderState(void *)` | Z2 | juste |
| 13 | 8C389380 | `int kmiFBControl(int ×6)` | Z1 | juste au sens des règles (r4..r7, pile +0/+4) |
| 14 | 8C201318 | `void PP_fsm_proc(void *, u32 *)` | Z2 | juste |
| 15 | 8C01AE00 | `void send_quest_flags_6x6F(int)` | Z1 | juste (`sub r2,r15`, r4 gardé dans r14) |
| 16 | 8C18D6BC | `void __unexpected(void * catchinfo)` | Z3 | juste |
| 17 | 8C18E4A4 | `void __destroy_global_chain(void)` | Z3 | juste |
| 18 | 8C20519C | `int mdm_scif_open(void)` | Z1 | juste (aucun registre lu) |
| 19 | 8C18D84C | `exception * __dt__9exceptionFv(exception * this, s16 flags)` | Z3 | juste (`exts.w r5 ; cmp/pl`) |
| 20 | 8C389C60 | `void kmiInitPAL(void)` | Z1 | juste |

**20/20** conformes en arité et en retour au sens des règles. Types imprécis : `int` pour des
paramètres étroits rangés (n° 10), `void *` génériques.

## 8. Impasses et points ouverts

- **SC-002** : il manque 98 signatures. Le réservoir restant est fait de cas indécidables à
  l'octet avec les sources actuelles (§3) : retours `return g();` du SDK, conventions du runtime
  SHC, registres vivants à des appels indirects, sites mixtes, structures par valeur.
- Piste ouverte : structures passées par valeur (51 fonctions, P2.13) — il faudrait vérifier
  comment Ghidra place un paramètre composite sur SH-4 avant d'en écrire.
- Piste ouverte : en-têtes Katana bloqués par une sauvegarde de contexte (`mwExecIdleSvr`,
  `syFbrSwitchToFiber`, `buExecServer` : le flot lit tous les registres).
- `__copy` : `pointers.py` type le retour `char *` (source : `void *`). Sans effet sur l'arité.
