# 141 — Signatures, douzième passe (phase 40, US2)

_Rédigé le 2026-10-22. User story 2 de `specs/039-units-signatures-12/`._

**Point d'étape** : chantier arrêté avant l'objectif, réservoir épuisé pour les règles à 95 %.
**Objectif non atteint** : `symbols/signatures.csv` passe de **19 217 à 19 292** prototypes
(+75 nets : 77 nouveaux, 2 retirés ; seuil : 19 317 ; 96,4 % des 20 009 fonctions).
`symbols/analysis-signatures.csv` passe de 18 486 à 18 610 lignes. Les autres critères sont
tenus : règles calibrées (§2) ; `check_types` 0 erreur ; `gen_types --check` identique ;
`symbols/types/` inchangé ; point fixe au deuxième tour ; `check_proofs_symbols` : 0
contradiction ouverte, 0 exception périmée ; Ghidra (§6) ; échantillon (§7).

Suite de [137](137-signatures-11.md) (Z1–Z5). Code : `tools/signatures/synth.py` seul
(drapeau `P40`, ensemble `AA_HIT`).

## 1. Les trois signatures relevées par [138]

Elles étaient déjà dans `signatures.csv` au départ, par les preuves de la phase 39 :

- `entity_capture_node_matrices` 8C01D020 : `int (TObjMotion * e | void * obj | f32 frame | void * buf)`,
  preuve `decl` de `units/TObjPlayerEnding.cpp`. Conforme.
- `TObjDFEnding_draw_player` 8C21B064 : `void (u16 id | NjsMotion * motion | f32 frame | f32 alpha)`,
  preuve `def` de `units/TObjDFUsoTower.cpp`. Conforme.
- `player_class_weapon_reference` 8C1A7AB8 : reste `int *`. La preuve `def`
  (`units/player_8C1A7A98.cpp`) déclare `long *` et le code multiplie l'indice par 4
  (`shll2 r14`) : l'élément fait 4 octets. `short *` est la vue de l'appelant
  (`TObjPlayerEnding.cpp` lit `ref[0]`, `ref[1]`, une paire de `short` par entrée). Un
  `short *` contredirait la définition prouvée. Impasse : il faudrait un type
  `struct { short a, b; } *`, absent de `symbols/types/` (hors chantier).

## 2. Règles ajoutées

| Règle | Calibrage | Nouvelles |
|---|---:|---:|
| AA1 R2 et R15 pour un slot virtuel aussi appelé en direct | preuves 33/33 (entiers), 36/36 (flottants) | 19 |
| AA2 chemins de retour frais mêlés à des chemins relus : valeur | preuves 395/397, en-têtes 70/70 | 12 |
| AA3 structures de 12 octets par valeur (P2.13, P2.53) | preuves `decl` 2/2 | 9 |
| AA4 en-tête Katana malgré une sauvegarde de contexte (P2.55) | — (4 cas relus) | 4 |
| AA7 r0 lu par les appelants malgré des chemins sans valeur | en-têtes 6/6 | 8 |
| AA8 `this` au-delà de `sizeof` : r4 non typé par la classe | sans effet sur l'arité | 11 |
| AA9 `jsr @rN` sur un registre d'argument : arité bornée (P2.54) | `def` 24/24, `decl` 60/60, en-têtes 2/2 | 4 |
| AA10 Y1 pour les flottants (écriture morte de frN à chaque site) | preuves 2/2 | 4 |

Plus 4 signatures en cascade et 2 preuves `decl` désormais fusionnables.

**AA1.** Un slot virtuel appelé aussi en direct était exclu de R2 ([72]) et de R15 ([90]).
Il y entre quand l'arité de sa famille est celle qu'il lit et qu'aucun appelant direct n'écrit le
registre suivant pour l'appel (états `own`, `mixed`, `garbage`). Cas types : les destructeurs
(`TItem_dtor`, `TObjPlayer_dtor`, famille de 1 115 implémentations, `(this, s16 flags)`),
`TObjBase_reset`, `TTcpSocket_send`. Même garde pour les registres vivants à un appel indirect
(`TObjEnemy_restore_state`).

