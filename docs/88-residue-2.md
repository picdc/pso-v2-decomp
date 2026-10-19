# 88 — Reliquats, 2 : charge utile MAINANA, `__sinit`, derniers `FUN_` (phase 19, US4)

_2026-10-19. Suite de [74](74-game-residue.md), [79](79-enemy-states.md) et [81](81-sdk-residue-2.md)._

## Résultat

| Mesure | Valeur |
|---|---|
| `FUN_` au départ (fin de phase 18) | 385 sur 20 031 fonctions (98,1 %) |
| Faux débuts de la charge utile retirés (bloc de données) | **20** (+ `FUN_8c001008`, 1 octet, atteint seulement par la charge utile) |
| Noms produits (`build/p19-us4/names.csv`) | **63** (59 `probable`, 4 `certain`) |
| — dont noms sur des `FUN_` | 54 |
| — dont noms de propagation `X_update_8C…` remplacés (sans effet sur `named_pct`) | 8 |
| — dont correction d'un nom existant (`abort_wrap` → `dthandler__Fv`) | 1 (voir Points) |
| Noms de la zone SDK / îlots (`build/p19-us4/sdk-names.csv`) | 1 |
| `named_pct` attendu après fusion | 98,1 % → **98,46 %** (309 `FUN_` sur 20 010) |
| Reliquat classé | 309 (166 du jeu, 142 du SDK, 1 système) |

Objectif SC-004 (charge utile traitée ; `named_pct` ≥ 98,3 %) : **atteint**, sous réserve de la
fusion et d'une reconstruction. `memory_map.py --check` et `function_bounds.py --check` : verts.

## 1. La charge utile recopiée en 8CE08300

### Ce que c'est

- **Qui** : `mainana_launch` (8C3FFF4E, zone SDK après `syDdsSetAppTno`). Son seul appelant est
  `dp_program_launch` (8C17BCC8).
- **Quand** : à la sortie du jeu. `game_system_shutdown` (8C01C054) libère tout puis appelle
  `dp_program_launch`. Si `dp_program_locate` a trouvé un programme Dream Passport (`2_dp.BIN`
  ou `fm_utl.BIN` dans `NarowBand` / `BroadBand`), il lit `maigo.bin` en 8C008300, appelle
  `system_shutdown`, `syDdsSetAppDir`, puis `mainana_launch(FAD, taille, 0)`.
- **Où** : `memcpy(8CE08300, 8C407A58, 0x3AA4)`, puis « YAMA » et les trois paramètres en
  8CE00000..0C, `PT_ALPHA_REF = 0xFF`, et `jmp @8CE08300`.
- **Quoi** : un chargeur autonome. Chaînes « MAINANA Ver.1.00 Copyright(c) SEGA ENTERPRISES,
  LTD., 1999 » (8C407C18) et « syCbl Ver 1.10 Build:Apr 27 1999 » (8C40B4D1, fin du bloc). Son
  pool cite les vecteurs système 8C0000BC (GD-ROM) et 8C0000E0, la pile 8C00F400 et
  **8C010000** : il lit le programme par les appels système du GD-ROM et saute à son entrée.
- **Pourquoi des faux débuts** : le bloc est lié à 8CE08300. Il contient 58 mots absolus
  8CE0xxxx et aucun mot vers son adresse de chargement. Ghidra y avait trouvé 20 débuts
  (8C407AF6..8C409AEC) par des `bsr` relatifs et 4 lignes `prologue` de `function-bounds.csv`.

### Traitement retenu : un bloc de données

- `tools/memory_map.py` : constante `PAYLOAD_MAINANA = (8C407A58, 8C40B4FC, 8CE08300)` ;
  `sdk_text` est coupé en deux autour d'un bloc `payload_mainana`, `r--` (lisible, non
  exécutable). Les îlots variables sont numérotés par nom de bloc (`sdk_text_var*` reste unique).
  `symbols/memory-map.csv` régénéré : une ligne de plus, 0 mot variable dans les blocs en lecture
  seule.
- `tools/function_bounds.py` :
  - `PAYLOADS` lit les blocs `payload_*` de `memory-map.csv` ; aucune règle n'ajoute de ligne
    dedans ; les lignes existantes y sont retirées (exception à la règle « sticky ») ; `--check`
    les refuse. Les 4 lignes `prologue` 8C408054, 8C408AF4, 8C408E60, 8C409AEC sont retirées.
  - nouvelle règle **`entry`** : 8C010000 (`program_entry_start`), toujours. L'essai a montré que
    l'analyse ne l'atteignait **que par la charge utile** (pools 8C407E74 et 8C408F10) ; le mot
    8C008474 de IP.BIN est dans un bloc non analysé.

