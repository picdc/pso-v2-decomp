# 133 — Reliquats, 3 : les 121 derniers `FUN_` et les vtables sans nom (phase 36, US2)

_2026-10-22. Suite de [88](88-residue-2.md), [81](81-sdk-residue-2.md) et [74](74-game-residue.md).
Travail sur l'export versionné (`build/decomp`), le désassemblage et `symbols/` ; aucune copie
Ghidra._

## Résultat

| Mesure | Valeur |
|---|---|
| `FUN_` au départ (fin de phase 35) | 121 |
| Noms produits (`symbols/analysis-names.csv`, provenance `analysis`, tous `probable`) | **91** |
| — lignes `speculative` existantes relues et promues (dont 17 renommées) | 54 |
| — lignes nouvelles (zone SDK) | 37 |
| `FUN_` attendus après reconstruction | **30** (9 du jeu, 21 du SDK) |
| Vtables nommées (`symbols/analysis-classes.csv`) | **1** (`8C2823C4` → `TWindowPartIconRow`) |
| Noms structurels attendus | 43 → 39 (les 4 `vt8C2823C4_*` prennent le nom de classe) |
| `check_proofs_symbols.py -v` | 0 contradiction |
| Simulation `name_functions.py --out` (scratchpad) | 91/91 lignes appliquées, aucune ignorée |

SC-002 : **atteint pour les `FUN_`** (91 ≥ 80) et pour l'échantillon (20/20). **Non atteint pour
les vtables** (1 sur 3 visées) : les indices manquent (§4).

Je n'ai régénéré ni `function-names.csv` ni `functions.csv` : la reconstruction les appliquera.

## 1. Méthode

- Les 121 adresses viennent de `awk -F, '$3 ~ /^FUN_/' symbols/functions.csv`.
- 59 avaient déjà une ligne `speculative` (jamais appliquée). Chacune est relue : corps, appelants,
  classe de `this`. Le nom est gardé, corrigé ou laissé `speculative`.
- Les 62 autres sont dans la zone SDK (58) ou des statiques déjà classées en [88] (4). Méthodes :
  relocations des bibliothèques SDK (R10.1 GNU `libsg_sd.a`, Mwerks `sofdec.elf.lib`), ordre des
  modules, aiguillage de l'appelant (attributs `NJD_SPRITE_*`, formats de texture Kamui), lecture.
- `Classe_methode` seulement si l'appelant passe `this` de la classe ou d'une fille (P4.29).
  `8C218544` reçoit `&this->part_count` (sous-objet) : il prend un nom sans classe.

## 2. Promotions et corrections du jeu (54)

Les notes des lignes donnent les indices. Corrections notables :