**AA2.** `callee_verdict` rendait « inconnu » dès qu'un chemin relit r0. Si au moins un chemin
laisse un r0 écrit par la fonction et non relu (constante, ou copie d'un résultat d'appel), sans
chemin de déchet, la fonction rend une valeur. Garde ajoutée après l'auto-contrôle : une valeur
fraîche qui est aussi relue sur un autre chemin ne compte pas (P8.90 :
`ask_dic_cache_init` hisse 0x40C dans r0 avant une boucle évitable). Cette garde a retiré 8
signatures du premier tour.

**AA3.** Chaque appelant direct réserve 12 ou 24 octets (`add #-k,r15`, une ou deux fois),
range chaque mot à `@(d,r15)` puis libère la zone après l'appel (délai d'un `bra` compris).
L'appelée lit sa pile entrante dans la zone. Type `NjsPoint3` (trois `f32`, la forme `Vec3f` des
preuves `TObjNpcTown.cpp`). Les structures sont insérées dans le texte du prototype après les
entiers ; elles restent hors des listes de registres vues par les autres règles. Ghidra les met
sur la pile (aucun registre de plus de 4 octets dans le modèle SH-4). Exemples :
`entity_try_set_destination(TObjEnemy *, NjsPoint3)`,
`entity_set_xz_velocity_toward(TObjEnemy *, NjsPoint3, NjsPoint3, f32)` (ordre des preuves).

**AA4.** `syFbrSwitchToFiber` saute dans la sauvegarde de contexte de Shinobi
(`stc.l Rn_BANK,@-r15`, 8C38631C). Le flot y voit r5..r7 et fr4..fr11 lus. Quand cette
sauvegarde est atteinte (appels et sauts directs, 6 niveaux), l'en-tête Katana fixe l'arité :
`mwExecIdleSvr`, `mwReturnToMain`, `syFbrSwitchToFiber`, `syFbrSwitchToFiber2`.

**AA7.** Un appelant utilise r0 ; des chemins n'écrivent rien (déchet), les autres sont définis :
valeur. Exemples : `cmode_make_obfuscation_key` (r14 rendu, non initialisé si la boucle ne
tourne pas), `ADXSTMF_CreateCvfs`, `UDP_Open`, `IP_Open`.

