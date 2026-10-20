# 103 — Signatures, sixième passe (phase 23, US3)

_Rédigé le 2026-10-20. User story 3 de `specs/022-units-x2-signatures-fields-2/spec.md`._

**Point d'étape** : chantier terminé, **objectif SC-002 atteint**. `symbols/signatures.csv` passe
de **16 871 à 17 821** prototypes (84,3 % → **89,1 %** des 20 010 fonctions ; seuil : 17 409).
`symbols/analysis-signatures.csv` passe de 15 702 à 16 920 lignes. `check_types` vert.
`infer_signatures --check` et `gen_types --check` identiques : **point fixe au deuxième tour**.
Aucune preuve n'a changé d'arité. **11 signatures `analysis` perdues** (§5, toutes par une prémisse
que le suivi des tables de sauts a rendue fausse). Échantillon de 20 nouvelles signatures
(graine 2026) : **20/20** justes en arité et en retour, 2 types imprécis.

Suite de [99](99-signatures-5.md) (R23–R25), [90](90-signatures-4.md) (R15–R22),
[77](77-type-precision.md) (R6–R14), [72](72-signatures-3.md) (R1–R5).

## 1. Rejets mesurés au début du chantier

Code de HEAD, entrées du moment (`build/p23-us3/base`) : 3 139 fonctions sans signature.

| Rejet de `synth.py` | Fonctions |
|---|---:|
| retour indéterminé, aucun appelant direct | 599 + 135 |
| registre suivant « fixé à tous les sites » (r4 / r5 / r6 / r7) | 339 + 240 + 81 + 35 |
| souche sans appelant direct | 318 |
| registre vivant à un appel indirect | ≈ 500 |
| paramètre « opaque » | 171 |
| runtime, `FUN_`, `fschg`, pile atypique… | ≈ 450 |

Deux constats ont orienté le chantier.

- **Tables de sauts.** 458 fonctions contiennent un `switch` dense
  (`mova T,r0 ; mov.l @(r0,rI),r0 ; jmp @r0`, [45 P7.1](45-codegen-patterns.md)). `flow.py` le
  prenait pour un saut terminal indirect : les cas n'étaient pas lus. Effets : 230 rejets
  « registre vivant à un appel indirect » factices ; des appels et des sites d'appel invisibles
  dans les cas ; et un faux chemin de retour « r0 indéterminé » qui passait pour `void`.
- **Registre fixé à tous les sites.** Le registre est posé à chaque site, mais souvent pour un
  autre usage (temporaire, index). La dernière instruction qui le touche avant le `jsr` le dit.

## 2. Calibrage

Comme en [99](99-signatures-5.md) §2 : `synth.py` ignore les preuves ; chaque règle est mesurée
contre les prototypes `def` non triviaux de `symbols/proof-signatures.csv` (5 928 fonctions
prouvées au moment de la mesure). Seuil : 95 % sur l'arité et le retour.

Les preuves `tail6_*` / `tailk6_*` (`tests/mwshc/families_p12.cpp`, `families_p13b.cpp`) sont
écrites `extern "C" void f(void)` : un relais sans code ([45 P2.12](45-codegen-patterns.md)) y
donne les mêmes octets avec ou sans paramètres. Leur arité est une borne inférieure ; elles sont
comptées à part (déjà exclues de R18, [90](90-signatures-4.md) §3).

Outillage de travail (non versionné) : `build/p23-us3/` (`fixcal.py` : calibrage de R26 ;
`deadw.py` ; `diff.py`, `dis.py` : désaccords avec les preuves ; `sigdiff.py` ; `evalsig.sh` ;
`runfull.sh` ; `refs.py` : références des fonctions rejetées ; `headtools/` : outils de HEAD
pour la comparaison). Intermédiaires dans `build/p23-us3/full` via `SIG_BUILD`.

## 3. Suivi des tables de sauts (`flow.py`, S1)