### Essais sur `build/ghidra-p19-4`

Import complet (pré-scripts de `rebuild.sh`), puis `ApplyBounds post` et `ExportFunctions` :

| Essai | Fonctions | Dans la charge utile | Hors charge utile |
|---|---:|---:|---|
| base (cartes de phase 18) | 14 628 | 20 | — |
| bloc `r--` sans règle `entry` | 14 606 | 0 | perd 8C010000 et 8C001008 |
| bloc `r--` avec règle `entry` | 14 607 | **0** | perd seulement **8C001008** |

`FUN_8c001008` (1 octet) n'était atteinte que par la charge utile (appel par le vecteur
8C0000E0) : code du système, pas du jeu. Sa disparition est voulue. Une seule taille diffère
(8C3C80A0, 1 152 / 1 168 octets) entre deux essais dont l'entrée ne diffère que par la ligne
8C010000 : c'est l'ordre d'analyse, pas la charge utile.

### Proposition : un recouvrement (non retenu pour l'instant)

Essai (`TrialOverlay.java`, scratchpad, projet en `-readOnly`) : un bloc *overlay* `MAINANA`
initialisé avec les 0x3AA4 octets, base 8CE08300, exécutable, puis `analyzeChanges`.
Résultat : **43 fonctions** cohérentes (8CE08300 = entrée, 1 641 instructions) ; appels sortants :
8C010000 et 8C001008 seulement. Mais `ExportFunctions` écrit alors `MAINANA::8CE08300` : toutes
les lectures `int(adresse, 16)` des outils casseraient. Pour l'adopter il faudrait :

1. une ligne de `memory-map.csv` d'un nouveau type (p. ex. `perms` `r-x` et une colonne
   `overlay_of`), créée par `SetupMemory.java` après le découpage ;
2. un filtre des espaces *overlay* dans `ExportFunctions.java` / `ExportDecomp.java` (ou un export
   séparé), et dans `coverage.py`.

Gain : nommer un chargeur SEGA de 1999 qui n'appartient pas à PSO. Je propose de garder le bloc
de données ; le recouvrement reste possible plus tard sans toucher aux noms du jeu.

## 2. Les trois `__sinit` du jeu

Méthode nouvelle (P4.18 complété) : le code de `sinit_text` suit l'ordre des unités dans le texte,
et leurs objets suivent le même ordre dans `.bss` / `.data`. Un `__sinit` sans nom est encadré deux
fois : par ses voisins de `sinit_text` et par les voisins de ses objets.

| Adresse | Nom | Indices concordants |
|---|---|---|
| 8C28D6FC | `sinit_offline_char_inventory` | même gabarit que `TPlyInventory_init30` et `char_file_init_inventory_block` ; entre `sinit_area_dispatch` (unité `areas`) et `sinit_TAdDialing_global_object` ; objet 8C4809E0 entre 8C4809C0 (`areas`) et 8C480E00 (`TItemProShield`) → unité `str_TFileLoading` (`game_mode_offline_*`). Objet jamais relu par un littéral |
| 8C28DACC | `sinit_snd_adxt_globals` | 8C4E5CD0 = *8C3168A0 (−50) ; `.bss` entre 8C4E5CC4 et `bgm_adxt_handles` ; `.data` juste avant les constantes de `snd_play_bgm` ; `sinit_text` entre `TObjEneSlimeOne` et `rel_holder` → unité du son ADX (8C10052C) |
| 8C28E270 | `sinit_boss2_debris_constants` | 8C291C38 = *8C2917A8 (−10,0), même forme que `sinit_TObjBoss2CeilJunk_constants` ; 8C2917A8 lu par `boss2_debris_step_fall` ; `.data` entre `TItemWpnSpreadNeedle` et `volopt_cage_shot_hit_players` → unité `TBoss2DeRolLe_8C1761C0` (débris) |

## 3. Noms par catégorie