| Adresse | Ancien nom spéculatif | Nom retenu | Raison |
|---|---|---|---|
| 8C21E7BC | `photon_chain_icon_for_blast` | `condition_type_to_icon_glyph` | appelants `TWindowLockOn_refresh_enemy_glyphs` (4 conditions de l'entité +0x2C0, pas 0xC → `status_icon_set_glyph`) et la création de `TWindowCondition` |
| 8C068078 | `boss1_crater_hit_height` | `boss1_crater_attack_power` | lit le flottant +4 de `TBoss1Dragon_models[0]`, rempli par `battle_param_get_movement_data` ; le résultat entre dans les paramètres de `attack_probe_hit_targets` |
| 8C02C728 | `player_battle_spawn_marker_effect` | `player_battle_spawn_winner_effect` | place 0 dans `battle_rankings` et `battle_win_pfx_ready` |
| 8C25009C | `battle_get_pending_result` | `battle_win_pfx_ready` | rend `battle_win_pfx_enabled` si un classement existe |
| 8C011E98 | `csn_debug_begin_query_stub` | `csn_debug_under_query_begin_stub` | la « constante propre à chaque requête » de l'ancienne note est fausse : r4 n'est pas écrit (désassemblage 8C011290) |
| 8C0A126C | `TCameraModePlayer_check_recenter` | `TCameraModePlayer_check_occlusion` | `csnVector` de l'œil vers un point devant la cible ; range le point d'impact |
| 8C1761C0 | `boss2_debris_step_fall` | `boss2_break_parts_step_fall` | appelants `TBoss2JointBreakParts` / `TBoss2DeRolLeBreakParts` (classes nommées depuis) |
| 8C0C57E0/E4/E8 | `debug_draw_circle/box/sphere_stub` | `debug_draw_radius_stub` / `_oriented_box_stub` / `_marker_stub` | noms tirés des seuls arguments ; la forme dessinée est inconnue |
| 8C1E3BA0 / 8C1E3CD8 | `TWindowKeyBoardBase_key_*` | `keyboard_key_convert` / `keyboard_key_kana_toggle` | entrées d'une table de touches : la classe exacte de `this` n'est pas prouvée |
| 8C218544 | `TWindowUserSort_set_lines` | `user_sort_window_fill_lines` | sous-objet (P4.29) |
| 8C1698E8 | `TPlyItem_set_field_20` | `item_list_set_item` | `TItemList+0x20` (`item`) |
| 8C216260 | `TWindowDD_WS_Word_set_depth` | `TWindowDD_WS_Word_slide_to_x` | +0x38 = `target_x`, +0x58 = `rect_anim_frames` de `TWindowBase` |

Autres classes vérifiées : `TCameraModeVoloptCore` est fille de `TCameraModePlayer` (8C2822B4) ;
`TObjEneMe3Shinowa`, `TNpcPlayer`, `TContainerAncient01`, `TObjCMSprCharSelBG`, `TWindowDD`,
`TPhotonLine`, `TObjCMLoadAfsTextureReq`, `TItemMagSub`, `TCameraBehaiv` : `this` passé par une
méthode de la classe.

## 3. Zone SDK (37)

| Groupe | Adresses | Indices |
|---|---|---|
| `sdSndMemWriteSint32` / `sdSndMemWriteUint32` | 8C352DCC / 8C352E24 | corps identiques (et identiques à `WritePtr`) ; relocations GNU R10.1 : `sd_snd_mem_allocate_bank` → `_sdSndMemWriteSint32`, `sd_snd_mem_write_uint8` → `_sdSndMemWriteUint32` ; appelants conformes ; écart 0x58 avant `sdSndMemWriteUint8` comme dans le xMAP du SDK 2.00j. Lève le conflit « deux places, trois noms » de [81] |
| aides locales de `mpslib_InitHn` | 8C367FD8, 8C367FE2, 8C367FF6 | `bsr` depuis `mpslib_InitHn` ; mots à −1 ; aucune entrée de symbole dans `mps_lib.obj.o` (R10.1) : `InitHn` y couvre les mêmes 0x7C octets |
| `njsprite` | 8C38BBE0, 8C38BE7C, 8C38C1B8, 8C38C3E0 | `njDrawSprite3D` choisit 8C38BBE0 si `attr & 0x10` (`NJD_SPRITE_SCALE`) sinon 8C38BE7C ; 8C38C1B8 coupe au plan proche (`_nj_near_clip_`) ; 8C38C3E0 : seul appel de `njDrawSprite2D` |
| allocateur Kamui (`fballoc`) | 8C3BFD82, 8C3BFF74, 8C3C0272, 8C3C044A, 8C3C058C, 8C3C07A0, 8C3C0C6C, 8C3C0E92, 8C3C11E0 | appelants exclusifs (`kmiTXalloc`, `kmiVQalloc`, `kmiMIPalloc`, `kmiFBGarbageCollect`…), listes libre/occupée 8C410800…, arrondi à 32, pages 0x800 |
| réservoir et listes Kamui | 8C3C1308, 8C3C1360, 8C3C1386, 8C3C1398 | `kmi_surface_pool` (pas 76) ; listes simples (suivant en +4). 8C3C1308 : Ghidra perd le retour anticipé (`rts ; mov r5,r0` dans la boucle) |
| adresses de la mémoire vidéo | 8C3C155E, 8C3C1580 | conversion zone 64 bits ↔ zone 32 bits (bit 2 = banque) ; fonctions inverses l'une de l'autre |
| rendu Kamui | 8C3BCB30, 8C3C22CA, 8C3C5728 | `kmi_bgplane_param` ; démarrage du rendu dans l'interruption VBlank (`REGION_BASE`, `PARAM_BASE`, `STARTRENDER`) ; mode de `FB_W_CTRL` selon le format |
| `kmtex` | 8C3C7520, 8C3C7574, 8C3C75D2, 8C3C784E, 8C3C79EE, 8C3C7AC0, 8C3C7BA0 | aiguillages de `kmtex_calc_texture_size` (VQ = bit 8 de +0x18, palette = bit 0x20) et de `kmReLoadMipmap` (formats 0x28000000 / 0x30000000 = palettes 4 / 8 bits) |
| divers | 8C37BF02, 8C3E7DB8, 8C3E98DA | `kdRecvFrame` (front de relâchement) ; compteur de `ModemMainCall` ; corps commun de `_store_dial_string` / `_eedrvPrepareToStoreString` |

## 4. Vtables

- **8C2823C4 → `TWindowPartIconRow`** (`analysis-classes.csv`, nom de rôle inventé, comme les autres
  `TWindowPart*` de [86]) : partie de type 0xB de `window_parts_create`, rangée d'icônes 16×16.
- **5 vtables jamais construites** : 8C26E104, 8C270734, 8C271600, 8C27B63C, 8C27DC74. Le seul mot qui
  cite chacune est dans le pool de son destructeur (balayage de `baserom.bin`). Aucune création,
  donc aucun indice de rôle sûr. 8C26E104 dessine un modèle Chunk à l'échelle (unité de
  `TObjEneRe2Flower`) ; 8C271600 compte des images jusqu'à une durée. Impasse.