`Analyzer._switch_cases` reconnaît un `mova` au plus 6 instructions avant le `jmp @rT`, sans
branchement entre eux. La table est lue à l'adresse du `mova` : mots qui sont des adresses de la
fonction (paires, dans son étendue), jusqu'au premier autre mot. Les cas deviennent les
successeurs du bloc. Le registre de saut est marqué déchet (`U`) : un cas qui rejoint la sortie
sans écrire r0 ne rend rien (r0 vaut l'adresse du cas). Note `docs/103 S1` sur les lignes des
fonctions concernées (`N table(s) de sauts suivie(s) par le flot`).

Ce n'est pas une règle calibrée : c'est une correction du flot. Ses effets sont mesurés comme
les règles (lignes nouvelles ou changées comparées aux preuves, §4).

- 458 fonctions à table ; 221 nouvelles signatures citent S1 ; 250 autres, sans règle de
  phase 23, viennent de **sites d'appel découverts** dans les cas de leurs appelants (retour
  « ignoré par N appelants », gardes d'arité).
- Les verdicts `void` des familles de slots `render` (531 implémentations) reposaient sur ce
  faux chemin : sans lui, 215 signatures étaient perdues. R27 et R30 les rétablissent par des
  verdicts réels.

## 4. Règles ajoutées (`tools/signatures/synth.py`)

| Règle | Calibrage sur les preuves | Nouvelles signatures qui la citent | Nouvelles lignes à preuve : forme égale |
|---|---:|---:|---:|
| R26 registre fixé mais jamais écrit pour l'appel → arité lue | **59/59** arités | 355 | 46/49 (2 `tail6`, 1 retour : règle de phase 7, §6) |
| R27 implémentation à chemins `void` → verdict de la famille | 64/67 retours et arités (3 `tail6`) | 33 | 64/67 |
| R28 r0 d'un appel déjà utilisé par la fonction = relu | **47/47** retours | 51 | 47/47 |
| R29 paramètre passé dans un autre registre d'argument | 6/6 arités | 13 | 6/6 |
| R30 corps vide `rts ; nop` dans la famille → slot `void` | **729/732** retours | 15 | 7/7 |

Sur les 335 lignes nouvelles ou changées qui ont une preuve : forme (arité et retour) égale
**305** ; 26 contre des preuves `tail6_*` (borne inférieure) ; 4 autres (§6). Hors `tail6` :
305/309 (98,7 %).

**R26 — registre fixé, jamais écrit pour l'appel** ([45 P2.33](45-codegen-patterns.md)).
`site_last_touch` remonte du délai du `jsr` (code linéaire ; un branchement conditionnel est
franchi par sa chute ; arrêt à un autre branchement, à un appel ou au début de la fonction). La
dernière instruction qui touche le registre est une écriture non relue (`dead`), une lecture
(`read`), ou rien dans le bloc (`edge`, `call`). Si **aucun** site n'a d'écriture morte, le
registre n'est pas un argument : l'arité lue dans l'appelée vaut (59/59 preuves). Pas pour une
implémentation de slot (arité de la famille, R15) ni pour un talon de 4 octets. L'écriture morte
à tous les sites ne tranche pas (10 paramètres réels pour 22 preuves plus courtes : souvent une
preuve isolée de l'appelée, `TObjRain::TObjRain(parent)` alors que `TObjRainCtrl.cpp` déclare
`(parent, long n)`) : non retenue.

**R27 — chemins `void` d'une implémentation** (verdict des familles). Une implémentation dont
chaque chemin relit r0 après sa dernière écriture, ou rend le r0 d'un appelé `void` (R1, R19), et
sans fr0 calculé, compte `void` dans la famille. Avant, ce verdict venait du faux saut terminal.

**R28 — r0 d'un appel déjà utilisé** ([45 P2.24](45-codegen-patterns.md), variante). Dans
`void_paths`, un chemin qui rend le r0 d'un appel que la fonction a elle-même utilisé (sujet du
`switch` hors bornes, `tst r0,r0 ; bt sortie`, rangement) compte comme relu. Forme typique :
`jsr get_state ; cmp/gt ; bt sortie` puis des cas `jsr se_play ; bra sortie`
(`TOMine_play_explosion_se`).

**R29 — passé dans un autre registre** ([45 P2.34](45-codegen-patterns.md)). Un paramètre
seulement relayé, mais vers un autre registre d'argument (`mov r4,r14 ; … ; mov r14,r5 ; jsr`),
est lu explicitement : paramètre, type `void *` non établi (`UNTYPED`, comme R24). La fusion
(`gen_types.py`) garde l'entier d'une preuve face à ce pointeur par défaut
(`quest_timer_window_set_time(int t)`).

