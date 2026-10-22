# 143 — Signatures, treizième passe (phase 41, US2)

_Rédigé le 2026-10-22. User story 2 de `specs/040-units-signatures-13/`._

**Point d'étape** : arrêt propre avant l'objectif (consigne d'économie).
**Objectif non atteint** : `symbols/signatures.csv` passe de **19 295 à 19 354** prototypes
(+59 nets : 60 nouveaux, 1 retiré ; seuil : 19 395 ; 96,7 % des 20 009 fonctions).
`analysis-signatures.csv` : 18 610 → 18 701 lignes (hors en-tête). Autres critères tenus : `check_types`
0 erreur ; `gen_types --check` identique ; point fixe au deuxième tour ;
`check_proofs_symbols` : 0 contradiction ouverte, 0 exception périmée ; Ghidra (§5).

Suite de [141](141-signatures-12.md). Code : `tools/signatures/synth.py` (drapeau `P41`).
Types : trois structures ajoutées à `symbols/types/base.h`.

## 1. Types ajoutés (`symbols/types/base.h`)

| Type | Taille | Champs | Sources |
|---|---:|---|---|
| `Attack` | 0x8 | `s32 type` +0, `f32 power` +4 | preuves `TItemEffHeaven.cpp`, `TTec*.cpp` ; newserv 6x0C `{effect_type; amount}` ; usages 8C029CF2 (switch 2..18), 8C047EA8 (`fcmp/gt`) |
| `ChatOptions` | 0x8 | `s8 a`, `s8 b`, `s16 c`, `s32 d` | `gap_8C21C85C.cpp` (decl, site 8C21CD02 : `mov.b`, `mov.b`, `mov.w`, `mov.l`) |
| `PlayerTag` | 0x8 | `s32 tag`, `s32 number` | `unit_8C217FD0.cpp` (decl, site 8C21838A, `TProtocol` +0xA6C) ; newserv 40 |

Un seul type `Attack` pour l'attaque et l'effet d'état : `receive_attack` relaie sa structure
telle quelle aux slots 60 et 61 (8C048AA6, 8C048B3A), comme `player_add_status_effect`
(8C029DCC) ; `sub6x0C_handler` la copie depuis la commande 6x0C.

## 2. Règles ajoutées

| Règle | Calibrage | Effet |
|---|---|---:|
| AB1 structure de 8 octets par valeur (P2.13, P2.56) | sites : 89 appels virtuels et 17 directs, tous à zone de 8 octets | 12 |
| AB2 R26 dans AA1 : site qui n'écrit pas le registre pour l'appel | (R26 : 55/55) | 1 |
| AB3 R16 pour un slot flottant aussi appelé en direct | — (1 cas relu, épilogue `fmov fr15,fr0`) | 3 avec AB1 |
| AB4 chemin frais + chemin de déchet : valeur | en-têtes Katana 18/18 | 5 changées |
| AB5 « r0 registre de travail » avec un seul appelant | `def` 785/786 void, en-têtes 37/37 | 25 |
| AB6 passes de synthèse jusqu'au point fixe (9 au lieu de 3) | propagation seule | 9 nets |
| AB7 dernier registre relayé, recopié d'un autre paramètre à chaque site | `def` 6/6 | 8 |

**AB1.** La zone d'arguments de 8 octets est reconnue par `arg_area_copy` (AA3). Fonction
directe : chaque appelant la réserve. Slot virtuel : chaque appel virtuel du slot (vptr +0x18)
qui réserve une zone en réserve 8 octets, et chaque appel direct de la famille aussi.
Le type vient d'une table par adresse ou par (vtable racine, slot), `STRUCT8_TYPES`.
Le paramètre est inséré après les entiers (ordre de `TItemEffHeaven.cpp`).
Signées : 7 `receive_attack` (`TObjAction`, `TObjContainerBase`, `TObjEneSlimeOne`, `TOMine`,
`TContainerAncient01`, `TBoss3VoloptP02`, `TOCtrlDubchik`), `TObjAction_apply_attack_status`,
`_apply_defense_status`, `TObjPlayer_send_status_change`, `player_add_status_effect`,
`player_remove_status_effect`, `TProtocol_send_chat`, `TProtocol_send_find_user`.

**AB2.** `TObjAction_receive_attack` : r7 est un compteur de boucle dans `TBoss3VoloptP02`
(dernier contact : `cmp/gt r7,r13`), jamais écrit pour l'appel.

**AB3.** Les filles appellent la base puis posent `fldi0 fr0` : le retour de la base est ignoré
mais le slot rend un `f32` (`fmov fr15,fr0` en 8C048F4E).

**AB4.** Les 5 `void` suspects de [141] : `cvFsReqWr`, `cvFsGetFreeSize`, `mpvdec_DecSlice`,
`_GenerateIRQ__FUs`, `mpvabdec_IntraAc` → `int`. Cascade : `MPVABDEC_IntraBlock`,
`MPVABDEC_NintraBlock` (`return g();`).

**AB5.** Un appelant unique qui ignore r0 et aucun chemin ne laisse une valeur fraîche
(garde AA2) : `void`. Placé après AA2 (`snd_midi_load_banks` reste `int`).

**AB6.** La troisième passe changeait encore 327 prototypes : les chaînes de constructeurs
(`TObjColli_ctor` → `TObjMotion_ctor` → `TObjAction_ctor` → …) n'étaient pas propagées.
Point fixe atteint à la passe 9. Gain : 10 constructeurs et 2 fonctions ; 1 retrait
(`ssl2_encrypt`, conflit pointeur/entier désormais détecté).

**AB7.** `create(rec)` passe `rec` par `mov r4,r6` ; le constructeur le relaie au parent, qui le
lit (P8.96). Avec un chargement au site la règle donne `def` 1/6 (`TQuadSprite*_ctor`) :
forme exclue.

## 3. Pistes rejetées

- AB7 sur tout site « frais » : `def` 10/15 (73 %). Rejeté.
- Retour indéterminé sans appelant direct (161) : trop peu de preuves (4 void, 1 valeur,
  2 en-têtes à valeur). Non calibrable.
- Registres vivants à un appel indirect, BIOS `gdGdc*`, `syBtFl*`, `kbCfg*` : aucun en-tête
  Katana R10.1. Impasse.

## 4. Lignes existantes touchées

- **Retirée** : `ssl2_encrypt` 8C237D88 (r6 : pointeur chez les appelants, passé à un `int`).
- **Retours** : 5 `void` → `int` (AB4).
- **Types** (≈46 lignes, propagation d'AB6/AB1) : `int` → `s32` ou `void *` dans des
  bibliothèques (vmsfs, kmtex, ARP, SFD) ; troisième paramètre `int` → `void *` de la famille
  `receive_attack` (`TOHangceilingCave01Base`, `TEffFreeze` [preuve], `TOVS2Wall01`) ;
  `TObjNpc*_ctor` `TObject *` → `TObjControl *` [preuves] ; `TWindowMenuIconLine_add_checkbox_item`
  `int value` → `void *` [preuve] ; `TObjEneSlime_split` `void *` → `f32 *`.

## 5. Ghidra

Copie `build/ghidra-p41-2` : `ApplyTypes` (types, `signatures.csv`, `this-only.csv`),
`ApplyFpscrConvention`, `ApplyIndirectFpscr`, puis `ExportDecomp` vers
`build/p41-us2/f2/decomp`. **ApplyTypes : 19 400 appliqués, 0 illisible, 0 échec ;
ExportDecomp : 20 009 décompilées, 0 échec.** Exemple :
`f32 TObjAction_receive_attack(TObjAction *this,void *arg2,void *arg3,Attack attack)`.

Outillage non versionné : `build/p41-us2/` (`final.sh`, `fast.sh`, `ghidra.sh`, `s8.py`,
`vs8.py`, `vg.py`, `st.py`, `dbg.py`, `sigdiff.py`).

## 6. Auto-contrôle (20 nouvelles signatures, graine 2026)

| # | Adresse | Signature | Règle | Verdict |
|---|---|---|---|---|
| 1 | 8C0473EC | `void TObjAction_apply_defense_status(TObjAction *, Attack)` | AB1 | juste (zone de 8 octets, 8C048B3A) |
| 2 | 8C0E3A94 | `TObjEnePackBase * TObjEnePackBase_ctor(this, TObjControl *)` | AB6 | juste |
| 3 | 8C1C3060 | `TAdVMPlayer * TAdVMPlayer_ctor(this, TAdStartMenu *)` | AB6 | juste au sens des règles |
| 4 | 8C411D58 | `int MPVABDEC_NintraBlock(void *, void *)` | AB4 cascade | juste au sens des règles |
| 5 | 8C243FBC | `void cmode_update_stage_best_time(s32)` | AB5 | juste au sens des règles |
| 6 | 8C047288 | `void TObjAction_apply_attack_status(TObjAction *, Attack)` | AB1 | juste (8C029DCC, 8C048AA6) |
| 7 | 8C085A70 | `TObjContainerAbeEnemy_ctor(this, TObject *, void *)` | AB7 | juste (`rec` en r6) |
| 8 | 8C1FE980 | `void ppp_send(void *)` | AB6 | juste au sens des règles |
| 9 | 8C209F1C | `void TItemEquipBase_deactivate(TItemEquipBase *)` | AB6 | juste au sens des règles |
| 10 | 8C1DA3D0 | `void city_season_board_select_event(void)` | AB5 | juste au sens des règles |
| 11 | 8C14E310 | `void TOTrapAncient02R_init_level(TOTrapAncient02R *)` | AB5 | juste au sens des règles |
| 12 | 8C1E7DF8 | `TObjWarpBoss_ctor(this, TObject *, void *)` | AB7 | juste (site 8C034076) |
| 13 | 8C3778C6 | `void pdSetKbdData(int, void *, int, void *)` | AB5 | juste au sens des règles |
| 14 | 8C369EA4 | `void mpvvlc_InitDcSiz(void)` | AB5 | juste au sens des règles |
| 15 | 8C1A177C | `f32 TOCtrlDubchik_receive_attack(this, void *, void *, Attack)` | AB1/AB3 | juste (8C1A1788..96) |
| 16 | 8C1F7446 | `void ask_dic_cache_init(void)` | AB5 | juste (P8.90) |
| 17 | 8C157FA8 | `TObjGoalWarpAncient_ctor(this, TObject *, void *)` | AB7 | juste au sens des règles |
| 18 | 8C089044 | `TObjMapWarpForest_ctor(this, TObject *, void *)` | AB7 | juste (site 8C034032) |
| 19 | 8C020968 | `void player_send_position_at_player_set(TObjPlayer *, u16)` | AB5 | juste au sens des règles |
| 20 | 8C3C1398 | `void kmi_list_remove(void *, void *)` | AB5 | juste au sens des règles |

**20/20** au sens des règles ; 7 relues au désassemblage.

## 7. Impasses et points ouverts

- **Objectif** : il manque 41 signatures. Le reste du réservoir demande des sources nouvelles
  (en-têtes BIOS, preuves pour les fonctions sans appelant direct).
- `TQuadSprite*_ctor` : le site charge `d` dans r6 et le parent le lit ; les preuves `def`
  `(this, parent)` l'omettent. Probablement `(this, parent, d)` ; non tranché.
- Les implémentations déjà signées du slot 25 qui ne lisent pas la pile n'ont pas reçu
  le paramètre `Attack` (lignes existantes laissées telles quelles).
- `ChatOptions` garde les champs de la preuve (`a`..`d`) ; newserv y voit `{unused;
  guild_card_number}` : nommage à revoir.