- **4 « vtables » orphelines** : ce sont des **tables de fonctions C**, pas des classes.
  8C2EC9B8 = rappels du pilote modem (`GetTxBuffer`, `SetRxBuffer`, `SetModemStatusRegister`…) ;
  8C4033F4 = `MPVMMC_*Skipped` (Sofdec) ; 8C4037CC = `sftim_Tc2Time*` (Sofdec) ; 8C58DB20 =
  `njCnkMotion*`. Les nommer comme classes serait faux. Je propose de les sortir du dénominateur
  (voir Points).

## 5. Reliquat (30 `FUN_`)

| Raison | Adresses |
|---|---|
| talon vide sans rôle sûr | 8C011EEC (après `debug_draw_heap_stats` et dans `game_mode_demo_frame`) |
| corps sans effet utile | 8C022CE0 (appel jeté puis `return 0`, appelant `TObjHotEyeLine_run_task`) ; 8C3D2BDC (`return 0`, `DL_Send`) |
| globale jamais relue par un littéral | 8C105238 (8C4E65C0, [88]) ; 8C3FFF84 (8C0080FE = 1 avant le lancement Dream Passport) |
| sens d'un champ inconnu | 8C18D344 (`TWindowMainMenuCommand` +0x64 = 0x800000, enfant +0x1C = 1e6) ; 8C1DE070 (8C4F3B44 : 0 ou 1 choisit l'écran suivant après le titre) ; 8C1A42B8 ([88]) |
| statiques libc ([88]) | 8C12E376, 8C12F09A, 8C12F218 |
| `njFog*` / `njFade*` | 8C39EBD4 / 8C39EC04 : conflit de [39] inchangé (code identique sous les deux paires) |
| décompilation inexploitable (`switch` sur un flottant rendu en fr1) | 8C394FCC, 8C3990A4 ; fragment 8C39914C ; assembleur 8C37980A |
| îlots morts (aucun appelant) | 8C3C1400, 8C3C14E0 (variantes de 8C3C07A0 / 8C3BFD82 ; drapeau 0x1800 non expliqué) |
| petites aides de bibliothèque au rôle flou | 8C36B3FC (`MPVASEC`), 8C377DB8 (identifiant de périphérique), 8C3D5BB4 (`pd_driver_funcs[5](0)`) |
| modem (registres DSP non documentés, [81]) | 8C3E1462, 8C3E7378, 8C3ED536, 8C3EFDFA, 8C3F0DC4, 8C3F0FDC, 8C3F1016, 8C3F48F0 |

## Impasses

- Les 5 vtables jamais construites et les 4 tables de fonctions C (§4).
- `njFog*` / `njFade*` : ni l'ordre ni le code ne tranchent.
- Le modem garde 8 fonctions : leur sens dépend des registres du DSP.
- Aucun fait de ce document ne vient des dumps ([84]).

## Points pour l'agent principal

1. Reconstruction : `analysis-names.csv` (54 lignes modifiées, 37 ajoutées) et
   `analysis-classes.csv` (1 ligne). Simulation faite : 91/91 noms retenus.
2. **Globale mal nommée** : `TBoss1Dragon_models` (8C47941C) reçoit `battle_param_get_movement_data`
   (8C06xxxx, boucle de 3) : ce sont les données de mouvement du dragon, pas des modèles.
   `globals.csv` n'est pas dans mon chantier.
3. **Dénominateur des vtables** : 8C2EC9B8, 8C4033F4, 8C4037CC, 8C58DB20 sont des tables de
   fonctions C (§4). `find_vtables.py` pourrait les exclure : 1 138/1 143 au lieu de 1 138/1 147.
4. Incident corrigé : `tools/coverage.py --help` (ajoute une ligne : l'option n'est pas reconnue)
   et `tools/match_sdk_libs.py --help` (réécrit `sdk-matches.csv` sans `--extra`) ont modifié
   `coverage-history.csv` et `sdk-matches.csv`. J'ai remis les deux fichiers à l'identique de HEAD
   (dernière ligne retirée ; contenu de HEAD réécrit). `git status` ne les montre plus.

## Autocontrôle

Graine 2026, 20 lignes tirées des 91 : 8C011E78, 8C09C93C, 8C0C57E0, 8C0C57E8, 8C1761C0, 8C196B8C,
8C1F17E0, 8C2622F0, 8C367FD8, 8C38C1B8, 8C3BCB30, 8C3BFD82, 8C3C07A0, 8C3C0C6C, 8C3C11E0, 8C3C1360,
8C3C1386, 8C3C155E, 8C3C1580, 8C3C7520. Relues contre le corps, les appelants et le désassemblage.
Résultat : **20/20**. 8C1761C0 : chute, rebond (−0,8) dans l'arène, enfoncement hors de l'arène (rend 1).
8C2622F0 : avance la vue b vers la vue a par pas, puis s'arrête. 8C0C57E0 : nom neutre (forme
inconnue).

Patterns versés dans [45](45-codegen-patterns.md) : aucun. Le retour anticipé perdu par Ghidra en
8C3C1308 vient du code SHC du SDK : ce n'est pas un pattern de mwshc.