**R30 — corps vide dans la famille** ([45 P2.35](45-codegen-patterns.md)). Quand aucune
implémentation ne décide du retour, un `rts ; nop` du slot (r0 et fr0 non écrits, aucun appel)
le rend `void`. Calibrage : 729 retours `void` prouvés contre 3 valeurs dans les familles qui ont
un tel corps (2 constructeurs placés dans un slot `render`, [90](90-signatures-4.md) §7, et
`TWindowPartInfoLine_update`) ; les 6 `f32` relèvent de R16 (talon `fldi0 fr0`). La règle ne
joue qu'à défaut d'autre verdict.

**Mesures d'appui** (sans règle) : `slot_family` est recalculée à chaque passe (son verdict
dépend maintenant des prototypes, R27) ; R26–R30 sont coupées dans la passe de référence
(`P23`), comme R23–R25, pour garder la priorité des en-têtes Katana.

## 5. Chiffres

| | Début | Fin |
|---|---:|---:|
| `signatures.csv` | 16 871 (84,3 %) | **17 821 (89,1 %)** |
| `analysis-signatures.csv` | 15 702 | 16 920 |
| nouvelles signatures (provenance `analysis` / `proof`) | — | 961 (956 / 5) |
| perdues | — | 11 |
| nouvelles dans le cœur (< 8C1F0000) / îlots SHC et SDK | — | 631 / 330 |
| fonctions encore sans signature | 3 139 | 2 189 |

Règles de phase 23 citées par les nouvelles signatures : R26 355, S1 221, R28 51, R27 33,
R30 15, R29 13 ; 280 sans règle de phase 23 (250 par des sites d'appel découverts dans les cas
des appelants, 30 par propagation). Le code de HEAD rejoué sur les entrées du moment donne
exactement 16 871 : toute la hausse vient de ce chantier.

**Convergence.** Tours de `infer_signatures` + `gen_types` jusqu'au point fixe : **2** (le
deuxième ne change rien). Dans `synth.main`, les 3 passes de propagation restent fixes (pas
d'allongement) ; la propagation n'y converge pas complètement, ni avant ni après ce chantier
(prototypes nouveaux ou changés par passe, sur 7 passes) :

| Passe | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---:|---:|---:|---:|---:|---:|---:|
| code de HEAD | 14 138 | 2 029 | 275 | 94 | 65 | 8 | 6 |
| phase 23 | 15 704 | 1 924 | 265 | 70 | 34 | 6 | 5 |

La troncature à 3 passes est déterministe : la sortie est un point fixe du tour externe. 7
passes donneraient 25 lignes de plus ; non retenu (coût, résidu de 5 à 6 changements par passe).

Rejets restants principaux : 349 + 113 retours indéterminés sans appelant direct, 360 « registre
fixé à tous les sites » (écriture morte à au moins un site), 257 souches, ≈ 220 registres vivants
à un appel indirect, 142 opaques, 115 runtime, 114 `FUN_`.

## 6. Lignes existantes touchées

- **11 signatures perdues**, toutes `analysis`. Leur prototype reposait sur la lecture
  tronquée d'un `switch` (le leur ou celui d'un appelant) :
  - registre suivant écrit pour l'appel à un site découvert dans un cas (R26 ne s'applique
    pas, arité incertaine) : `TLobby_create_lobby_players` 8C019D60 (r7 posé),
    `TBoss1Dragon_pick_sector_point` 8C067314 (r6, r7 = constantes), `TWindowPartShortcut_ctor`
    8C19E774 (r5 = paramètre+8), `player_can_use_photon_blast` 8C1EDEB4 (r5 étendu) ;
  - `player_palette_use_recovery_item` 8C028CCC : un appelant découvert lit r0, non défini sur
    un chemin ;
  - `TBinModel_mark_loaded` 8C03EED4 et `TBoss2DeRolLe_set_phase_and_send` 8C144B10 : un site
    découvert pose les registres vivants à l'appel indirect (R20 ne joue plus) ;
  - `TOMineTrap_spawn_explosion_particles` 8C0FEDAC, `quest_unequip_item` 8C164158 : le retour
    `void` venait du faux chemin ; les cas rendent le r0 d'appelés à valeur (`return g();`
    indécidable) ;
  - `TItemWpnPsychowand_on_draw_node` 8C17AD84 : les cas lisent plus de flottants que la
    famille du slot ;
  - `TWindowSubSymbolChat_create_new_parts_menu` 8C1D20B4 : un site découvert ; r4 relayé dans
    le même registre (dernier paramètre, opaque).
  Elles ne sont pas rétablies artificiellement.
