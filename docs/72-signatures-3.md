# 72 — Signatures, troisième passe (phase 16, US1)

_Rédigé le 2026-10-19. Tâche T002 de `specs/015-signatures-units-residue/tasks.md`._

**Point d'étape** : chantier terminé. `symbols/signatures.csv` passe de **9 538 à 14 012**
prototypes (47,6 % → **70,0 %** des 20 022 fonctions) : **+4 474** (objectif SC-001 : +1 500,
> 53 %). Échantillon de 20 nouvelles signatures (graine 2026) : **20/20**. `check_types` vert,
`gen_types --check` et `infer_signatures --check` identiques (point fixe à la deuxième passe).

Suite de [30](30-signatures.md) (méthode), [34](34-typed-pointers.md) et
[48](48-typed-pointers-2.md) (pointeurs), [43](43-proof-feedback.md) et
[69](69-proof-feedback-3.md) (preuves).

## 1. Pourquoi 10 500 fonctions nommées n'avaient pas de signature

Mesure faite sur `build/signatures/candidates.csv` au début de la phase (fonctions nommées, sans
aucune signature dans `signatures.csv`) :

| Rejet de `synth.py` | Fonctions |
|---|---:|
| retour indéterminé (r0 de travail, 0 ou 1 appelant direct) | 2 643 |
| registre suivant « fixé à tous les sites » (paramètre non lu possible) | 1 945 |
| nom non C (`r11.libninja.a._njReleaseTexture`, bibliothèques du SDK) | 1 434 |
| paramètre « opaque » (ni déréférencé ni calculé) | 1 409 |
| retour : valeur écrite, mais aucun appelant direct | 321 |
| registre vivant à un appel indirect | 677 |
| autres (souches, runtime, slots d'arités différentes, pile atypique…) | ≈ 870 |

Il n'y a pas de rejet « confiance » ni « conflit » massif : ce sont les gardes de la synthèse.

## 2. Méthode de calibrage

`synth.py` ignore les prototypes des preuves (`existing` exclut la provenance `proof`). Il
synthétise donc aussi les ~2 600 fonctions recompilées à l'octet, et chaque règle se mesure contre
leurs prototypes (arité entière et flottante, `void` ou non). Une règle n'est gardée que si elle
reste au-dessus de 95 % sur ce jeu. Les écarts restants sont surtout des **preuves imprécises**
et non des erreurs de l'analyse : enveloppes `tail6_*` / `player_phase_*` déclarées `(void)` qui
relaient r4 sans code (P2.12), familles `lineadd48_*` déclarées avec un seul paramètre.

| Jeu | Lignes comparées | Arité et `void` identiques |
|---|---:|---:|
| `analysis-signatures.csv` de la phase 15, contre les `def` de `proof-signatures.csv` | 965 | 97,7 % |
| idem, phase 16 | 1 946 | 96,2 % |
| tous les candidats retenus contre toutes les preuves (`void`/valeur seulement) | 2 599 | 99,3 % |

## 3. Règles ajoutées (`tools/signatures/synth.py`)

Chaque note de ligne cite sa règle (`docs/72 R2`, etc.) ou son indice.

**R1 — r0 relu à chaque retour → `void`** ([45 P2.5](45-codegen-patterns.md)). Si, sur chaque
chemin de retour, r0 a été relu depuis sa dernière écriture (`tst #k,r0`, `@(r0,Rn)`, résultat
d'appel testé), la fonction ne rend rien, quel que soit le nombre d'appelants. Preuves : 728
`void` sur 729. Garde : sans appelant direct, un chemin qui rend le r0 **d'un appel** (appel
terminal, ou r0 intact depuis le `jsr`) exige un appelé `void` connu (`DSP_CallRouteDel`
8C3D7380 rend sans doute le `int` d'`API_RouteDel` : rejetée). **2 703** nouvelles signatures.

**R2 — registre jamais écrit par les appelants** ([45 P2.9](45-codegen-patterns.md)). La garde
de [30](30-signatures.md) rejetait une fonction quand le registre suivant était défini à tous
les sites. Souvent, il contient seulement le paramètre de même rang **de l'appelant**, que
personne n'écrit. Si c'est le cas à tous les sites (ou si le registre y est détruit), l'arité lue
est retenue. Preuves : 223/229. Exclus : implémentations de slot de vtable (arité du slot) et
talons vides de 4 octets. **1 128** signatures en bénéficient.

**R3 — paramètre seulement relayé → `void *`**. Un paramètre lu seulement pour être passé, dans le
même registre, à un appelé sans prototype était « opaque ». Dans les preuves, c'est un pointeur
381 fois sur 390. Il prend `void *` (que `pointers.py` type ensuite par le graphe d'appels), mais
seulement s'il **n'est pas le dernier** paramètre entier : un relais ne prouve pas l'arité
([45 P2.12](45-codegen-patterns.md) ; `TQuadSprite*_ctor` 8C0405B0, preuve `(this, parent)`).
**137** signatures.

**R4 — valeur écrite sans appelant direct**. r0 écrit (constante, `this+k`) et non relu avant
`rts` est la valeur rendue, même pour une fonction atteinte par pointeur ou vtable. Preuves :
162/162. **346** signatures.

**R5 — nom C des fonctions de bibliothèque**. Les 1 434 fonctions nommées
`rNN.<lib>.a._<symbole>` étaient écartées (« nom non C »). Le prototype porte maintenant le
symbole sans son `_` initial, décoration C++ `__F…` retirée (`_dial_line_est_abort`). Le nom de
Ghidra ne change pas : `ApplyTypes.java` applique une ligne `analysis` avec
`FunctionRenameOption.NO_CHANGE` (vérifié : 0 renommage). Même règle dans `synth.c_name()` et
`gen_types.sdk_c_name()`. `katana_headers.py --refresh` reconnaît aussi ces noms :
`symbols/sdk-prototypes.csv` passe de 584 à **837** prototypes d'en-têtes (253 lignes ajoutées,
aucune modifiée). **953** signatures (dont 147 tirées des en-têtes Katana).

## 4. Corrections

- **Extension d'un octet d'un mot** ([45 P2.4](45-codegen-patterns.md)) : `Htonl` (8C1FC3EE)
  sortait `int Htonl(u8)` parce que `extu.b r4,r0` est la seule extension de r4. La règle exige
  désormais que l'extension soit le seul usage entier du registre (aucune des 944 extensions des
  preuves n'en a d'autre). Résultat : `int Htonl(int)`.
- **Paramètre non lu de l'appelé** : un paramètre que l'appelé ne lit pas est typé `int` par
  défaut (« non lu »). Ce type ne se propage plus aux appelants (`callee_param_type`) : il
  rendait `TWindowSubEquip_fill_slot_entries` `(int)` au lieu de `(TWindowMenuIconLine *)`.
- **Concordance vérifiée** (`emit.py`) : la note « arité et retour concordent avec la source
  recompilée » n'était qu'affirmée dès qu'une source `@addr` existait. Elle compare maintenant
  la forme (entiers, flottants, `void`) au prototype `def` de `proof-signatures.csv` : 651
  concordent, 55 lignes portent « diffère de la preuve (…) », les autres « source recompilée ».
- **Classe la plus dérivée** (`gen_types.py`, fusion des preuves) : quand la preuve et la
  signature existante ont chacune un pointeur de classe, la classe de la preuve l'emporte si
  elle **dérive** de l'autre. Sans cela, les nouvelles lignes `analysis` (`TObject *`, typé par
  le graphe d'appels) remplaçaient le type de la preuve : `TObjControl * ctrl` de 14
  constructeurs d'ennemis, `TItemWpnWindCane *` (8C076948). Les 24 `TObjControl * ctrl` de la
  phase 15 sont conservés.

## 5. Chiffres

| | Phase 15 | Phase 16 |
|---|---:|---:|
| `signatures.csv` | 9 538 (47,6 %) | **14 012 (70,0 %)** |
| dont `analysis` | 5 381 | 9 838 |
| `analysis-signatures.csv` | 6 839 | 12 426 |
| méthodes à `this` typé parmi les nouvelles | — | 1 349 |
| nouvelles dans le jeu / SDK et îlots | — | 2 886 / 1 591 |
| fonctions nommées encore sans signature | ≈ 9 300 | 4 824 |

Rejets restants principaux : 1 524 paramètres opaques (rangés en mémoire, ou dernier paramètre
relayé), 707 retours indéterminés (r0 frais sur un chemin, relu sur un autre ; ou r0 d'un appel
sans appelant direct), 666 « registre fixé à tous les sites » écrit par au moins un appelant,
783 registres vivants à un appel indirect.

**Lignes existantes touchées** : 2 signatures `analysis` perdues (`ua_get_header_value`
8C238422, `cmode_decode_time` 8C24397C : un appelé nouvellement typé `int` contredit un pointeur
chez leurs appelants) ; 140 `analysis` modifiées (types propagés) ; 2 preuves triviales
(« corps vide ou constant : arité non prouvée ») cèdent à l'analyse
(`tunnel_speed_profile_dtor`, `value_editor_base_dtor` : même forme, `arg1` au lieu de `this`).
Aucune preuve `certain` n'a changé d'arité ; leurs changements sont des pointeurs mieux typés
(`void *` → classe, 66) ou des classes plus dérivées.

## 6. Rendu Ghidra

Copie `build/ghidra-p16-1`, `ApplyTypes.java` sur le nouveau `signatures.csv` : **14 012
appliquées, 0 renommée, 958 noms conservés** (dont les noms `rNN.lib.a._x`), 0 illisible,
0 échec. Décompilation (`tools/ghidra/decomp.sh`) de `IP_IsBroadcast` 8C3D422E,
`gdFsWaitCompleteReq` 8C376D0C et `PP_direct_pk_send` 8C1FDF26 : paramètres et retours
attendus (`int r10_libtcp_a__IP_IsBroadcast(int arg1,s32 arg2)` ; `GdfsHandle *arg1` avec ses
champs `trnsed`, `err` ; `PP_ComWrite((int)(short)arg2,arg1)`).

## 7. Auto-contrôle (20 nouvelles signatures, graine 2026)

Relues au désassemblage (arité, flottants, retour, type de `this`).

| # | Adresse | Signature | Verdict |
|---|---|---|---|
| 1 | 8C0EA3B4 | `void ending_on_fade_done(void *)` | juste (`mov.w @(4,r4)`, dernier appel `void`) |
| 2 | 8C228F9C | `void TObjDFDemo1_draw(TObjDFDemo1 *)` | juste |
| 3 | 8C3D422E | `int IP_IsBroadcast(int, s32)` | juste (rend 0/1) |
| 4 | 8C3DF872 | `void _set_data_carrier_detect_option__FUc(u8)` | juste (décoration `FUc`) |
| 5 | 8C0CDB18 | `void strip_uv_count_in_tree(void *, void *, int)` | juste (récursive, r7 jamais posé) |
| 6 | 8C1B0C4C | `void TOBind_advance_anim_phase(TOBind *)` | juste |
| 7 | 8C36FCD4 | `void sfmpv_SetStartTtu(SfmpvfObj *)` | juste |
| 8 | 8C3C5D80 | `void kmRenderDirect(void)` | juste (r0 = base d'écriture) |
| 9 | 8C376D0C | `int gdFsWaitCompleteReq(GdfsHandle *)` | juste (rend −32, 0, −21…) |
| 10 | 8C1BDF0C | `void TWindowInputNumber_set_width_and_layout(TWindowInputNumber *, f32)` | juste (`fmov fr4,@r0`) |
| 11 | 8C014CA0 | `void light_cnk_multi_apply_direction(void)` | juste (appel terminal, fr4–fr6 posés) |
| 12 | 8C09F0E0 | `void floor_restart_sets(void)` | juste |
| 13 | 8C0DE700 | `void window_ctrl_start_chat_delay(void)` | juste |
| 14 | 8C1FDF26 | `int PP_direct_pk_send(char *, int)` | juste (le `short` est fait à l'appel suivant) |
| 15 | 8C0C5E9C | `void game_mode_demo_sync_release(void)` | juste |
| 16 | 8C37C474 | `s32 kdSetTransmitAgain(s32 device)` | juste (en-tête Katana, r4 relayé) |
| 17 | 8C020910 | `void TObjPlayer_init_position(TObjPlayer *, void *)` | juste (vecteur lu en +8) |
| 18 | 8C3C49E2 | `int kmiCopyFromFrameBuffer(void *, void *, int)` | juste (rend 1) |
| 19 | 8C223C6C | `void TItemTimerHPDrain_on_tick(TItemTimerHPDrain *)` | juste |
| 20 | 8C19CD6C | `void TShopKeepItemWindow_confirm_quantity(TShopKeepItemWindow *)` | juste |

**20/20.** Limite : les types `int`/`void *` restent des types de flux (un paramètre de pile est
toujours `int`, un `short` passé élargi reste `int`).

## 8. Impasses

- **Paramètres rangés en mémoire seulement** (`mov.l rN,@(d,Rm)`) : 52 pointeurs contre 29
  entiers dans les preuves. Indécidable sans le type du champ : rejet maintenu.
- **Dernier paramètre seulement relayé** : la preuve en déclare souvent moins (P2.12). Rejet
  maintenu.
- **Retour d'un appel sans appelant direct** (`return f();` ou `f();`) : indécidable par le flot ;
  rejet maintenu (≈ 400 fonctions, surtout des rappels et des slots).
- **Priorité des en-têtes Katana** : pour 390 fonctions du SDK, le flot l'emporte encore sur
  l'en-tête (ordre de [48](48-typed-pointers-2.md)). Le basculer changerait des lignes
  existantes ; non fait.
- **Signatures sur pointeurs de pile** : les paramètres de pile restent `int`.

## 9. Points pour l'agent principal

- `symbols/sdk-prototypes.csv` (+253 lignes) est régénéré par `katana_headers.py --refresh` :
  hors de la liste nominale du chantier, mais c'est l'entrée versionnée du pipeline des
  signatures (rien à refaire sans `../misc`).
- `tools/coverage.py` sans `--no-append` ajoute une ligne `snapshot` à
  `symbols/coverage-history.csv` **et réécrit le fichier en fins de ligne LF** (le dépôt est en
  CRLF). Les lignes ajoutées pendant ce chantier ont été retirées (fichier rétabli depuis HEAD).
- Pendant le chantier, `classes.h`, `vtables.csv`, `method-names.csv` changeaient (US4) : les
  chiffres ci-dessus dépendent de cet état. Relancer `infer_signatures.py`, puis `gen_types.py`,
  à l'intégration (deux passes suffisent).
- `build/signatures/this-only.csv` (méthodes `(this, ...)`) n'est pas régénéré ici : ApplyTypes
  en compte 540 sur l'état de la copie p16-1.
- Fichiers modifiés : `tools/signatures/{synth,pointers,emit,katana_headers}.py`,
  `tools/infer_signatures.py` (docstring), `tools/gen_types.py`,
  `symbols/{analysis-signatures,signatures,sdk-prototypes}.csv`, `docs/45` (P2.4, P2.5, P2.9,
  index), ce document.