| Catégorie | Nombre | Exemples |
|---|---:|---|
| runtime MSL (`nmwexception.o`), **certain** | 4 | `unexpected__Fv`, `terminate__Fv`, `duhandler__Fv`, `dthandler__Fv` |
| statiques de la libc Hitachi (`_fmtin`, `_fmtout`, `_xtostr`) | 9 | `fmtin_scan_int`, `fmtin_getc`, `fmtout_write`, `xtostr_round_digits` |
| `__sinit` | 3 | voir §2 |
| talons des écrans frontaux | 3 | `flash_reg_clear_memory_check_release_stub`, `password_entry_load_stub` |
| lecture nouvelle | 8 | `dressing_room_pay_fee`, `start_menu_dressing_room_available`, `photon_blast_set_target_count`, `medical_center_mes_flag_init` |
| promotions de noms `speculative` (indices relus) | 26 | `TBoss2LaserLight_turn_on`, `ime_segment_insert`, `lock_on_set_queued_action`, `TDuelEffectString_draw_twice` |
| destructeurs de classes anonymes (structurels) | 2 | `vt8C271578_dtor`, `vt8C27156C_dtor` |
| noms de propagation remplacés ([79] point 4) | 8 | `TQuestVmDownLoadServer_wait_save_done`, `TOHealGeneral_heal_in_range_and_send`, `TStaffRoll_draw_quad2` |
| îlot ASK (fichier SDK) | 1 | `ask_kana_has_small_form` |

Quelques lectures :

- **Runtime MSL** : les quatre fonctions de 24 octets qui suivent `__register_global_object` sont,
  à l'octet près, les membres de `nmwexception.o` (`MSLRuntimeDC.LIB`). Relocations : `_uhandler`
  = 8C325B24 (valeur initiale 8C18E8CC, `duhandler`), `_thandler` = 8C325B20 (valeur initiale
  8C18E8E4, `dthandler`), `_abort` = 8C18ECB8. `mw_compare.py` sur une copie de
  `tests/mwshc/runtime_lib.c` avec quatre `@addr` de plus : **MATCH** pour les quatre.
  Contrairement aux bibliothèques SHC, l'objet ELF garde les symboles locaux (`l F _dthandler__Fv`).
- **Dressing room** : `start_menu_handle_selection` n'ajoute « DRESSING ROOM » que si 8C1CB0A0
  rend vrai (méséta > 99 999) ; `start_menu_dressing_room_confirm` annonce « %d Meseta » avec
  100 000 ; `chara_making_confirm_name` appelle 8C0988E0 seulement pour un personnage qui a déjà
  une section ID, et 8C0988E0 retire 100 000. La méséta est le mot +0x20 du bloc de stats
  (`char_file_part1` +0x34C), comme `player_add_meseta` (+0x20 des stats).
- **Photon blast** : 8C185888 / 8C1858C8 bornent un compteur à 0..10 ; `sub6x49_handler` y range
  `target_count` (structure 6x49 de newserv) puis recopie autant d'entrées de 4 octets ;
  l'émetteur l'utilise comme nombre de cibles. Le nom spéculatif `chain_level` est remplacé.
- **ASK** : 8C1F3A0C n'a aucune référence. Le bit 0x2000 de la table 8C294CF2 est posé
  exactement sur ア イ ウ エ オ ツ ヤ ユ ヨ ワ : les kana qui ont une petite forme.

## 4. Talons 8C26AE94, 8C26B7DC, 8C26B7E0

La table des modes frontaux 8C334B84 est faite de paires {chargement, libération}. Indices 54/55 :
`check_low_memory_clear_8C26AE6C` / 8C26AE94, juste avant `TAdFlashRegClear_ctor` ; indices 56/57 :
8C26B7DC / 8C26B7E0, juste avant `TAdPasswordEntry_ctor` (classes nommées en [82]). Même règle que
les dix `*_memory_check_release_stub` existants.

## 5. Reliquat classé (309)