**AA8.** Le préfixe ou la vtable donnait une classe trop petite pour les accès
(`TWindowSubEquip` 0x38, accès jusqu'à +0x82 ; `TLobby` ; `TWindowSubItem`). r4 est typé comme
un paramètre ordinaire (souvent `void *`). Arité et retour inchangés par cette règle.

**AA9.** `jsr @r5` : r5 porte l'adresse de l'appelée, aucun argument n'y passe. Cas :
`TObjEneBeast_init_variant`, `TObjEneDimedian_init_variant`, `TObjEneShark_init_variant`,
`cmode_grave_position_set`. Elle corrige aussi des lignes d'analyse masquées par des preuves
(`TPvrWaveTexture_dtor`, `npc_setup_common`).

**AA10.** Comme Y1 ([129]) : frN écrit pour l'appel et relu par rien avant le `jsr`, à chaque
site, est un argument flottant non lu. Pas à travers un `fschg`.

## 3. Pistes essayées et rejetées

- **Y1 avec un seul site à écriture morte** (les autres relisent) : `def` 3/7. Rejeté.
- **Dernier registre seulement relayé, écrit mort à chaque site** (« opaque ») : `def` 331/382
  (87 %), même en exigeant que l'appelée lise le registre relayé (89/121). Les `def` qui omettent
  le paramètre compilent à l'identique. Rejeté.
- **Y1 en traversant les branchements conditionnels** : `def` 0/2. Rejeté.
- **Registre lu mais déchet à un site** : en-têtes 2/4. Rejeté.
- **Arité de famille appuyée sur un relais vers un paramètre typé** : aucune preuve dans ces
  familles. Non calibrable.
- **Flottants relayés tels quels vers une fonction `fschg`** (`_njCnkSimple*Env`, 10) : la lecture
  de l'appelant vient du modèle de l'appelée (circulaire). Non retenu.
- **Chemins frais fusionnés avec des chemins relus** (`fr = {True, False}`) : preuves 14 valeurs,
  19 void. Rejeté (artefacts de boucles).
- **Structures de 8 octets par valeur** (`Attack {long; float}` de `receive_attack`,
  `PlayerTag`, `ChatOptions`, ~15 fonctions) : aucun type de 8 octets adapté dans
  `symbols/types/`, hors chantier. Impasse.

## 4. Chiffres

| | Début | Fin |
|---|---:|---:|
| `signatures.csv` | 19 217 (96,0 %) | **19 292 (96,4 %)** |
| `analysis-signatures.csv` | 18 486 | 18 610 |
| nouvelles / retirées | — | 77 / 2 |

Rejets restants principaux : 116 retours indéterminés (SDK), 65 runtime, 60 « vivant » (SDK,
souvent des appels système BIOS `gdGdc*`, `syBtFl*`), 47 + 37 opaques, 45 `fschg`, 40 souches.

## 5. Lignes existantes touchées

- **Retirées** : `njCnkDirectModelCompileSize` 8C3CE396 et `njCnkDirectModelCompileLightSize`
  8C3CE3B6 (`void`). L'en-tête Katana les déclare `u32`. AA7 rend enfin une valeur pour leur
  appelée `__njCnkDirectModelCompileSize` ; leur `return g();` redevient indécidable. Les
  anciennes lignes étaient fausses.
- **Retour** : `snd_midi_load_banks` 8C0606DC `void` → `int` (preuve `decl`, l'appelant ignore r0 ;
  `bra … ; mov #0,r0` sur le chemin d'abandon, AA2).
- **Types** (22 lignes) : `this` nommé et typé pour 8 destructeurs prouvés en `decl`
  (`void *` → classe), `this` au lieu de `e`/`w` pour 5 méthodes ; `f32 *` au lieu de `void *`
  pour `window_parts_render`/`_update`, deux `hit_target` ; `TWindowSubEquip_refresh_slot_list`
  `TWindowMenuIconLine *` → `void *` (conflit entre appelant et appelées) ;
  `TWindowSubEquip_fill_slot_entries` `TWindowMenuIconLine *` → `TWindowSubEquip *` (appelant) ;
  `player_class_category` rend `u8` ; deux `u16` au lieu d'`int`.

## 6. Ghidra

Copie `build/ghidra-p40-2` : `ApplyTypes` (types, `signatures.csv`, `this-only.csv` de la sortie
finale), `ApplyFpscrConvention`, `ApplyIndirectFpscr`, puis `ExportDecomp` vers
`build/p40-us2/g2/decomp` (hors `build/decomp`). Résultat : `ApplyTypes` 19 292 signatures
appliquées (19 365 avec les `this`), 0 illisible, 0 échec ; **`ExportDecomp` : 20 009
décompilées, 0 échec**. Les structures par valeur sont bien placées : les appels se lisent
`entity_try_set_destination((TObjEnemy *)this, *(NjsPoint3 *)((int)this->target + 0x324))`
(8C03xxxx.c), `entity_set_xz_velocity_toward(this, vec1, vec2, speed)`.

Outillage de travail (non versionné) : `build/p40-us2/` (`final.sh`, `fast.sh`, `ghidra.sh`,
`sigdiff.py`, `reasons2.py`, `rejlist.py`, calibrages `slotcal*.py`, `mixcal*.py`, `udef.py`,
`aa9cal.py`, `fy1.py`, `opqcal.py`, `anydead.py`, `y1ns.py`, `garbcal.py`).

## 7. Auto-contrôle (20 nouvelles signatures, graine 2026)

| # | Adresse | Signature | Règle | Verdict |
|---|---|---|---|---|
| 1 | 8C0451F0 | `f32 entity_start_move_to(TObjGrass *, NjsPoint3, f32)` | AA3 | juste en arité ; r4 `TObjGrass *` douteux (pointers.py) |
| 2 | 8C13F490 | `void photon_obj_move_toward_targets(TPhotonBlastBase *, f32)` | AA10 | juste |
| 3 | 8C371934 | `int SFD_Seek(void *, int)` | AA2 | juste (`mov r4,r0` ; queue `SFLIB_SetErr` à valeur) |
| 4 | 8C372324 | `void sftim_Tc2TimeN(int, void *, void *, void *)` | AA1 | juste |
| 5 | 8C044CC0 | `f32 entity_flee_from_point(TObjEnemy *, NjsPoint3, f32)` | AA3 | juste (zone de 12 octets) |
| 6 | 8C088C44 | `TObjMapWarp * TObjMapWarp_dtor(TObjMapWarp *, s16)` | AA1 | juste |
| 7 | 8C2437D4 | `int cmode_make_obfuscation_key(void)` | AA7 | juste (`mov r14,r0` avant `rts`) |
| 8 | 8C36D07C | `int SFBUF_AringAddRead(void *, int, int)` | AA2 | juste |
| 9 | 8C356558 | `void * ADXSTMF_CreateCvfsRt(int ×4)` | AA7 | juste au sens des règles |
| 10 | 8C09C8D0 | `void TCMCharacter_release_textures(TDisplayTest *)` | AA8 | arité juste ; type de r4 à relire |
| 11 | 8C010BCC | `s16 TTcpSocket_send(TTcpSocket *, void *, int)` | AA1 | juste |
| 12 | 8C044534 | `int entity_try_set_destination(TObjEnemy *, NjsPoint3)` | AA3 | juste (preuve `decl`) |
| 13 | 8C044F30 | `f32 entity_steer_toward_point(TObjEnemy *, s32, NjsPoint3, f32, f32)` | AA3 | juste au sens des règles |
| 14 | 8C0D78F4 | `void TObjEneMe3Shinowa_render(TObjEneMe3Shinowa *)` | AA1 | juste |
| 15 | 8C209E10 | `TItemEquipBase * TItemEquipBase_dtor(TItemEquipBase *, s16)` | AA1 | juste |
| 16 | 8C01D32C | `void TObjBase_reset(TObjBase *)` | AA1 | juste |
| 17 | 8C3AF694 | `int njCnkSimplePolygonEnvDbClip(void *, int, int, void *, f32)` | AA2 | juste au sens des règles |
| 18 | 8C38628C | `void syFbrSwitchToFiber(SysFbrInfo *)` | AA4 | juste (en-tête) |
| 19 | 8C3A24E8 | `int njCnkSimpleTextureEnvDbClip(void *, int, int, void *, f32)` | AA2 | juste au sens des règles |
| 20 | 8C3565B2 | `void * ADXSTMF_CreateCvfs(int ×4)` | AA7 | juste au sens des règles |

**20/20** en arité et en retour au sens des règles. Un premier tirage avait trouvé une erreur
(`ask_dic_cache_init` rendu `int` par AA2) : la garde de P8.90 l'a corrigée et a retiré 7 autres
signatures du même genre. Types à relire : n° 1 et 10.

## 8. Impasses et points ouverts

- **Objectif** : il manque 25 signatures. Le réservoir restant est indécidable avec les sources
  actuelles (§3), sauf les structures de 8 octets par valeur, qui demandent un type nouveau
  dans `symbols/types/` (par exemple `Attack { s32 type; f32 power; }` des preuves
  `TItemEffHeaven.cpp`, `TTec*.cpp`) : ~15 fonctions (`receive_attack` de 7 classes,
  `player_add_status_effect`, `TProtocol_send_chat`, `TProtocol_send_find_user`…).
- `player_class_weapon_reference` : `short *` impossible sans type de paire (§1).
- `TWindowSubEquip` : `sizeof` 0x38 trop petit pour les accès (+0x82) de ses méthodes ;
  P4.29 à trancher (classe incomplète ou autre objet, `TWindowMenuIconLine`).
- 5 signatures `void` d'analysis (bibliothèques) ont un chemin frais et un chemin de déchet ;
  les en-têtes donnent « valeur » 20/20 pour cette forme. À revoir.
- `entity_start_move_to` : r4 typé `TObjGrass *` par pointers.py, les autres `entity_*`
  `TObjEnemy *`.