- **Aucune arité de preuve changée.** 67 preuves `certain` changent de types seulement, surtout
  en mieux (classes des appelants découverts : `TWindowMainMenu *` des `TWindowSub*_ctor`,
  `TObjPlayer *` des `TTecCast*_ctor`, `TBoss1DragonColli *`, `f32 *` des `TTec*_create_cast`).
  Moins précis : `TTecSifta/Resta/Deband_ctor` `TObjPlayer *` → `TObject *` (un appelant
  découvert passe un autre objet), `text_label_draw*` `f32 *` → `void *`,
  `TTecRaFoie_create` `u32 *` → `void *`, `TWindowUserSort_ctor` `int v` → `void *` (les
  appelants passent une adresse).
- 1 preuve `decl` (`probable`) passe de `void` à une valeur : `TWindowEffectParty_create`.
- 2 724 lignes ne changent que de note : surtout des implémentations de slots dont la famille a
  maintenant un verdict `void` (R27 cité à la place de R1 ; le prototype ne change pas), et des
  nombres de sites d'appel (sites découverts dans les cas).
- 9 lignes `analysis` passent de `void` à une valeur (`vec3_set_length` → `f32`, comme sa
  preuve ; `option_window_create_checkbox`, `word_select_resolve_selection_*`…) : leur `void`
  venait du faux chemin.