| Raison | Nombre | Détail |
|---|---:|---|
| zone SDK, déjà classée en [81] | 142 | modem 90 ; Kamui récent 10 ; `fballoc`/`texsubs` 8 ; `njsprite` 4 ; `kmtex` 4 ; conflits et fragments ([81] §« Restent ») |
| états d'ennemis et de boss : phase sûre, sens non | 35 | Bm3Fly 3, Bm5Wolf 3, Canadin 3, Shinowa 3, De Rol Le 6, Vol Opt 4, Df2Bringer 3, Sorcerer 2… |
| rôle partiel : nom spéculatif gardé | 113 | sauvegardes du fichier personnage (3), photon blast (4), mode défi (6), caméra (4), IME (3), joueur (6)… |
| talons vides sans colonne ni place miroir | 13 | sondes `csn*` (4), `debug_draw_*_stub` (3), talons d'édition (2), 8C011EEC, 8C051DEC / 8C051DF0, 8C07B5B4 |
| statiques libc sans rôle établi | 3 | 8C12E376 (test du bit 0x40 du flux de `_fmtout`), 8C12F09A / 8C12F218 (calcul en double de `_log10`) |
| indices insuffisants | 1 | 8C1A42B8 (octet +5 de l'ItemData du mag ; sens du champ inconnu) |
| nom `probable` bloqué | 1 | 8C010768 `TSocket_get_read_ptr` ([74] point 2, toujours vrai) |
| système | 1 | 8C008300 : tampon de `maigo.bin` (et zone d'amorce IP.BIN), pas une fonction |

## Impasses

- **Sens des 35 états** : la méthode de [79] (transitions, motions, sons) n'a pas été rejouée ;
  aucune table de noms (P4.23) pour ces classes.
- **Sauvegardes du fichier personnage** (8C17EC58, 8C181708, 8C182D74) : trois copies du même
  protocole VMU ; ce qui les distingue (réponse de somme de contrôle, fichier système, bataille)
  n'est pas sûr.
- **`proximity_fade_*`** (8C1F1A00, 8C1F1A50, 8C1F1A5C) : sous-objet à `+0x35C` / `+0x124` construit
  près de `TMaterialFadeAlphaSaved_ctor`. Ce sont peut-être des méthodes de `TMaterialFade*`
  (US2) ; pas nommé ici.
- **8C4E65C0** (`rel_holders_init` spéculatif) : écrit, jamais relu par un littéral.
- **`rader_map_set_draw_scale`** : 8C316A58 est un **plancher** de profondeur dans
  `rader_map_draw_cnk_model`, pas une échelle ; le nom spéculatif est faux mais je n'en ai pas de
  meilleur sûr.
- Aucun fait de ce document ne vient des dumps ([84]).

## Points pour l'agent principal

1. **Fusion** : `build/p19-us4/names.csv` → `symbols/analysis-names.csv` (63 lignes, par
   adresse ; 46 remplacent une ligne `speculative` existante) ; `build/p19-us4/sdk-names.csv`
   → `symbols/sdk-analysis-names.csv` (1 ligne). 0 collision de nom, 0 adresse dans
   `method-names.csv`, notes sans virgule.
2. **`dthandler__Fv`** (8C18E8E4) : `name_functions.py` ne remplace pas `abort_wrap` (enveloppe
   `certain` d'une cible `USER_DEFINED`). Pour les quatre fonctions MSL, le mieux est d'ajouter à
   `tests/mwshc/runtime_lib.c` (essai fait, MATCH) :
   `// @addr 8C18E89C _unexpected__Fv`, `// @addr 8C18E8B4 _terminate__Fv`,
   `// @addr 8C18E8CC _duhandler__Fv`, `// @addr 8C18E8E4 _dthandler__Fv` ; et éventuellement
   les globales `_thandler` 8C325B20 / `_uhandler` 8C325B24 dans `globals.csv`.
3. **Charge utile** : `tools/memory_map.py`, `symbols/memory-map.csv`, `tools/function_bounds.py`,
   `symbols/function-bounds.csv` modifiés (−4 lignes, +1 ligne `entry`). Attendu à la
   reconstruction : −20 fonctions dans 8C407A58..8C40B4FC et −1 (`FUN_8c001008`).
4. **8C010768** reste bloqué par `TSocket_packet_cursor` (`speculative`) de `method-names.csv`.
5. `translation-units.csv` : les trois `gap_8C28…` de `__sinit` peuvent prendre les unités du §2.

## Autocontrôle

Graine 2026, 20 lignes tirées de `names.csv` + `sdk-names.csv`, relues contre le corps, les
appelants et les tables : 8C10B258, 8C12E30E, 8C12E366, 8C186154, 8C18E8E4, 8C1A08B4, 8C1C1704,
8C1C4540, 8C1E2138, 8C1E2284, 8C1E2334, 8C1ED404, 8C1EFAD8, 8C226964, 8C23FC86, 8C255ACC, 8C25A124,
8C261B58, 8C28D6FC, 8C28DACC. Résultat : **20/20**. 8C18E8E4 vérifié par `mw_compare.py` (MATCH) ;
8C1E2284 relu en entier (insertion en tête, décalage de longueur + 3, place libre −) ; 8C28D6FC :
aucun littéral de 8C4809E0..8C480DE8 hors du `__sinit`.

Patterns versés dans [45](45-codegen-patterns.md) : **P1.16** (traitement et essais),
**P1.18** (runtime MSL : statiques nommées dans l'objet ELF), **P4.18** (placement d'un `__sinit`
sans nom par le double ordre texte / données).