- Désaccords avec les preuves hors `tail6` (4) : `vmu_begin_save_guild_card_file` 8C1813EC
  (`void` par la règle de phase 7 « r0 de travail ignoré par 2 appelants » ; preuve `int`,
  [45](45-codegen-patterns.md) §9) ; `TWindowSubComCard_create_message_window` 8C1D43F4 et
  8C1D4804 (preuves `void`, mais l'appelant découvert range r0 : la valeur est utilisée) ;
  `TItemWpnWindCane_trigger_effect` (preuve plus courte d'un slot, R15). La preuve l'emporte
  dans `signatures.csv`.

## 7. Auto-contrôle (20 nouvelles signatures, graine 2026)

Tirage parmi les 961 nouvelles lignes de `signatures.csv`, relues au désassemblage.

| # | Adresse | Signature | Règle | Verdict |
|---|---|---|---|---|
| 1 | 8C0685CC | `int pad_mask_if_window_locked(int, int, int)` | sites découverts | juste (r5 & masque & r6 rendu ; r4 non lu) |
| 2 | 8C10650C | `void TShopEquipmentSequence_update_state(this)` | S1 | juste (`switch (this->f24)`, slot `void`) |
| 3 | 8C1A6F80 | `void TShopGetItemWindow_update_state(this)` | S1, R15 | juste |
| 4 | 8C1ACC6C | `int action_palette_entry_is_usable(TObjPlayer *, u8, u8)` | S1 | juste (`extu.b` r5, r6 ; `mov #0/#1,r0`) |
| 5 | 8C2089EC | `void THunterGuildSeqOnline_Server_update_state(this)` | S1, R15 | juste |
| 6 | 8C3E5CD6 | `void _sync_receive__Fv(void)` | R26 | juste (`Fv` : aucun paramètre) |
| 7 | 8C061DCC | `void TObjEneBm5Wolf_state_idle(this, int)` | sites découverts | juste (`tst r5 ; cmp/eq #3..#5`) |
| 8 | 8C3EE13E | `int _MoveOutQ__10PacingOutQFv(PacingOutQ *)` | R26 | juste (membre sans paramètre ; rend une constante) |
| 9 | 8C0C2370 | `void TObjEneNanoDrago_capture_node_matrices(this)` | sites découverts | juste (4 appelants dans des cas) |
| 10 | 8C3F2E1C | `void _dp_analyzer(void)` | R26 | juste (aucun registre lu) |
| 11 | 8C1EDC54 | `void player_phase_photon_blast_update(TObjPlayer *)` | R2 | juste |
| 12 | 8C1F0BF8 | `void player_phase_warp_update(TObjPlayer *)` | S1 | juste |
| 13 | 8C1D7444 | `void TWindowHelpItem_refresh_resist_colors(this)` | R28 | juste (sortie sur `tst r0,r0` ; les autres chemins appellent 8C1E63FC) |
| 14 | 8C15838C | `void item_drop_system_init(void)` | R28 | juste en arité ; retour `void` probable (r0 rangé dans une globale puis `rts`) |
| 15 | 8C370862 | `void SFD_VbIn(void)` | R26 | juste (saut terminal vers un appelé `void`) |
| 16 | 8C1E278C | `void TWindowKeyBoardBase_load_input_options(this)` | R26, S1 | juste |
| 17 | 8C1D091C | `void TWindowCheckBox_set_selection(this, int)` | sites découverts | arité et retour justes ; r5 rangé par `mov.w` : 16 bits, typé `int` |
| 18 | 8C3E0EFE | `int atcom_cmd_tilde(void)` | R26 | arité et retour justes ; r0 = octet `extu.b` : `u8`, typé `int` |
| 19 | 8C24DFE0 | `void TPlayerBattleCtrl_state_result(this)` | S1 | juste |
| 20 | 8C36C3EC | `void sfadxt_DoPause(void *, int)` | R26 | juste (r4 objet, r5 drapeau `tst` relayé) |

**20/20** justes en arité et en retour ; **2 types imprécis** (n° 17, 18).

## 8. Impasses

- **Écriture morte à tous les sites** (registre posé pour l'appel, non lu par l'appelée) : réel
  paramètre inutilisé ou preuve isolée plus courte ; les preuves ne départagent pas (10 contre
  22). Une preuve dont l'appelant est aussi prouvé donne 12 contre 5, insuffisant. Non fait.
- **`return g();` vers un appelé à valeur, sans appelant direct** : indécidable (462 fonctions).
- **Souches sans appelant direct** (257) et **tables de pointeurs de fonctions** :
  `symbols/data-tables.csv` ne décrit que deux tables de fonctions (`item_object_create_funcs`,
  `weapon_create_funcs`, type `DataTableFn` sans prototype) et les `CreationEntry` (fabriques déjà
  signées par R18/R23). Les autres références sont des littéraux de code rangés dans des champs :
  l'appel indirect qui les consomme n'est pas relié à la table. Non fait.
- **Appels virtuels dont la cible est un slot connu** : `mov.l @(24,r4),r0 ; add #off ;
  mov.l @r0 ; jsr` donne le slot (receveur `this`), donc l'arité de la famille pour les
  registres vivants. Restent ≈ 220 rejets « vivant à un appel indirect » ; non fait (temps).
- **`flow.py` ne compte pas `add rM,rN`** comme usage : inchangé (types de R24/R29).
- **Propagation interne** : non convergée à 3 passes (§5), comme avant ; 7 passes ajouteraient
  25 lignes.

## 9. Points pour l'agent principal

- Fichiers modifiés : `tools/signatures/flow.py` (tables de sauts S1),
  `tools/signatures/synth.py` (R26–R30, `site_last_touch`, `impl_void_paths`, `P23`, `NPASS`,
  traces de passes), `tools/gen_types.py` (exception R29), `symbols/analysis-signatures.csv`,
  `symbols/signatures.csv`, `docs/45` (P2.33, P2.34, P2.35, variante de P2.24, note de P7.1,
  index), ce document. `symbols/types/commands.h` régénéré identique.
- À l'intégration : `infer_signatures.py` puis `gen_types.py`, deux fois (point fixe au
  deuxième tour). `infer_signatures` prend ≈ 210 s.
- `build/signatures/` non touché (intermédiaires dans `build/p23-us3/`). `coverage.py` non lancé.
- `check_proofs_symbols` : 0 contradiction.
- Les chiffres sont pris avec les preuves et unités du moment (US1/US2 en cours : 5 928
  fonctions prouvées). Une preuve nouvelle ne change que les lignes `proof` de la fusion.
